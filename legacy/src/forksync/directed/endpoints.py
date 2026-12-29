"""Read-only upstream comparisons for one operator-selected horizon."""

from collections import Counter
from dataclasses import dataclass
import json
import os
import re

from ..git_engine import parse_name_status
from ..selected_endpoint import verify_endpoint_interval
from .config import tracked_text
from .first_run import CONSTITUTION, KNOWLEDGE, VALIDATION_AUTHORITY, merge_base_candidates, resolve_target_commit
from .state import canonical, hold


@dataclass(frozen=True)
class Step:
    number: int
    commit: str
    subject: str
    changes: dict[bytes, bytes]


def timeline(repo, base, target):
    """A merge is one integrated change. U0 may have entered on a side branch."""
    span = f"{base}..{target}"
    descendants = set(repo.run(["rev-list", "--ancestry-path", span]).stdout.split())
    raw = repo.run(["log", "--first-parent", "--reverse", "--diff-merges=first-parent",
                    "--format=%x00%H%x00%s", "-z", "--name-status", "--no-renames",
                    "--no-ext-diff", "--no-textconv", span]).stdout
    fields = iter(raw.removesuffix(b"\0").split(b"\0"))
    steps = []
    if next(fields, None) != b"":
        raise ValueError("invalid Git timeline marker")
    while (commit := next(fields, None)) is not None:
        subject = next(fields)
        changes = {}
        for status in fields:
            if not status:
                break
            changes[next(fields)] = status.strip()
        if commit in descendants:
            steps.append(Step(len(steps) + 1, commit.decode(), subject.decode(errors="replace"), changes))
    if not steps or steps[-1].commit != target:
        raise ValueError("incomplete upstream timeline")
    return steps


def release_version(repo, step):
    """Confirm a whole-product release independently of its subject or component tags."""
    paths = ("package.json", "packages/cli/package.json", "CHANGELOG.md")
    if not all(path.encode() in step.changes for path in paths):
        return None
    patch = repo.run(["diff", "--no-ext-diff", "--no-textconv", "--no-color", "--src-prefix=a/", "--dst-prefix=b/", "-U0",
                      step.commit + "^1", step.commit, "--", *paths]).stdout
    versions, notes = [], b""
    for section in re.split(rb"^diff --git ", patch, flags=re.M)[1:]:
        if section.startswith(b"a/CHANGELOG.md "):
            notes = section
        else:
            version = re.search(rb'^\+[ \t]*"version":\s*"([0-9]+\.[0-9]+\.[0-9]+[a-zA-Z0-9.+-]*)"', section, re.M)
            if version:
                versions.append(version[1])
    if len(versions) == 2 and versions[0] == versions[1] and re.search(
            rb"^\+## v" + re.escape(versions[0]) + rb"(?:\s|$)", notes, re.M):
        return versions[0].decode()
    return None


def delta(repo, start, end):
    """Represent both sides of a move. A disappeared path can have a successor."""
    if start == end:
        return {}, {}
    changes = parse_name_status(repo.run([
        "diff", "--name-status", "-z", "-M", "--no-ext-diff", "--no-textconv", start, end,
    ]).stdout)
    kinds = {row.path: row.kind for row in changes}
    moves = {row.previous_path: row.path for row in changes if row.previous_path}
    kinds.update(dict.fromkeys(moves, "moved"))
    return kinds, moves


def names(paths):
    return list(map(os.fsdecode, sorted(paths)))


def owner_paths(repo, fork):
    """Use exact tracked owner references as hints even outside the fork patch."""
    path = KNOWLEDGE["seams"]
    if not repo.run(["ls-tree", "-z", fork, "--", path]).stdout:
        return {}
    tracked = {os.fsdecode(entry.path) for entry in repo.tree_entries(fork)}
    return resolve_owners(tracked_text(repo, fork, path).decode(), tracked)


def resolve_owners(seams, tracked):
    owners = {}
    current = None
    for line in seams.splitlines():
        if line.startswith("#"):
            current = line[4:].strip() if line.startswith("### ") else None
        if current and line.startswith("|") and line.count("|") >= 3:
            for reference in re.findall(r"`([^`]+)`", line.split("|")[2]):
                if "/" not in reference:
                    continue
                for candidate in (reference, "packages/" + reference):
                    if candidate in tracked:
                        owners.setdefault(current, set()).add(candidate)
                        break
    return {name: sorted(paths) for name, paths in owners.items()}


def compare(repo, pins, fork_paths, step, owners):
    """Two actual net diffs and one disposable three-way merge at this endpoint."""
    base, fork, target = pins["upstream"], pins["fork"], pins["target"]
    now, moves = delta(repo, base, step.commit)
    later, later_moves = delta(repo, step.commit, target)
    overlap = fork_paths.intersection(now)
    conflicts = set(repo.preview_conflicts(base, step.commit, fork))
    exposed = overlap | conflicts | {moves[p] for p in overlap if p in moves}
    again = exposed.intersection(later)
    seams = {}
    for name, paths in owners.items():
        original = set(map(os.fsencode, paths))
        affected = original.intersection(now)
        follow = {moves.get(path, path) for path in original}.intersection(later)
        if affected or follow:
            seams[name] = dict(now=names(affected), later=names(follow))
    return dict(
        step=step.number, commit=step.commit, changed=len(now), seams=seams,
        overlap=names(overlap), conflicts=names(conflicts),
        removed=names(p for p in overlap if now[p] == "deleted"),
        moved={os.fsdecode(p): os.fsdecode(moves[p]) for p in sorted(overlap & moves.keys())},
        changed_again=names(again),
        removed_later=names(p for p in again if later[p] == "deleted"),
        moved_later={os.fsdecode(p): os.fsdecode(later_moves[p]) for p in sorted(again & later_moves.keys())},
        deferred=names((fork_paths - overlap).intersection(later)),
    )


def pin(repo, target, upstream):
    observation = repo.observe()
    if not observation.clean or not observation.branch or not observation.head:
        hold("DIRECTED_START_DIRTY", "recommend requires a clean fork branch", "use a clean maintenance checkout")
    if repo.run(["rev-parse", "--is-shallow-repository"]).stdout.strip() != b"false":
        hold("DIRECTED_HISTORY_INCOMPLETE", "shallow history cannot establish this comparison",
             "provide complete local history")
    fork = observation.head
    target = resolve_target_commit(repo, target)
    bases = merge_base_candidates(repo, fork, target)
    base = resolve_target_commit(repo, upstream) if upstream else bases[0] if len(bases) == 1 else None
    if base not in bases or base == fork:
        hold("DIRECTED_BASE_INVALID", "expected a verified fork base strictly before F0",
             "check the fork tip and select --upstream from " + ", ".join(bases))
    verify_endpoint_interval(repo, base_upstream=base, endpoint=target, target=target)
    return dict(upstream=base, fork=fork, target=target, branch=observation.branch)


def split_candidate(steps, fork_paths):
    """Preview a possible split across independent work, even without releases.

    A path touched on both sides counts against both batches. Only consider
    splits with some finished work and some genuinely deferred work. This
    measures file exposure for a preview, never the model's final judgment.
    """
    remaining = Counter(p for s in steps for p in s.changes if p in fork_paths)
    seen = set()
    best = None
    for step in steps:
        touched = fork_paths.intersection(step.changes)
        if not touched:
            continue
        seen.update(touched)
        for path in touched:
            remaining[path] -= 1
            if not remaining[path]:
                del remaining[path]
        if seen - remaining.keys() and remaining.keys() - seen:
            choice = (max(len(seen), len(remaining)), len(seen & remaining.keys()), step.number)
            best = choice if best is None else min(best, choice)
    return best[-1] if best else None


def collect(repo, pins, candidates, interrupted):
    base, fork, target = pins["upstream"], pins["fork"], pins["target"]
    steps = timeline(repo, base, target)
    by_sha = {s.commit: s.number for s in steps}
    fork_paths = set(delta(repo, base, fork)[0])
    try:
        owners = owner_paths(repo, fork)
    except ValueError as exc:
        hold("DIRECTED_INPUT_MISSING", f"invalid tracked owner map: {exc}", "check docs/fork/seams.md at F0")
    reasons = {len(steps): "target"}
    for value in candidates:
        commit = resolve_target_commit(repo, value)
        if commit not in by_sha:
            hold("DIRECTED_CANDIDATE_INVALID", "candidate is outside the integrated target line",
                 "select a first-parent descendant of the upstream base through the requested target")
        reasons.setdefault(by_sha[commit], "operator")
    releases = {}
    rows = []
    for step in steps:
        if interrupted():
            hold("DIRECTED_CANCELLED", "endpoint scan cancelled", "rerun recommend when ready")
        if version := release_version(repo, step):
            releases[step.number] = version
        hits = fork_paths.intersection(step.changes)
        rows.append(dict(step=step.number, commit=step.commit, subject=step.subject,
                         changed=len(step.changes), deleted=sum(k == b"D" for k in step.changes.values()),
                         overlap=len(hits), lost=sum(step.changes[p] == b"D" for p in hits)))

    # Bound merge previews, never the available history or the model's choice.
    # Compare before the largest removal and the biggest change to fork paths.
    if split := split_candidate(steps, fork_paths):
        reasons.setdefault(split, "split fork paths")
    for field in ("lost", "deleted", "overlap"):
        event = max(rows, key=lambda row: row[field])
        if event[field] and event["step"] > 1:
            reasons.setdefault(event["step"] - 1, f"before peak {field}")
    for number in list(releases)[-8:]:
        reasons.setdefault(number, "release")
    comparisons = []
    for number, reason in sorted(reasons.items()):
        if interrupted():
            hold("DIRECTED_CANCELLED", "endpoint scan cancelled", "rerun recommend when ready")
        facts = compare(repo, pins, fork_paths, steps[number - 1], owners)
        comparisons.append(dict(facts, reason=reason, release=releases.get(number)))
    report = dict(**pins, owners=owners, commits=int(repo.run(["rev-list", "--count", f"{base}..{target}"]).stdout),
                  steps=len(steps), fork_paths=len(fork_paths), comparisons=comparisons,
                  releases=[dict(step=n, commit=steps[n - 1].commit, version=v) for n, v in releases.items()])
    return report, steps, rows, fork_paths


def evidence(repo, report, steps, rows, fork_paths):
    """Keep long material in the private read-only scratch view, outside the prompt."""
    base, fork, target = report["upstream"], report["fork"], report["target"]
    docs = {name + ".md": tracked_text(repo, fork, path) for name, path in {
        **KNOWLEDGE, "validation": VALIDATION_AUTHORITY, "constitution": CONSTITUTION,
    }.items()}
    offset = 1
    for step, row in zip(steps, rows):
        row["first_path_line"] = offset
        offset += len(step.changes)
    docs["timeline.jsonl"] = "".join(canonical(row) + "\n" for row in rows).encode()
    docs["paths.jsonl"] = "".join(
        canonical([s.number, k.decode(), os.fsdecode(p)]) + "\n"
        for s in steps for p, k in s.changes.items()
    ).encode()
    docs["comparison.json"] = json.dumps(report, indent=1, ensure_ascii=True).encode()
    docs["fork-paths.jsonl"] = "".join(canonical(p) + "\n" for p in names(fork_paths)).encode()
    docs["target-paths.jsonl"] = "".join(canonical([e.kind, os.fsdecode(e.path),
                                                   os.fsdecode(e.previous_path) if e.previous_path else None]) + "\n"
                                          for e in repo.changed_paths(base, target)).encode()
    diff = ["diff", "--no-ext-diff", "--no-textconv", "--no-color", "-U2", base]
    docs["fork.diff"] = repo.run([*diff, fork]).stdout
    # Keep actual changed interfaces available even for a clean merge.
    if fork_paths or report["owners"]:
        # Bound argv even for forks that carry large generated trees.
        paths = sorted(set(names(fork_paths)).union(*report["owners"].values()))
        docs["overlap.diff"] = b"".join(
            repo.run([*diff, target, "--", *paths[i:i + 100]]).stdout
            for i in range(0, len(paths), 100))
    return docs


def summary(item):
    return {k: len(v) if isinstance(v, (list, dict)) else v for k, v in item.items()}
