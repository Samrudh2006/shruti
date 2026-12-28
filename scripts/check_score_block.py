#!/usr/bin/env python3
"""The score panel must say what the committed runs say.

`check_page.py` reads the big results table, where every cell carries a data-label.
The panel beside the hero is hand-written markup of a different shape - a row of
divs - so nothing read it back: a hand-edited "WER 0.160" or a "24.0" in that block
passed every guard in the repository. It is the first figure a visitor reads.

    python3 scripts/check_score_block.py
    python3 scripts/check_score_block.py --page /tmp/copy.html
"""

from __future__ import annotations

import argparse
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = os.path.join(ROOT, "docs", "index.html")

ROW = re.compile(
    r'<div class="row"><div><b>([a-z0-9.\-]+)</b> on ([a-z0-9\-]+)'
    r'<div class="sub">WER ([\d.]+) &middot; turn ([\d.]+) s &middot; script ([\d.]+)</div>'
    r'</div><div class="big( zero)?">([\d.]+)</div></div>'
)


def load_runs() -> list:
    runs = []
    for path in sorted(glob.glob(os.path.join(ROOT, "runs", "*.json"))):
        data = json.load(open(path, encoding="utf-8"))
        for run in data.get("runs", []):
            if run.get("synthetic"):
                continue
            agg, score = run.get("aggregate") or {}, run.get("score") or {}
            if not agg or not score:
                continue
            runs.append({
                "file": os.path.basename(path),
                "model": run["stt"]["spec"].split(":")[-1],
                "suite": run["suite"],
                "partial": "reps" in os.path.basename(path),
                "n": agg["n"],
                "wer": agg["wer_mean"],
                "script": agg["script_purity"],
                "turn_s": score["turn_ms"] / 1000.0,
                "vts": score["vts"],
            })
    return runs


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--page", default=PAGE)
    args = parser.parse_args()

    page = open(args.page, encoding="utf-8").read()
    block = page.split('<div class="score">', 1)
    if len(block) < 2:
        print("FAIL the page has no score panel to check")
        return 1
    body = block[1].split('<div class="stats">', 1)[0]
    rows = ROW.findall(body)
    runs = load_runs()
    failures: list[str] = []
    checks = 0

    if not rows:
        failures.append("the score panel holds no row this guard can read: the markup "
                        "changed shape and the guard would otherwise pass on nothing")

    for model, suite, wer, turn, script, zero, vts in rows:
        # A partial run (reps) is a different measurement and is never the row a
        # corpus's headline figure should come from; take the full run.
        candidates = [r for r in runs
                      if r["model"] == model and r["suite"] == suite and not r["partial"]]
        if not candidates:
            failures.append(f"{model} on {suite}: no committed full run under runs/")
            continue
        run = max(candidates, key=lambda r: r["n"])
        expected = [
            ("WER", wer, f"{run['wer']:.3f}"),
            ("turn", turn, f"{run['turn_s']:.2f}"),
            ("script", script, f"{run['script']:.2f}"),
            ("VTS", vts, f"{run['vts']:.1f}"),
        ]
        for what, got, want in expected:
            checks += 1
            if got != want:
                failures.append(f"{model} on {suite}: panel says {what} {got!r}, "
                                f"{run['file']} says {want!r}")
        # The panel greys a zero score; the class is part of the claim, so a row that
        # reads 0.0 without it, or any other value carrying it, is drift too.
        checks += 1
        want_zero = expected[3][2] == "0.0"
        if bool(zero) != want_zero:
            failures.append(f"{model} on {suite}: VTS {vts} is marked "
                            f"{'zero' if zero else 'not zero'}, the run's score is {run['vts']:.3f}")

    for line in failures:
        print(f"FAIL {line}")
    if failures:
        print(f"{len(failures)} of {checks} checks failed")
        return 1
    print(f"score panel matches the committed runs ({checks} checks over {len(rows)} rows)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
