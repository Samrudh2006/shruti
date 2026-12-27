#!/usr/bin/env python3
"""The page must read the runs it ships with, not a second copy of the repo.

The console fetches the run files to recompute word error rate in the tab. It
used to fetch them from raw.githubusercontent.com at click time, which made the
page one deploy and the data another, with a CDN cache between them: a run file
could change under a reader who was looking at the page built before it, and a
page could keep serving numbers its own data no longer supported.

So docs/runs/ is a copy of runs/ and the page reads that copy same-origin. This
guard is what keeps the copy a copy: same names, same bytes, nothing extra.

    python3 scripts/check_runs_copy.py
"""

from __future__ import annotations

import glob
import hashlib
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE = os.path.join(ROOT, "runs")
COPY = os.path.join(ROOT, "docs", "runs")


def _digest(path: str) -> str:
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def main() -> int:
    if not os.path.isdir(COPY):
        print("docs/runs/ is missing: the page would fetch its data from somewhere else")
        return 1
    src = {os.path.basename(p): p for p in glob.glob(os.path.join(SOURCE, "*.json"))}
    dst = {os.path.basename(p): p for p in glob.glob(os.path.join(COPY, "*.json"))}
    failures: list[str] = []
    for name in sorted(src):
        if name not in dst:
            failures.append("not copied: docs/runs/%s" % name)
        elif _digest(src[name]) != _digest(dst[name]):
            failures.append("differs from runs/%s: docs/runs/%s" % (name, name))
    for name in sorted(set(dst) - set(src)):
        failures.append("in docs/runs/ with no source in runs/: %s" % name)
    if failures:
        for line in failures:
            print(line)
        return 1
    print("%d run files, docs/runs/ identical to runs/ byte for byte" % len(src))
    return 0


if __name__ == "__main__":
    sys.exit(main())
