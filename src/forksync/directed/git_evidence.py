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

    def identities(path):
        return [tree[path].split()[-1].decode() if path in tree else None
                for tree in (base, fork, endpoint, current)]

    def check(path):
        return bool(re.search(r"(^|[./_-])(tests?|specs?)([./_-]|$)", path, re.I))

    # Reserve space independently so large upstream changes cannot crowd out old checks.
    lines = [canonical(pins),
             "Path rows end in object IDs [U0,F0,E,C], null means absent. Names are hints only.",
             "Substitute pinned commits and quote literal paths. Full inventory and exact hunks:",
             "git ls-tree -r F0",
             "git --literal-pathspecs show 'F0:path'",
             "git diff --no-renames --name-status U0 F0",
             "git --literal-pathspecs diff --no-ext-diff --no-textconv --no-renames E C -- 'path'",
             "Use any pair above for code, checks or guidance. Directory counts overlap."]

    def section(title, rows, limit):
        lines.append(title)
        omitted = 0
        for row in rows:
            line = canonical(row)
            if len(line) + 1 <= limit:
                lines.append(line)
                limit -= len(line) + 1
            else:
                omitted += 1
        lines.append(f"Omitted rows: {omitted}")

    section("U0 -> E directories [path, [added, removed, modified]]",
            concentrations(base, endpoint), 4096)
    section("F0 topics [topic, path, IDs]",
            ([topic, p, identities(p)] for topic, paths in owners.items() for p in paths), 16384)
    # Include private additions even if upstream never had a path to delete.
    fork_delta.sort(key=lambda p: (not check(p), p not in fork or p in current, p in endpoint, p))
    section("U0 -> F0 fork changes [path, IDs]", ([p, identities(p)] for p in fork_delta), 24576)
    candidate_delta.sort(key=lambda p: (p.rpartition("/")[2] != "AGENTS.md", not check(p), p))
    section("E -> C changes [path, IDs]", ([p, identities(p)] for p in candidate_delta), 12288)
    return ("\n".join(lines) + "\n").encode()
