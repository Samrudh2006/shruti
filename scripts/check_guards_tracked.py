#!/usr/bin/env python3
"""Every guard on disk must be in the commit.

A guard is only a guard once it is in the repository. `git commit -a` does not add
an untracked file, so a new check script can be written, run green locally, and be
absent from the commit that raises the guard floor and points check_guards.py at
it - which is a red build for anyone who clones. That happened here on 2026-12-28:
the commit went out with the floor at 14 and the guard that justifies it missing.

    python3 scripts/check_guards_tracked.py
"""

from __future__ import annotations

import glob
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def on_disk() -> list:
    found = []
    for folder in ("scripts", "bench"):
        found += glob.glob(os.path.join(ROOT, folder, "check_*.py"))
    return sorted(os.path.relpath(p, ROOT) for p in found if not p.endswith("check_all.py"))


def tracked() -> set:
    out = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True)
    if out.returncode != 0:
        raise SystemExit("git ls-files failed: " + (out.stderr or "").strip())
    return set(out.stdout.split())


def main() -> int:
    have, index = on_disk(), tracked()
    missing = [p for p in have if p not in index]
    for path in missing:
        print(f"FAIL {path} is on disk and in no commit: git add it, or the guard "
              f"count and every green run here describe a repository nobody else has")
    if missing:
        print(f"{len(missing)} of {len(have)} guards are untracked")
        return 1
    print(f"all {len(have)} guard scripts are tracked in the index")
    return 0


if __name__ == "__main__":
    sys.exit(main())
