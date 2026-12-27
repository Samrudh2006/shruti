#!/usr/bin/env python3
"""The rendered tables must say what the committed runs say.

`shruti report` renders `docs/MEASUREMENTS.md` and `docs/results.csv` from
`runs/*.json`. Until this check existed, nothing read those two files back:
`check_page.py` compares the site's table with the runs, and `check_runs_copy.py`
compares the site's copy of the JSON with the JSON, so a hand-edited WER in
either rendered file passed every guard in the repository.

    python3 scripts/check_measurements.py
"""

from __future__ import annotations

import csv
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_runs() -> dict:
    runs = {}
    for path in sorted(glob.glob(os.path.join(ROOT, "runs", "*.json"))):
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        for run in data.get("runs", []):
            agg, score = run.get("aggregate") or {}, run.get("score") or {}
            if not agg or not score:
                continue
            runs[(run["stt"]["spec"], run["suite"], agg["n"])] = (agg, score, os.path.basename(path))
    return runs


def close(a: float, b: float, tol: float = 1e-6) -> bool:
    return abs(float(a) - float(b)) <= tol


def check_csv(runs: dict, failures: list) -> int:
    checks = 0
    path = os.path.join(ROOT, "docs", "results.csv")
    with open(path, encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    for row in rows:
        key = (row["model"], row["suite"], int(row["n"]))
        checks += 1
        if key not in runs:
            failures.append(f"results.csv: row {key} has no committed run under runs/")
            continue
        agg, score, origin = runs[key]
        want = {"wer": agg["wer_mean"], "cer": agg["cer_mean"], "rtf": agg["rtf_mean"],
                "vts": score["vts"]}
        for column, value in want.items():
            if column not in row or row[column] == "":
                continue
            checks += 1
            if not close(row[column], value):
                failures.append(f"results.csv: {key} says {column} {row[column]}, "
                                f"{origin} says {value}")
    return checks


ROW = re.compile(r"^\|\s*`(faster-whisper:[^`]+)`\s*\|")


def check_markdown(runs: dict, failures: list) -> int:
    checks = 0
    path = os.path.join(ROOT, "docs", "MEASUREMENTS.md")
    text = open(path, encoding="utf-8").read()
    # Only the first table (the per-run one) has this shape: model, corpus, n, WER,
    # CI, CER, script, STT p50, STT p95, RTF, TTFT, TTS, round-trip, turn, VTS.
    for line in text.splitlines():
        if not ROW.match(line):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 15:
            continue
        model = cells[0].strip("`")
        suite, n, wer, ci, cer, rtf, vts = (cells[1], cells[2], cells[3], cells[4],
                                            cells[5], cells[9], cells[14].strip("*"))
        key = (model, suite, int(n))
        checks += 1
        if key not in runs:
            failures.append(f"MEASUREMENTS.md: row {key} has no committed run under runs/")
            continue
        agg, score, origin = runs[key]
        lo, hi = (agg.get("wer_ci") or [0, 0])[:2]
        want = {"WER": f"{agg['wer_mean']:.3f}", "95% CI": f"{lo:.2f}-{hi:.2f}",
                "CER": f"{agg['cer_mean']:.3f}", "RTF": f"{agg['rtf_mean']:.3f}",
                "VTS": f"{score['vts']:.1f}"}
        got = {"WER": wer, "95% CI": ci, "CER": cer, "RTF": rtf, "VTS": vts}
        for what, value in want.items():
            checks += 1
            if got[what] != value:
                failures.append(f"MEASUREMENTS.md: {key} says {what} {got[what]!r}, "
                                f"{origin} says {value!r}")
    return checks


def main() -> int:
    runs = load_runs()
    failures: list[str] = []
    checks = check_csv(runs, failures) + check_markdown(runs, failures)
    for f in failures:
        print(f"FAIL {f}")
    if failures:
        print(f"{len(failures)} of {checks} checks failed")
        return 1
    print(f"rendered tables match the committed runs ({checks} checks over {len(runs)} runs)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
