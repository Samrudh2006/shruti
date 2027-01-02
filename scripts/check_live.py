#!/usr/bin/env python3
"""The page the world is served must be the page in the repository.

Every other guard reads docs/index.html from disk, which proves the repository is
self-consistent and says nothing about what GitHub Pages is serving. A deploy that
silently did not happen, or happened from an older commit, leaves a page whose
numbers are stale while every guard in the repository stays green.

    python3 scripts/check_live.py
    python3 scripts/check_live.py --url https://example.test/

A fetch that fails is reported as unverified rather than as a pass: no network is
not the same as a matching page. Both unverified branches exit 3 - they returned 0
until 2027-01-02, which is the exit code that means pass, so a run that could not
look reported success in the one word a caller reads.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request

LIVE = "https://samrudh2006.github.io/shruti/"
PAGE = "docs/index.html"
RUNS = "https://api.github.com/repos/Samrudh2006/shruti/actions/runs?per_page=10"


def deployed_sha() -> str:
    """The commit the last successful Pages deployment was built from.

    Without it this check cannot tell a stale deploy from a stale page: on every
    push that changes the page, CI runs while Pages is still deploying the previous
    commit, and a plain comparison would call that a failure. The deployment's own
    commit says which of the two it is.
    """
    try:
        with urllib.request.urlopen(RUNS, timeout=20) as resp:
            data = json.load(resp)
    except (urllib.error.URLError, OSError, TimeoutError, ValueError):
        return ""
    for run in data.get("workflow_runs", []):
        if "pages build and deployment" in (run.get("name") or "") and run.get("conclusion") == "success":
            return (run.get("head_sha") or "")[:7]
    return ""


def head_sha() -> str:
    out = subprocess.run(["git", "-C", os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                          "rev-parse", "--short=7", "HEAD"], capture_output=True, text=True)
    return out.stdout.strip()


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
        # 3, not 0. The docstring above says an unverified answer is not a pass, and 0 is the
        # exit code that means pass: a run that could not look reported success in the one word
        # a caller reads. Found by sweeping every served-site guard for the exit code its
        # cannot-decide branch returns.
        return 3

    served = rows(served_html)
    deployed = deployed_sha()
    head = head_sha()
    # The bytes decide first, the run list only when they disagree. The record is a hint, not the
    # deploy: ioctrace's site served the commit's exact bytes while pages-build-deployment's list
    # stopped three commits earlier, and a guard that reads the list first calls that a lag that
    # does not exist. So a page whose rows match this checkout is the committed page, whatever
    # the API says; the record is consulted only to explain a difference it might account for.
    if served == local and served:
        print("the served page is the committed page (%d result rows, %d cells identical, "
              "decided from the bytes%s)"
              % (len(served), sum(len(r) for r in served),
                 "" if not deployed or not head or deployed == head
                 else "; the deployment record names %s and this checkout is %s, and the page "
                      "matches anyway" % (deployed[:7], head[:7])))
        return 0
    if deployed and head and deployed != head:
        print("unverified: GitHub Pages last deployed %s and this checkout is %s, so a "
              "difference here would be the deploy, not the page" % (deployed, head))
        return 3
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
