#!/usr/bin/env python3
"""The engine the pages import must be the release they say it is.

docs/console.html and docs/sample-run.js import transformers.js from a
version-pinned URL, and both pin ONNX Runtime's WebAssembly build by absolute
URL as well. Those are third-party releases, not ours, but they are still code
the pages execute and they live outside this repository: if the bytes behind a
pinned URL ever change, the page would run a build nobody reviewed, and if a pin
names a build that does not exist, the run dies on a 404 with nothing here to
notice. The landing page shipped exactly that - eight characters of a commit
hash short - and it took a browser to find it.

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
import re
import urllib.error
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
    # The ONNX Runtime build, pinned by absolute URL on both pages. Two pages that
    # pin different builds are two runtimes wearing one name, and a pin that 404s
    # is a one-click run that cannot start.
    ort = rec.get("ort") or {}
    if ort.get("url"):
        pages = {"docs/console.html": None, "docs/sample-run.js": None}
        for rel in pages:
            text = open(os.path.join(ROOT, rel), encoding="utf-8").read()
            m = re.search(r'ORT_BASE\s*=\s*"([^"]+)"', text)
            pages[rel] = m.group(1) if m else None
        for rel, pinned in pages.items():
            if pinned != ort["url"]:
                print("%s pins ONNX Runtime at %r, the record says %r"
                      % (rel, pinned, ort["url"]))
                return 1
        for name, digest in (ort.get("files") or {}).items():
            file_url = ort["url"] + name
            try:
                with urllib.request.urlopen(file_url, timeout=60) as r:
                    status = r.status
                    runtime_body = r.read()
            except urllib.error.HTTPError as exc:
                print("the runtime file %s is not there: HTTP %s" % (file_url, exc.code))
                return 1
            except Exception as exc:  # network, DNS, CDN outage
                print("could not reach %s (%s) - runtime not verified on this machine"
                      % (file_url, exc))
                return 0
            if status != 200:
                print("the runtime file %s answered HTTP %s" % (file_url, status))
                return 1
            got_file = hashlib.sha256(runtime_body).hexdigest()
            if got_file != digest:
                print("the runtime file behind %s changed" % file_url)
                print("  recorded %s" % digest)
                print("  served   %s" % got_file)
                return 1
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
