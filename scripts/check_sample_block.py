#!/usr/bin/env python3
"""The run box's published row must be the committed run, and must be on the page.

The landing page shows a result before any model loads: the transcript, the word
error rate, the wrong-word count, the decode time on the measured machine, the
clip's sha256. Those figures are written into docs/index.html, which is what makes
them appear at first paint - and also what lets them drift from the run file that
produced them, silently, on a page whose whole argument is that a number is worth
what its record is worth.

This guard holds the page to docs/runs/en-tiny.json, the clip record to
docs/sample-clip.json, and the committed wav to the sha256 both of them name.

    python3 scripts/check_sample_block.py

It also checks the shape that makes the block honest rather than a claim: the
result block must not be hidden at load (the published row is what a reader sees
while the model loads), the block must name the run file and the clip id it was
taken from, and the script that recomputes it must be the one the page loads.
"""

from __future__ import annotations

import hashlib
import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = os.path.join(ROOT, "docs", "index.html")
SCRIPT = os.path.join(ROOT, "docs", "sample-run.js")
CLIP = os.path.join(ROOT, "docs", "sample-clip.json")


def _text(page: str, pattern: str, what: str, failures: list) -> str:
    m = re.search(pattern, page, re.S)
    if not m:
        failures.append("the page has no %s (%s)" % (what, pattern))
        return ""
    return html.unescape(re.sub(r"<[^>]+>", "", m.group(1))).strip()


def main() -> int:
    page = open(PAGE, encoding="utf-8").read()
    script = open(SCRIPT, encoding="utf-8").read()
    failures: list[str] = []
    checks = 0

    # The block must exist, name its sources, and not be hidden at load.
    m = re.search(r'<div class="runbox" id="sample"([^>]*)>', page)
    if not m:
        print("FAIL the page has no run box")
        return 1
    attrs = dict(re.findall(r'data-([\w-]+)="([^"]*)"', m.group(1)))
    checks += 1
    for key in ("run", "run-id", "clip"):
        if not attrs.get(key):
            failures.append("the run box does not name its data-%s" % key)
    result = re.search(r'<div class="([^"]*)" id="sample-result">', page)
    checks += 1
    if not result:
        failures.append("the page has no #sample-result block")
    elif "hidden" in result.group(1).split():
        failures.append("#sample-result is hidden at load: the published row is the cold start")

    run_rel = attrs.get("run", "")
    run_id = attrs.get("run-id", "")
    clip_id = attrs.get("clip", "")

    # The run file the page names must be the committed one, byte for byte.
    run_path = os.path.join(ROOT, "docs", run_rel)
    committed = os.path.join(ROOT, run_rel)  # the harness writes runs/, the page ships docs/runs/
    checks += 1
    if not os.path.exists(run_path):
        failures.append("docs/%s does not exist" % run_rel)
        run = None
    else:
        run = json.load(open(run_path, encoding="utf-8"))
        checks += 1
        if not os.path.exists(committed):
            failures.append("%s is not in the repository root either" % run_rel)
        elif open(run_path, "rb").read() != open(committed, "rb").read():
            failures.append("docs/%s is not the bytes of %s" % (run_rel, run_rel))

    clip_record = json.load(open(CLIP, encoding="utf-8"))
    clip_run = None
    if run is not None:
        chosen = [r for r in run.get("runs", []) if r.get("id") == run_id]
        checks += 1
        if not chosen:
            failures.append("no run with id %r in %s" % (run_id, run_rel))
        else:
            clip_run = next((c for c in chosen[0].get("clips", []) if c.get("id") == clip_id), None)
            checks += 1
            if clip_run is None:
                failures.append("run %r has no clip %r" % (run_id, clip_id))

    if clip_run is not None:
        ref_words = len([w for w in re.sub(r"[^\w\s]", " ", clip_run["ref"].lower()).split() if w])
        want = {
            "sample-hyp": clip_run["hyp"],
            "sample-wer": "%.4f" % clip_run["wer"],
            "sample-words": "%d / %d" % (round(clip_run["wer"] * ref_words), ref_words),
            "sample-decode": "%.2f s" % (clip_run["stt_ms"] / 1000.0),
            "sample-audio": "%.2f s" % clip_run["duration_s"],
            "sample-ref": clip_run["ref"],
        }
        for element, expected in want.items():
            got = _text(page, r'id="%s"[^>]*>(.*?)<' % element, element, failures)
            checks += 1
            if got and got != expected:
                failures.append("#%s says %r, %s clip %s says %r"
                                % (element, got, run_rel, clip_id, expected))

    # The clip the page runs must be the clip committed beside it.
    wav = os.path.join(ROOT, "docs", clip_record["audio"])
    checks += 1
    if not os.path.exists(wav):
        failures.append("docs/%s is not committed" % clip_record["audio"])
    else:
        digest = hashlib.sha256(open(wav, "rb").read()).hexdigest()
        checks += 1
        if digest != clip_record["sha256"]:
            failures.append("docs/%s hashes to %s, sample-clip.json says %s"
                            % (clip_record["audio"], digest[:12], clip_record["sha256"][:12]))
        shown = _text(page, r'id="sample-sha"[^>]*>(.*?)<', "sample-sha", failures)
        checks += 1
        if shown and shown != clip_record["sha256"][:12]:
            failures.append("the page prints clip sha256 %r, the clip hashes to %r"
                            % (shown, clip_record["sha256"][:12]))
        checks += 1
        if clip_run is not None and clip_run.get("ref") != clip_record["reference"]:
            failures.append("the run's reference and the committed clip's reference differ")

    # The page must load the script that recomputes the row, and that script must read
    # the same run file the block names.
    checks += 1
    # The tag carries a digest of the file it loads (?v=...), because Pages serves it with
    # max-age=600 and a deploy is otherwise invisible for ten minutes. This compared the bare
    # tag and went red the moment the digest was added.
    load = re.search(r'src="\./sample-run\.js(\?v=([0-9a-f]+))?"', page)
    if load is None:
        failures.append("the page does not load ./sample-run.js")
    elif load.group(1) is None:
        failures.append("the page loads ./sample-run.js with no version, and Pages serves it "
                        "with max-age=600: a deploy can be invisible for ten minutes")
    checks += 1
    if '"%s"' % ("./" + run_rel) not in script:
        failures.append("sample-run.js does not fetch ./%s" % run_rel)
    checks += 1
    if "sample-result\").classList.add(\"hidden\")" in script.replace(" ", ""):
        failures.append("sample-run.js hides the result block when the run starts: "
                        "that is the overlay this block exists to avoid")

    for f in failures:
        print("FAIL %s" % f)
    if failures:
        print("%d of %d checks failed" % (len(failures), checks))
        return 1
    print("the run box shows the published row from %s clip %s, and the clip hashes to %s (%d checks)"
          % (run_rel, clip_id, clip_record["sha256"][:12], checks))
    return 0


if __name__ == "__main__":
    sys.exit(main())
