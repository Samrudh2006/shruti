#!/usr/bin/env python3
"""The stat strip under the hero must say what the runs say.

Three of its four tiles are claims about the committed runs, and until this guard
existed nothing read them back. The script-purity tile said "0.00 ... for whisper
tiny and base on Telugu and Hindi" while the table four lines below it showed base
on Hindi at 0.08: the page contradicted itself, and both figures were hand-written.

    python3 scripts/check_stats_strip.py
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
TILE = re.compile(r'<div class="stat"><b>([^<]+)</b><span>([^<]*)</span></div>')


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
                "file": os.path.basename(path),
                "model": run["stt"]["spec"].split(":")[-1],
                "suite": run["suite"],
                "partial": "reps" in os.path.basename(path),
                "n": agg["n"],
                "script": agg["script_purity"],
            })
    return runs


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--page", default=PAGE)
    args = parser.parse_args()
    page = open(args.page, encoding="utf-8").read()
    tiles = TILE.findall(page)
    runs = load_runs()
    failures: list[str] = []
    checks = 0

    def tile(keyword: str):
        for figure, caption in tiles:
            if keyword in caption:
                return figure.strip(), caption
        return None, None

    full = [r for r in runs if not r["partial"]]

    figure, caption = tile("committed runs")
    checks += 1
    if figure is None:
        failures.append("no measured-runs tile in the stat strip: the markup changed shape")
    else:
        # Eight committed runs, of which seven are the standard 12-clip runs and one is a
        # 5-repeat run of a pipeline already counted. The tile says both; the heading used
        # to blur them into "eight pipelines", which the runs do not hold.
        want = str(len(runs))
        if figure != want:
            failures.append(f"committed-runs tile says {figure!r}, runs/ holds {want} runs")
        checks += 1
        if caption and "seven pipelines" in caption and len(full) != 7:
            failures.append(f"the tile says seven pipelines, runs/ holds {len(full)} full runs")

    figure, _ = tile("clips per corpus")
    checks += 1
    if figure is None:
        failures.append("no clips-per-corpus tile in the stat strip")
    else:
        counts = sorted({r["n"] for r in full})
        if not figure.isdigit() or counts != [int(figure)]:
            failures.append(f"clips tile says {figure!r}, the full runs hold "
                            f"{counts} clips each")

    figure, caption = tile("script purity")
    checks += 1
    if figure is None:
        failures.append("no script-purity tile in the stat strip")
    else:
        indic = [r for r in full if r["model"] in ("tiny", "base") and r["suite"] in ("fleurs-te", "fleurs-hi")]
        want = "%.2f" % max(r["script"] for r in indic)
        if figure != want:
            worst = max(indic, key=lambda r: r["script"])
            failures.append(f"script-purity tile says {figure!r}, the highest such run is "
                            f"{want} ({worst['model']} on {worst['suite']}, "
                            f"{worst['file']})")

    for line in failures:
        print(f"FAIL {line}")
    if failures:
        print(f"{len(failures)} of {checks} checks failed")
        return 1
    print(f"stat strip matches the committed runs ({checks} checks over {len(tiles)} tiles)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
