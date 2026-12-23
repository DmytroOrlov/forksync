"""Repartition the finished E..checkpoint delta without replaying the old patches."""

from collections import defaultdict
import os
import re

from .state import hold


def _sources(repository, ids):
    for commit, header, message in repository.commit_objects(ids):
        lines = header.split(b"\n")
        authors = [line for line in lines if line.startswith(b"author ")]
        encoding = [line for line in lines if line.startswith(b"encoding ")]
        if len(authors) != 1 or len(commit.parents) != 1 or len(encoding) > 1:
            hold("DIRECTED_SERIES_INVALID", f"expected a single-parent commit with one author: {commit.commit}")
        yield commit, (authors[0], b"".join(b"\n" + line for line in encoding), message)


def select_series(repository, selection, previous=None):
    if selection is None:
        return previous
    if selection == "single":
        return None
    ids = selection.split(",")
    validate_series(repository, ids)
    return ids


def discover_series(repository, base, fork):
    """Freeze every fork-only commit when the approved interval is linear."""
    ids = repository.run(["rev-list", "--reverse", "--topo-order", base + ".." + fork]).stdout.decode("ascii").split()
    parent = base
    for commit, _, _ in repository.commit_objects(ids):
        if commit.parents != (parent,):
            hold("DIRECTED_SERIES_INVALID", "automatic history selection requires a linear fork-only series",
                 "select ordered single-parent reference IDs with --series, or explicitly choose --series single")
        parent = commit.commit
    if not ids or parent != fork:
        hold("DIRECTED_SERIES_INVALID", "automatic history selection did not identify the complete fork-only chain",
             "inspect the fork history and select an explicit --series")
    validate_series(repository, ids)
    return ids


def validate_series(repository, ids):
    if (not isinstance(ids, list) or not ids
            or any(not isinstance(oid, str) or not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", oid) for oid in ids)
            or len(set(ids)) != len(ids)):
        hold("DIRECTED_SERIES_INVALID", "select distinct full reference commit IDs in delivery order")
    for commit, _ in _sources(repository, ids):
        if repository.object_type(commit.parents[0]) != "commit":
            hold("DIRECTED_SERIES_INVALID", f"missing reference parent for {commit.commit}")


def verify_delivery(repository, config, candidate):
    """The receipt names the immediate parent. Only the entire chain proves E."""
    refs = config.get("reference_series")
    endpoint = config["endpoint"]
    if not refs:
        if candidate["parent"] != endpoint or "series" in candidate:
            hold("DIRECTED_PARENT_MISMATCH", "single delivery requires the endpoint as sole parent")
        actual = repository.commit_details(candidate["commit"])
        if actual.tree != candidate["tree"] or actual.parents != (endpoint,):
            hold("DIRECTED_COMMIT_MISMATCH", "single delivery differs from the recorded candidate")
        return
    commits = candidate.get("series")
    if (not isinstance(commits, list) or len(commits) != len(refs) or commits[-1] != candidate["commit"]
            or candidate["parent"] != (commits[-2] if len(commits) > 1 else endpoint)):
        hold("DIRECTED_SERIES_INVALID", "candidate does not identify the complete selected series")
    parent = endpoint
    for (actual, metadata), (_, original) in zip(_sources(repository, commits), _sources(repository, refs), strict=True):
        if actual.parents != (parent,) or metadata != original:
            hold("DIRECTED_SERIES_INVALID", "series parent, author, encoding or message differs")
        parent = actual.commit
    if actual.tree != candidate["tree"]:
        hold("DIRECTED_COMMIT_MISMATCH", "delivered tree differs from the recorded candidate")


def _delta(repository, base, tip):
    raw = repository.run(["diff-tree", "-r", "--raw", "--no-abbrev", "--no-renames", "-z", base, tip]).stdout
    fields = iter(raw.split(b"\0")[:-1])
    for header, path in zip(fields, fields, strict=True):
        before, after, old, new, _ = header[1:].split()
        yield path, (before, old), (after, new)


def ownership(repository, config, tree, owners=None):
    """Reuse exact mixed transitions only if both boundaries and every link match."""
    owners = owners or {}
    refs = config["reference_series"]
    history = defaultdict(list)
    for slot, (commit, _) in enumerate(_sources(repository, refs), 1):
        for path, old, new in _delta(repository, commit.parents[0], commit.commit):
            history[path].append((slot, old, new))
    for path, old, new in _delta(repository, config["endpoint"], tree):
        changes = history[path]
        automatic = {}
        if len(refs) == 1 or len(changes) == 1:
            automatic[changes[0][0] if changes else 1] = new
        elif (changes and changes[0][1] == old
              and all(a[2] == b[1] for a, b in zip(changes, changes[1:]))
              and (changes[-1][2] == new or owners.get(os.fsdecode(path)) == "reference")):
            automatic = {slot: entry for slot, _, entry in changes}
            automatic[changes[-1][0]] = new
        yield os.fsdecode(path), old, new, automatic, [slot for slot, _, _ in changes]


def _lines(data):
    parts = data.split(b"\n")
    return [line + b"\n" for line in parts[:-1]] + ([parts[-1]] if parts[-1] else [])


def _split(repository, lock, old, new, owners, count):
    """Select changed lines from Git's zero-context hunks, never agent-supplied bytes."""
    if any(mode not in (b"100644", b"100755", b"000000") for mode, _ in (old, new)):
        raise ValueError("split requires regular text")
    left, right = [oid.decode() if mode != b"000000" else repository.write_object(lock, "blob", b"")
                   for mode, oid in (old, new)]
    diff = repository.run(["diff", "--no-color", "--no-ext-diff", "--no-textconv", "-U0", left, right]).stdout
    hunks = re.findall(rb"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", diff, re.M)
    if not hunks or len(owners) != len(hunks):
        raise ValueError(f"expected {len(hunks)} hunk owners or one whole-file owner")
    before, after = [_lines(repository.read_blob(oid)) for oid in (left, right)]
    # Zero is context, -i disappears in slot i, +i first appears there.
    lines = []
    used = set()
    offset = 0
    for (a, n, b, m), owner in zip(hunks, owners):
        n, m = int(n or 1), int(m or 1)
        a, b = int(a) - bool(n), int(b) - bool(m)
        slots = owner if isinstance(owner, list) else [owner] * (n + m)
        if len(slots) != n + m or any(type(i) is not int or not 1 <= i <= count for i in slots):
            raise ValueError(f"expected one owner or {n + m} line owners for hunk at -{a} +{b}")
        used.update(slots)
        lines.extend((0, line) for line in before[offset:a])
        lines.extend((-i, line) for i, line in zip(slots[:n], before[a:a+n]))
        lines.extend(zip(slots[n:], after[b:b+m]))
        offset = a + n
    lines.extend((0, line) for line in before[offset:])
    entries = {}
    for slot in sorted(used):
        data = b"".join(line for i, line in lines if 0 <= i <= slot or i < -slot)
        mode = old[0] if new[0] == b"000000" else new[0]
        entries[slot] = mode, repository.write_object(lock, "blob", data).encode()
    if data != b"".join(after):
        raise ValueError("hunks do not reproduce the migrated bytes")
    entries[max(used)] = new
    return entries


def reconstruct(repository, lock, config, tree, owners, timestamp):
    refs = config["reference_series"]
    updates = [{} for _ in refs]
    remaining = owners.copy()
    missing = {}
    for path, old, new, automatic, hints in ownership(repository, config, tree, owners):
        entries = automatic
        if path in remaining:
            choice = remaining.pop(path)
            if type(choice) is int and 1 <= choice <= len(refs):
                entries = {choice: new}
            elif isinstance(choice, list):
                try:
                    entries = _split(repository, lock, old, new, choice, len(refs))
                except ValueError as exc:
                    raise ValueError(f"{path}: {exc}") from exc
            elif choice != "reference" or len(automatic) < 2:
                raise ValueError(f"invalid owner for {path}")
        if not entries:
            missing[path] = hints
        for slot, (mode, oid) in entries.items():
            updates[slot - 1][os.fsencode(path)] = (b"0" if mode == b"000000" else mode, oid)
    if missing or remaining:
        raise ValueError(f"assign paths (reference slots shown): {missing}; remove absent paths: {list(remaining)}")
    if any(not changes for changes in updates):
        raise ValueError(f"no changes for slots {[i for i, changes in enumerate(updates, 1) if not changes]}")
    # Repeating this prefix after interruption writes identical content-addressed
    # objects. No work ref moves until the complete tip has been journaled.
    parent = config["endpoint"]
    commits = []
    previous = repository.tree_of(parent)
    trees = repository.series_trees(lock, parent, updates)
    for (source, metadata), current in zip(_sources(repository, refs), trees, strict=True):
        if current == previous:
            raise ValueError(f"empty responsibility for {source.commit}")
        author, encoding, message = metadata
        header = f"tree {current}\nparent {parent}\n".encode() + author
        committer = f"\ncommitter ForkSync Controller <controller@forksync.invalid> {int(timestamp)} +0000".encode()
        commit = repository.write_object(lock, "commit", header + committer + encoding + b"\n\n" + message)
        commits.append(commit)
        parent, previous = commit, current
    if previous != tree:
        hold("DIRECTED_SERIES_TREE", "reconstructed tree differs from the migrated checkpoint")
    return dict(commit=parent, tree=tree, parent=commits[-2] if len(commits) > 1 else config["endpoint"], series=commits)
