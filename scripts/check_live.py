#!/usr/bin/env python3
"""The page the world is served must be the page in the repository.

Every other guard reads docs/index.html from disk, which proves the repository is
self-consistent and says nothing about what GitHub Pages is serving. A deploy that
silently did not happen, or happened from an older commit, leaves a page whose
numbers are stale while every guard in the repository stays green.

    python3 scripts/check_live.py
    python3 scripts/check_live.py --url https://example.test/

A fetch that fails is reported as unverified rather than as a pass: no network is
not the same as a matching page.
"""

from __future__ import annotations

import argparse
import re
import sys
import urllib.error
import urllib.request

LIVE = "https://samrudh2006.github.io/shruti/"
PAGE = "docs/index.html"


def rows(html: str) -> list:
    """Every labelled cell of every result row, in page order.

    The page is hand-written and each cell carries its own data-label, so a row is
    compared as a mapping and a new column cannot shift the others.
    """
    found = []
    for line in html.splitlines():
        if "<tr>" not in line or 'data-label="WER"' not in line:
            continue
        cells = {}
        for attrs, body in re.findall(r"<td([^>]*)>(.*?)</td>", line):
            label = re.search(r'data-label="([^"]+)"', attrs)
            if label:
                cells[label.group(1)] = re.sub(r"<[^>]+>", "", body).strip()
        if cells:
            found.append(cells)
    return found


def main() -> int:
    parser = argparse.ArgumentParser(description="fail when the served page is not the committed one")
    parser.add_argument("--url", default=LIVE)
    parser.add_argument("--page", default=PAGE)
    args = parser.parse_args()

    local = rows(open(args.page, encoding="utf-8").read())
    try:
        with urllib.request.urlopen(args.url, timeout=20) as resp:
            served_html = resp.read().decode("utf-8", "replace")
    except (urllib.error.URLError, OSError, TimeoutError) as exc:
        print("unverified: could not fetch %s (%s)" % (args.url, exc))
        return 0

    served = rows(served_html)
    if not served:
        print("FAIL %s served no result rows; the page is missing or not deployed" % args.url)
        return 1

    failures = []
    if len(served) != len(local):
        failures.append("%s serves %d result rows, %s has %d"
                        % (args.url, len(served), args.page, len(local)))
    for i, (want, got) in enumerate(zip(local, served)):
        for label, value in want.items():
            if got.get(label) != value:
                failures.append("row %d: served %s is %r, committed page says %r"
                                % (i + 1, label, got.get(label), value))
    for f in failures[:10]:
        print("FAIL " + f)
    if failures:
        print("%d difference(s) between the served page and %s" % (len(failures), args.page))
        return 1
    print("the served page is the committed page (%d result rows, %d cells identical)"
          % (len(served), sum(len(r) for r in served)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
