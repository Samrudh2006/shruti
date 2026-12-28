#!/usr/bin/env python3
"""The chart on the landing page must draw the runs it names.

Eight bars, one per committed run, drawn to one scale, and a caption that promises "each
bar names its run and its WER on hover". Every bar's tooltip said "measured run": the
caption described a chart that did not exist, and nothing compared the bar heights with the
word error rates they claim to show.

    python3 scripts/check_wave_chart.py
    python3 scripts/check_wave_chart.py --page /tmp/copy.html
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

# The axis the chart is drawn on: bars sit on y=120 and the 1.0 gridline is at y=44.5, so
# one unit of word error rate is 74.5 px. Checked against the drawing, not assumed.
PX_PER_UNIT = 74.5
BAR = re.compile(r'<rect x="[\d.]+" y="[\d.]+" width="[\d.]+" height="([\d.]+)"[^>]*>'
                 r'<title>([^<]*)</title></rect>')
CAPTION = re.compile(r'<p class="wavecap">(.*?)</p>', re.S)


def load_runs() -> list:
    runs = []
    for path in sorted(glob.glob(os.path.join(ROOT, "runs", "*.json"))):
        data = json.load(open(path, encoding="utf-8"))
        for run in data.get("runs", []):
            if run.get("synthetic"):
                continue
            agg = run.get("aggregate") or {}
            if not agg:
                continue
            runs.append({
                "file": os.path.basename(path)[:-5],
                "model": run["stt"]["spec"].split(":")[-1],
                "suite": run["suite"],
                "wer": agg["wer_mean"],
                "reps": run.get("reps"),
            })
    return runs


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--page", default=PAGE)
    args = parser.parse_args()
    page = open(args.page, encoding="utf-8").read()
    bars = BAR.findall(page)
    runs = load_runs()
    failures: list[str] = []
    checks = 0

    if not bars:
        print("FAIL no bars found in the chart: the markup changed shape")
        return 1

    drawn = []
    for height, title in bars:
        checks += 1
        wer = float(height) / PX_PER_UNIT
        match = re.match(r"(\w+) on ([\w-]+)( \(\d+ repeats\))? \u00b7 WER ([\d.]+)$", title)
        if not match:
            failures.append(f"a bar {height} px tall is titled {title!r}, which names no run "
                            f"and no word error rate")
            continue
        model, suite, reps, stated = match.groups()
        candidates = [r for r in runs
                      if r["model"] == model and r["suite"] == suite
                      and (f" ({r['reps']} repeats)" if reps else "") == (reps or "")
                      and f"{r['wer']:.3f}" == stated]
        if not candidates:
            failures.append(f"bar {title!r} names no committed run")
            continue
        run = candidates[0]
        checks += 1
        if abs(run["wer"] - wer) > 0.005:
            failures.append(f"bar {title!r} is {height} px, which is WER {wer:.3f} on this "
                            f"axis, but the run says {run['wer']:.4f}")
        drawn.append(run)

    checks += 1
    drawn_files = sorted(r["file"] for r in drawn)
    run_files = sorted(r["file"] for r in runs)
    if drawn_files != run_files:
        failures.append(f"the chart draws {drawn_files} and runs/ holds {run_files}")

    caption = CAPTION.search(page)
    checks += 1
    if not caption:
        failures.append("the chart has no caption")
    elif drawn:
        text = caption.group(1)
        tallest, shortest = max(r["wer"] for r in drawn), min(r["wer"] for r in drawn)
        for word, value in (("tallest", tallest), ("shortest", shortest)):
            checks += 1
            if f"({value:.2f})" not in text:
                failures.append(f"the caption's {word} figure is not {value:.2f}, which is "
                                f"what the bars show")

    for line in failures:
        print(f"FAIL {line}")
    if failures:
        print(f"{len(failures)} of {checks} checks failed")
        return 1
    print(f"the chart draws every committed run on its axis and names each one "
          f"({checks} checks over {len(bars)} bars)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
