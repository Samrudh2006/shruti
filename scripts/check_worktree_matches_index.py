#!/usr/bin/env python3
"""Every tracked file's bytes must be the bytes the index holds.

Git decides whether a file changed from its stat cache: size, ctime, mtime. An
edit that keeps the size and lands inside the same timestamp tick is called
"unmodified", `git add -A` skips it, and the commit goes out without the change
while the working tree, the file you are looking at, still has it. That is how a
commit message can describe a change its commit does not contain.

This reads the index and hashes the file, so the stat cache cannot answer for the
content:

    python3 scripts/check_worktree_matches_index.py
"""

from __future__ import annotations

import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def run(*args: str) -> str:
    return subprocess.run(["git", "-C", ROOT, *args], capture_output=True, text=True).stdout


def main() -> int:
    entries = []
    for line in run("ls-files", "-s").splitlines():
        meta, _, path = line.partition("\t")
        parts = meta.split()
        if len(parts) >= 2 and parts[2] == "0":
            entries.append((parts[1], path))

    # A file git already reports as changed is an edit in progress, not a hazard:
    # the hazard is a file git calls clean whose bytes are not the index's, because
    # that is the one a commit will silently leave behind.
    reported = set()
    for line in run("status", "--porcelain", "-z").split("\0"):
        if len(line) > 3:
            reported.add(line[3:])

    failures = []
    checked = 0
    skipped = 0
    for blob, path in entries:
        if path in reported:
            skipped += 1
            continue
        full = os.path.join(ROOT, path)
        if not os.path.exists(full):
            failures.append("%s is in the index and not in the working tree" % path)
            continue
        checked += 1
        # git hash-object reads and hashes the file; the stat cache is not consulted.
        got = subprocess.run(["git", "-C", ROOT, "hash-object", "--", path],
                             capture_output=True, text=True).stdout.strip()
        if got != blob:
            failures.append("%s: the file on disk hashes %s, the index holds %s. "
                            "git would call this file unmodified and a commit would "
                            "leave the change behind" % (path, got[:12], blob[:12]))

    for f in failures:
        print("FAIL " + f)
    if failures:
        print("%d of %d tracked files differ from the index" % (len(failures), checked))
        return 1
    print("all %d tracked files git calls clean hash to the blob the index holds%s"
          % (checked, (" (%d changed files skipped, git reports them)" % skipped) if skipped else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
