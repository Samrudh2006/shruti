#!/usr/bin/env python3
"""Stamp the page with a digest of itself, so a served page can name its own build.

GitHub Pages serves HTML with max-age=600, so for ten minutes after a deploy a reader, an audit
or another agent gets the previous page. Every argument about whether something was fixed came
from nobody being able to say which build they were looking at, and a cache-busting query string
only proves you asked for a fresh copy, not which copy arrived.

This writes <meta name="build" content="..."> into docs/index.html. The digest is sha256 of the
page with the stamp's own content removed, so it is stable and self-checking: anyone holding the
served HTML can recompute it and compare, and a page whose bytes changed after stamping is caught
here before it is committed.

    python3 scripts/render_build.py           # write the stamp
    python3 scripts/render_build.py --check   # fail if the stamp does not match the file
"""
from __future__ import annotations

import hashlib
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = os.path.join(ROOT, "docs", "index.html")
STAMP = re.compile(r'(<meta\s+name="build"\s+content=")([^"]*)(")')
EMPTY = re.compile(r'<meta\s+name="build"\s+content="[^"]*"\s*/?>')


def digest(page: str) -> str:
    return hashlib.sha256(EMPTY.sub("", page).encode("utf-8")).hexdigest()[:16]


def main(argv=None) -> int:
    check = "--check" in (argv if argv is not None else sys.argv[1:])
    page = open(PAGE, encoding="utf-8").read()
    want = digest(page)
    match = STAMP.search(page)
    if match is None:
        print('no <meta name="build"> in docs/index.html', file=sys.stderr)
        return 1
    have = match.group(2)
    if check:
        if have != want:
            print("build stamp is %r and the page hashes to %r: run python3 scripts/render_build.py"
                  % (have, want), file=sys.stderr)
            return 1
        print("build stamp %s matches the page it is written into" % want)
        return 0
    if have == want:
        print("build stamp already current: %s" % want)
        return 0
    open(PAGE, "w", encoding="utf-8").write(page[:match.start(2)] + want + page[match.end(2):])
    print("build stamp %s written" % want)
    return 0


if __name__ == "__main__":
    sys.exit(main())
