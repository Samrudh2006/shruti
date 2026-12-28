#!/usr/bin/env python3
"""Write the figures this repository publishes, from the runs that produced them.

A page can print a number; a reader has no way to check it. This file is the
other half: one row per figure, the run file it came from, the command that
reproduces that run, and what the figure actually measures. Another project can
cite this file instead of restating the number, which is the difference between a
figure with a witness and a figure with a claim.

Two things it gets right on purpose:

- A rate is one number in two forms. The fraction is what the harness computes
  and what is stored in the run; the percentage is that fraction times 100,
  rounded for reading. Both sit on the same row, derived from the same field, so
  a citation cannot pick a form the file does not support.
- Latency is two different figures. Turn latency is what a person waits; the
  latency budget is the constant the composite divides by. Each row says which,
  because a latency without its definition is the figure most likely to be
  misread.

    python3 scripts/render_facts.py --write   # derive docs/FACTS.md from runs/
    python3 scripts/render_facts.py --check   # fail when the file and the runs disagree
"""

from __future__ import annotations

import argparse
import glob
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "docs", "FACTS.md")

HEADER = """# The figures this repository publishes

Every number below is computed from a run file in `runs/`, by
`python3 scripts/render_facts.py --write`. Nothing here is typed by hand:
`--check` re-derives this file from the runs and fails when the two disagree, so a
figure and the run behind it cannot drift apart.

A rate is one number in two forms. The fraction is what the harness computes and
what the run stores; the percentage is that fraction times 100, rounded to one
decimal for reading. Both appear on the same row, so a citation cannot quote a
form this file does not support.

Latency is two figures, and they measure different things. **Turn latency** is
what a person waits: the median time to finalise the transcript plus the median
time to the first synthesised audio. The **latency budget** is the constant the
composite divides by. One is measured on the machine named in the run; the other
is a weight in a formula.

"""


def pct(x: float) -> str:
    return "%.1f%%" % (x * 100.0)


def run_command(rel: str, run: dict, cfg: dict) -> list:
    stt = (run.get("stt") or {}).get("spec", "")
    tts = (run.get("tts") or {}).get("spec", "")
    flags = [
        "--suite", run["suite"],
        "--stt", stt,
        "--tts", tts,
        "--data", cfg.get("data", "data"),
        "--out", "runs/" + rel,
        "--limit", str(cfg.get("limit", 0)),
        "--reps", str(cfg.get("reps", 1)),
        "--warmup", str(cfg.get("warmup", 1)),
        "--probe", str(cfg.get("probe_clips", 0)),
        "--tts-clips", str(cfg.get("tts_clips", 0)),
        "--budget", ("%g" % float(cfg.get("budget_ms", 800.0))),
        "--beam", str(cfg.get("beam_size", 1)),
    ]
    return ["shruti run " + " ".join(flags)]


def section(rel: str, data: dict, run: dict) -> str:
    agg = run.get("aggregate") or {}
    score = run.get("score") or {}
    cfg = data.get("config") or {}
    env = data.get("environment") or {}
    n = agg.get("n", 0)
    out = []
    out.append("## %s on %s, %d clip%s\n" % (
        (run.get("stt") or {}).get("spec", "?"), run.get("suite", "?"), n, "" if n == 1 else "s"))
    out.append("- run file: `runs/%s`, id `%s`, created %s" % (rel, run.get("id", ""), data.get("created", "?")))
    out.append("- machine: %s, %s core%s, %s MB, %s, fingerprint `%s`" % (
        env.get("cpu_model", "?"), env.get("cpu_count", "?"),
        "" if env.get("cpu_count") == 1 else "s", env.get("ram_mb", "?"),
        "no GPU" if not env.get("gpu") else str(env.get("gpu")), env.get("fingerprint", "?")))
    out.append("- reproduce:\n")
    out.append("  ```")
    out.append("  shruti fetch --suite %s --n %s --out %s" % (
        run.get("suite", "?"), cfg.get("limit", "?"), cfg.get("data", "data")))
    out.extend("  " + line for line in run_command(rel, run, cfg))
    out.append("  ```\n")
    out.append("| figure | value | stored in the run | what it measures |")
    out.append("| --- | ---: | ---: | --- |")
    if "wer_median" in agg:
        out.append("| median word error rate | %s | %.4f | the median over the %d clips of that clip's own "
                   "word error rate, wrong words divided by reference words |"
                   % (pct(agg["wer_median"]), agg["wer_median"], n))
    if "wer_mean" in agg:
        lo, hi = (agg.get("wer_ci") or [None, None])[:2]
        ci = "" if lo is None else "; 95%% CI %s-%s, percentile bootstrap over the clips" % (pct(lo), pct(hi))
        out.append("| mean word error rate | %s | %.4f | the mean over the same %d clips%s |"
                   % (pct(agg["wer_mean"]), agg["wer_mean"], n, ci))
    if "cer_mean" in agg:
        out.append("| mean character error rate | %s | %.4f | the same clips at character level |"
                   % (pct(agg["cer_mean"]), agg["cer_mean"]))
    if score.get("turn_ms") is not None:
        stt_ms = agg.get("stt_ms_p50")
        tts_ms = (agg.get("tts") or {}).get("synth_ms_p50")
        parts = ""
        if stt_ms is not None and tts_ms is not None:
            parts = (" (median STT finalise %s ms plus median TTS synthesis to first audio %s ms)"
                     % ("{:,.0f}".format(stt_ms), "{:,.0f}".format(tts_ms)))
        out.append("| turn latency | %s ms | %.1f ms | what a person waits%s; not first text, not full decode |"
                   % ("{:,.0f}".format(score["turn_ms"]), score["turn_ms"], parts))
    if score.get("budget_ms") is not None:
        out.append("| latency budget | %s ms | %.1f ms | the constant in VTS = 100 x quality x "
                   "800/(800 + turn_ms); a weight in a formula, not a measurement |"
                   % ("{:,.0f}".format(score["budget_ms"]), score["budget_ms"]))
    if score.get("vts") is not None:
        out.append("| VTS | %.1f | %.2f | the composite: 100 x quality x 800/(800 + turn_ms), "
                   "quality the geometric mean of STT quality and round-trip quality |"
                   % (score["vts"], score["vts"]))
    out.append("")
    return "\n".join(out)


def render() -> str:
    parts = [HEADER]
    for path in sorted(glob.glob(os.path.join(ROOT, "runs", "*.json"))):
        rel = os.path.basename(path)
        data = json.load(open(path, encoding="utf-8"))
        for run in data.get("runs", []):
            if run.get("synthetic") or not run.get("aggregate"):
                continue
            parts.append(section(rel, data, run))
    return "\n".join(parts).rstrip() + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    if not (args.write or args.check):
        ap.error("give --write or --check")
    text = render()
    if args.write:
        with open(OUT, "w", encoding="utf-8") as fh:
            fh.write(text)
        print("wrote docs/FACTS.md from %d run files" % len(glob.glob(os.path.join(ROOT, "runs", "*.json"))))
        return 0
    if not os.path.exists(OUT):
        print("FAIL docs/FACTS.md does not exist")
        return 1
    got = open(OUT, encoding="utf-8").read()
    if got != text:
        # Point at the first line that differs rather than dumping two documents.
        a, b = got.splitlines(), text.splitlines()
        for i in range(min(len(a), len(b))):
            if a[i] != b[i]:
                print("FAIL docs/FACTS.md line %d says %r, the runs say %r" % (i + 1, a[i], b[i]))
                break
        else:
            print("FAIL docs/FACTS.md and the runs differ in length (%d against %d lines)"
                  % (len(a), len(b)))
        return 1
    print("docs/FACTS.md matches the runs it is derived from (%d lines)" % len(got.splitlines()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
