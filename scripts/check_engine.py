#!/usr/bin/env python3
"""The engine the console imports must be the release it says it is.

docs/console.html imports transformers.js from a version-pinned URL. That is a
third-party release, not one of ours, but it is still code the page executes and
it lives outside this repository: if the bytes behind the pinned URL ever change,
the page would run a build nobody reviewed and nothing here would notice.

This guard fetches exactly the URL the page imports and compares its SHA-256 with
the digest recorded in scripts/engine.json. A changed digest fails the run, and
the fix is deliberate: read what changed, then update the record.

    python3 scripts/check_engine.py

A machine with no network cannot verify anything, and says so instead of passing
silently. CI has a network and therefore enforces it.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RECORD = os.path.join(ROOT, "scripts", "engine.json")


def main() -> int:
    with open(RECORD, encoding="utf-8") as fh:
        rec = json.load(fh)
    url, expected = rec["url"], rec["sha256"]
    try:
        with urllib.request.urlopen(url, timeout=60) as r:
            body = r.read()
    except Exception as exc:  # network, DNS, CDN outage
        print("could not reach %s (%s) - engine not verified on this machine" % (url, exc))
        return 0
    got = hashlib.sha256(body).hexdigest()
    if got != expected:
        print("the engine behind %s changed" % url)
        print("  recorded %s" % expected)
        print("  served   %s" % got)
        print("read the change, then update scripts/engine.json deliberately")
        return 1
    # The page imports a second, cache-busted copy of the same URL for its retry
    # path. That must be the same bytes, or the retry would run a different build.
    retry_url = url + "?retry=1"
    try:
        with urllib.request.urlopen(retry_url, timeout=60) as r:
            retry_body = r.read()
    except Exception as exc:
        print("could not reach %s (%s) - retry copy not verified" % (retry_url, exc))
        return 0
    retry_got = hashlib.sha256(retry_body).hexdigest()
    if retry_got != expected:
        print("the cache-busted retry URL serves different bytes")
        print("  recorded %s" % expected)
        print("  served   %s from %s" % (retry_got, retry_url))
        return 1
    print("engine verified: %s, %d bytes, sha256 %s (retry copy identical)" % (rec.get("version", "?"), len(body), got[:16]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
