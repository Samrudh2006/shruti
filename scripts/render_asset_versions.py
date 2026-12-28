#!/usr/bin/env python3
"""A script tag must carry a token derived from the file it loads.

GitHub Pages serves JavaScript with `max-age=600`. A visitor who has been to the
page before keeps running the previous sample-run.js for up to ten minutes after a
deploy, which looks exactly like a fix that did not work: the HTML is new, the
script is old, and nothing says so. Twice in one night that cost a round of
debugging on this repository.

The token is the first twelve hex characters of the file's SHA-256. It changes
when the bytes change, so the URL changes with it, and a deploy is visible on the
next load.

    python3 scripts/render_asset_versions.py --write   # stamp the pages
    python3 scripts/render_asset_versions.py --check   # fail on a stale token

--check is what runs in the guard sweep: a page whose token does not match the
file it loads is a page that will serve a stale script.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# page, assets it loads from this repository
PAIRS = {
    "docs/index.html": ["mech.js", "sample-run.js"],
}


def token(rel: str) -> str:
    with open(os.path.join(ROOT, "docs", rel), "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()[:12]


def pattern(asset: str) -> re.Pattern:
    return re.compile(r'(src=")((?:\./)?' + re.escape(asset) + r')(?:\?v=[0-9a-f]*)?(")')


def stamp(text: str, asset: str, tok: str) -> str:
    return pattern(asset).sub(lambda m: m.group(1) + m.group(2) + "?v=" + tok + m.group(3), text)


def current(text: str, asset: str) -> str | None:
    m = pattern(asset).search(text)
    if not m:
        return None
    whole = m.group(0)
    v = re.search(r"\?v=([0-9a-f]*)", whole)
    return v.group(1) if v else ""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true", help="stamp the pages")
    ap.add_argument("--check", action="store_true", help="fail if a token is stale")
    args = ap.parse_args()
    if not (args.write or args.check):
        ap.error("give --write or --check")

    stale = 0
    checked = 0
    for page, assets in PAIRS.items():
        path = os.path.join(ROOT, page)
        text = open(path, encoding="utf-8").read()
        out = text
        for asset in assets:
            tok = token(asset)
            got = current(out, asset)
            checked += 1
            if got is None:
                print("FAIL %s does not load %s at all" % (page, asset))
                stale += 1
                continue
            if got != tok:
                if args.write:
                    out = stamp(out, asset, tok)
                else:
                    print("FAIL %s loads %s?v=%s, the file hashes to %s"
                          % (page, asset, got or "(none)", tok))
                    stale += 1
        if out != text:
            open(path, "w", encoding="utf-8").write(out)
            print("stamped %s" % page)

    if args.write:
        print("%d script tags stamped from the files they load" % checked)
        return 0
    if stale:
        print("%d of %d script tags carry a stale token" % (stale, checked))
        return 1
    print("every script tag carries the digest of the file it loads (%d tags)" % checked)
    return 0


if __name__ == "__main__":
    sys.exit(main())
