#!/usr/bin/env python3
"""The page's figures must be the ones the committed runs produce.

docs/index.html is hand-written and runs/*.json are machine-written, so the two drift
the moment either moves. Every number the page shows for a run - word error rate, turn
latency, the composite score - is re-derived here from the run file that produced it.

    python3 scripts/check_page.py
"""

from __future__ import annotations

import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = os.path.join(ROOT, "docs", "index.html")


def main() -> int:
    page = open(PAGE, encoding="utf-8").read()
    failures: list[str] = []
    checks = 0

    for path in sorted(glob.glob(os.path.join(ROOT, "runs", "*.json"))):
        data = json.load(open(path, encoding="utf-8"))
        for run in data.get("runs", []):
            if run.get("synthetic"):
                continue
            agg, score = run.get("aggregate") or {}, run.get("score") or {}
            if not agg or not score:
                continue
            suite = run["suite"]
            # Only runs the page actually presents are checked against it.
            if suite not in page:
                continue
            # Find the row the page presents for this run and compare cell by cell.
            pipeline = run["stt"]["spec"].split(":")[-1]
            # A partial run is presented as such; the page labels it, and the label is
            # part of the claim, so it is checked rather than assumed.
            corpus = f"{suite} (partial)" if "reps" in os.path.basename(path) else suite
            row = None
            for line in page.splitlines():
                if "<tr>" not in line or "data-label=\"WER\"" not in line:
                    continue
                cells = [re.sub(r"<[^>]+>", "", c).strip()
                         for c in re.findall(r"<td[^>]*>(.*?)</td>", line)]
                if len(cells) >= 7 and cells[0] == pipeline and cells[1] == corpus:
                    row = [c.strip() for c in cells]
                    break
            checks += 1
            if row is None:
                failures.append(f"{os.path.basename(path)}: page has no row for "
                                f"{pipeline} on {corpus}")
                continue
            expected = [str(agg["n"]), f"{agg['wer_mean']:.3f}", f"{agg['script_purity']:.2f}",
                        f"{score['turn_ms'] / 1000:.2f} s", f"{score['vts']:.1f}"]
            for got, want, what in zip(row[2:7], expected,
                                       ("n", "WER", "script", "turn", "VTS")):
                checks += 1
                if got != want:
                    failures.append(f"{os.path.basename(path)}: row {pipeline}/{corpus} says "
                                    f"{what} {got!r}, the run says {want!r}")
            checks += 1
            if agg["n"] != len(run.get("clips", [])):
                failures.append(f"{os.path.basename(path)}: aggregate says {agg['n']} clips, "
                                f"the run holds {len(run.get('clips', []))}")

    for f in failures:
        print(f"FAIL {f}")
    if failures:
        print(f"{len(failures)} of {checks} checks failed")
        return 1
    print(f"page numbers match the committed runs ({checks} checks)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
