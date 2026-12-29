"""Optional navigation across four pinned trees, independent of merge conflicts."""

import os
import re

from .endpoints import delta, resolve_owners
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
    topics = {}
    for topic, paths in owners.items():
        for path in paths:
            topics.setdefault(path, []).append(topic)

    def changed(left, right):
        return {p for p in left.keys() | right.keys() if left.get(p) != right.get(p)}

    upstream = changed(base, endpoint)
    fork_delta = changed(base, fork)
    candidate = changed(endpoint, current)
    overlap = fork_delta & upstream
    affected = {p for p in topics if p in upstream or p not in current or fork[p] != current[p]}

    # A split can leave the mapped path in place. Look up ancestors of
    # additions, without scanning every upstream path once per owner.
    stems = {os.path.splitext(p)[0] for p in affected}
    leads = set()
    for path in endpoint.keys() - base.keys():
        directory = path.rpartition("/")[0]
        while directory:
            if directory in stems:
                leads.add(path)
                break
            directory = directory.rpartition("/")[0]

    def check(path):
        return (not path.lower().endswith((".md", ".mdx", ".rst"))
                and re.search(r"(^|[./_-])(tests?|specs?)([./_-]|$)", path, re.I))

    checks = {p for p in upstream if check(p)}
    move_sources = affected | checks | fork_delta
    if move_sources & (base.keys() - endpoint.keys()):
        _, moves = delta(repo, pins["U0"], pins["E"])
        leads.update(os.fsdecode(new) for old, new in moves.items()
                     if os.fsdecode(old) in move_sources)

    def rank(p):
        return p.rpartition("/")[2] != "AGENTS.md", p in current, not check(p), p

    def mapped(paths):
        # Round-robin topics within each priority class.
        rows = [(i, topic, p) for topic, group in owners.items()
                for i, p in enumerate(sorted(paths.intersection(group), key=rank))]
        return [p for _, _, p in sorted(rows)]

    lines = [canonical(pins),
             "File rows [optional F0 topic(s), path, IDs]. IDs = [U0,F0,E,C], null means absent.",
             "Names and possible successors are hints only. Inspect frozen fork-seams.md and full Git facts:",
             "git ls-tree -r F0",
             "git --literal-pathspecs show 'F0:path'",
             "git diff --no-renames --name-status U0 F0",
             "git --literal-pathspecs diff --no-ext-diff --no-textconv --no-renames E C -- 'path'",
             "Substitute any pinned pair. Counts overlap and include paths shown in other groups."]

    # Share the file budget but reserve first-read space for each signal.
    # Only the final inventory counts omissions, after all groups have run.
    groups = {
        "Changed or missing mapped owners": mapped(affected),
        "Possible extractions or moves": sorted(leads, key=rank),
        "Candidate outside fork delta": sorted(candidate - fork_delta, key=rank),
        "Changed fork checks": sorted((p for p in fork_delta if check(p) and fork.get(p) != current.get(p)),
                                      key=lambda p: (p in current, p not in base, p)),
        "Shared changes": sorted(overlap, key=rank),
        "Upstream checks and guidance": sorted(checks | {p for p in upstream if p.split("/")[-1] == "AGENTS.md"}, key=rank),
        "Other mapped owners": mapped(topics.keys() - affected),
        "Fork changes": sorted(fork_delta, key=rank),
        "Candidate changes": sorted(candidate, key=rank),
    }
    limits = {"Changed or missing mapped owners": 10240, "Shared changes": 16384,
              "Fork changes": 16384, "Candidate changes": 12288}
    shown = set()
    remaining = 42 * 1024
    for title, paths in groups.items():
        limit = min(remaining, limits.get(title, 3072))
        lines.append(title)
        for path in paths:
            if limit < 32:
                break
            if path in shown:
                continue
            ids = [tree[path].split()[-1].decode() if path in tree else None
                   for tree in (base, fork, endpoint, current)]
            names = topics.get(path, [])
            row = [path, ids]
            if names:
                row.insert(0, names[0] if len(names) == 1 else names)
            line = canonical(row)
            size = len(line) + 1
            if size <= limit:
                lines.append(line)
                shown.add(path)
                limit -= size
                remaining -= size
    for title, paths in groups.items():
        lines.append(f"{title} omitted: {len(set(paths) - shown)}")
    lines.append(f"U0 -> E omitted files: {len(upstream - shown)}")
    lines.append(f"Distinct files omitted: {len((fork_delta | candidate | upstream | topics.keys()) - shown)}")

    lines.append("U0 -> E directories [path, [added, removed, modified]]")
    limit = 4096
    omitted = 0
    for row in concentrations(base, endpoint):
        line = canonical(row)
        if len(line) + 1 <= limit:
            lines.append(line)
            limit -= len(line) + 1
        else:
            omitted += 1
    lines.append(f"Omitted rows: {omitted}")
    return ("\n".join(lines) + "\n").encode()
