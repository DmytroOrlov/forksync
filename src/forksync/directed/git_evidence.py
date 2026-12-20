"""Optional navigation across four pinned trees, independent of merge conflicts."""

import os
import re

from .endpoints import resolve_owners
from .state import canonical


def inventory(repo, commit):
    # Compare exact paths, including both sides of moves and mode-only changes.
    entries = {}
    for record in repo.run(["ls-tree", "-rz", "--full-tree", commit]).stdout.split(b"\0"):
        if record:
            header, path = record.split(b"\t", 1)
            entries[os.fsdecode(path)] = header
    return entries


def concentrations(base, endpoint):
    """Count additions, removals and edits at every enclosing directory."""
    counts = {}
    for path in base.keys() | endpoint.keys():
        if base.get(path) == endpoint.get(path):
            continue
        change = 0 if path not in base else 1 if path not in endpoint else 2
        directory = path.rpartition("/")[0]
        while directory:
            counts.setdefault(directory, [0, 0, 0])[change] += 1
            directory = directory.rpartition("/")[0]
    return sorted(counts.items(), key=lambda item: (-sum(item[1]), item[0]))


def git_evidence(repo, pins, seams):
    """C is the dispatch checkpoint for engineering or the shaped commit for review."""
    trees = {rev: inventory(repo, rev) for rev in set(pins.values())}
    base, fork, endpoint, current = [trees[pins[key]] for key in ("U0", "F0", "E", "C")]
    owners = resolve_owners(seams, fork)
    fork_delta = [p for p in base.keys() | fork.keys() if base.get(p) != fork.get(p)]
    candidate_delta = [p for p in endpoint.keys() | current.keys() if endpoint.get(p) != current.get(p)]

    # An automatic merge can still change a fork obligation on a shared path.
    overlap = {p for p in fork_delta if base.get(p) != endpoint.get(p)}

    def identities(path):
        return [tree[path].split()[-1].decode() if path in tree else None
                for tree in (base, fork, endpoint, current)]

    def topic_rows():
        # Give each topic a turn before a large early topic can fill the view.
        # Within a topic, lead with missing paths and upstream changes.
        def rank(p):
            return p in current, base.get(p) == endpoint.get(p), p

        rows = [(index, topic, p) for topic, paths in owners.items()
                for index, p in enumerate(sorted(paths, key=rank))]
        for _, topic, path in sorted(rows, key=lambda row: row[0]):
            yield [topic, path, identities(path)]

    def check(path):
        # Notes inside a specs directory still compete as ordinary fork changes.
        if path.lower().endswith((".md", ".mdx", ".rst")):
            return False
        return bool(re.search(r"(^|[./_-])(tests?|specs?)([./_-]|$)", path, re.I))

    def fork_rank(path):
        is_check = check(path)
        missing_check = is_check and path in fork and path not in current
        return not missing_check, path not in overlap, not is_check, path in endpoint, path

    # Reserve space independently so large upstream changes cannot crowd out old checks.
    lines = [canonical(pins),
             "Path rows end in object IDs [U0,F0,E,C], null means absent. Names are hints only.",
             "See frozen fork-seams.md for omitted topic paths. Row order does not set scope.",
             "E -> C favors paths not already shown in U0 -> F0. Check all four columns.",
             "Substitute pinned commits and quote literal paths. Full inventory and exact hunks:",
             "git ls-tree -r F0",
             "git --literal-pathspecs show 'F0:path'",
             "git diff --no-renames --name-status U0 F0",
             "git --literal-pathspecs diff --no-ext-diff --no-textconv --no-renames E C -- 'path'",
             "Use any pair above for code, checks or guidance. Directory counts overlap."]

    def section(title, rows, limit):
        lines.append(title)
        shown = set()
        omitted = 0
        for row in rows:
            line = canonical(row)
            if len(line) + 1 <= limit:
                lines.append(line)
                shown.add(row[-2])  # Each row ends with a path and its data.
                limit -= len(line) + 1
            else:
                omitted += 1
        lines.append(f"Omitted rows: {omitted}")
        return shown

    section("U0 -> E directories [path, [added, removed, modified]]",
            concentrations(base, endpoint), 4096)
    section("F0 topics [topic, path, IDs]", topic_rows(), 16384)
    # Include private additions even if upstream never had a path to delete.
    fork_delta.sort(key=fork_rank)
    shown_fork = section("U0 -> F0 fork changes [path, IDs]", ([p, identities(p)] for p in fork_delta), 24576)

    def candidate_rank(path):
        # Every earlier file row already shows E and C. Keep changed guidance
        # first, then spend scarce space on paths absent from the fork section.
        name = path.rpartition("/")[2]
        return (name != "AGENTS.md", path in shown_fork, path not in overlap,
                not check(name), not check(path), path)

    candidate_delta.sort(key=candidate_rank)
    section("E -> C changes [path, IDs]", ([p, identities(p)] for p in candidate_delta), 12288)
    return ("\n".join(lines) + "\n").encode()
