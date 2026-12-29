#!/usr/bin/env python3
"""Write results/figures.json: every figure this repository publishes, with its source.

A citation needs three things: the number, the file it came from, and where in that
file to look. This file carries all three for every figure the page, the README and
the hub publish, so a citing project reads this file at HEAD and never needs a
commit to be the gate. The commit is provenance; the file is the witness.

The file is generated, not written: each entry names a source file and the key path
inside it, and the value is read out of that file. `--check` re-resolves every entry
and re-derives the file, so a value edited by hand, a run that moved, or an entry
that lost its source all fail.

    python3 scripts/render_figures.py --write   # derive results/figures.json
    python3 scripts/render_figures.py --check   # fail on any disagreement

An entry whose figure has no field to read - a claim in prose - carries
`derivable: false` and an empty key list; the check then requires the value to
appear in the file that explains it, so it cannot quietly change there either.
"""

from __future__ import annotations

import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "results", "figures.json")
VERSION = "0.1.0"

# The figures, and the field each one is read from. `keys` are dotted paths; an
# integer segment indexes a list. Two keys are joined with "/" in the value, which
# is how a pair like "37/37" is published from two fields.
SOURCES = [
    {
        "name": "Median word error rate, whisper-base on FLEURS English",
        "hub_name": "Median word error rate",
        "file": "runs/en-base.json",
        "keys": ["runs.0.aggregate.wer_median"],
        "note": "published as 1.8% over 12 clips; the field holds the fraction, so the "
                "percentage is that number times 100",
    },
    {
        "name": "Mean word error rate, whisper-base on FLEURS English",
        "hub_name": "Mean word error rate",
        "file": "runs/en-base.json",
        "keys": ["runs.0.aggregate.wer_mean"],
        "note": "published as 10.4%; 95% CI 0.0193-0.2433, percentile bootstrap over the clips",
    },
    {
        "name": "Lower bound of the 95% CI on mean word error rate",
        "file": "runs/en-base.json",
        "keys": ["runs.0.aggregate.wer_ci.0"],
        "note": "the low end of the percentile bootstrap over the 12 clips; the README header "
                "draws it as 0.019 and the page prints it as 0.02",
    },
    {
        "name": "Upper bound of the 95% CI on mean word error rate",
        "file": "runs/en-base.json",
        "keys": ["runs.0.aggregate.wer_ci.1"],
        "note": "the high end of the same interval; the README header draws it as 0.243 and the "
                "page prints it as 0.24",
    },
    {
        "name": "Clips measured, whisper-base on FLEURS English",
        "file": "runs/en-base.json",
        "keys": ["runs.0.aggregate.n"],
        "note": "FLEURS English validation clips, each scored against its own transcript",
    },
    {
        "name": "Turn latency, whisper-base on FLEURS English",
        "hub_name": "Median turn latency",
        "file": "runs/en-base.json",
        "keys": ["runs.0.score.turn_ms"],
        "note": "what a person waits: median STT finalise plus median TTS synthesis to "
                "first audio, in milliseconds; not first text and not full decode",
    },
    {
        "name": "Turn latency in seconds, whisper-base on FLEURS English",
        "file": "runs/en-base.json",
        "keys": ["runs.0.score.turn_ms"],
        "scale": 0.001,
        "round": 2,
        "note": "the same measurement as the milliseconds figure, printed in the unit the README "
                "and the header draw: 2,161.4 ms rounds to 2.16 s",
    },
    {
        "name": "Latency budget in the VTS formula",
        "hub_name": "Latency budget",
        "file": "runs/en-base.json",
        "keys": ["runs.0.score.budget_ms"],
        "note": "the constant in VTS = 100 x quality x 800/(800 + turn_ms); a weight in a "
                "formula, not a measurement",
    },
    {
        "name": "VTS, whisper-base on FLEURS English",
        "file": "runs/en-base.json",
        "keys": ["runs.0.score.vts"],
        "note": "the composite; the page prints one decimal, 21.9",
    },
    {
        "name": "Published word error rate on the demo clip",
        "file": "runs/en-tiny.json",
        "keys": ["runs.0.clips.0.wer"],
        "note": "clip fleurs-en-0000, the row the landing page shows before its model loads; "
                "published as 0.0667, one word of fifteen wrong",
    },
    {
        "name": "Published decode time on the demo clip",
        "file": "runs/en-tiny.json",
        "keys": ["runs.0.clips.0.stt_ms"],
        "note": "faster-whisper int8 on one CPU core, milliseconds; the visitor's tab decodes "
                "the same clip in about 1.3 s through WebAssembly",
    },
    {
        "name": "Clip sha256 for the demo clip",
        "file": "docs/sample-clip.json",
        "keys": ["sha256"],
        "note": "the page hashes the audio against this before it runs anything",
    },
    {
        "name": "Demo clip length",
        "file": "docs/sample-clip.json",
        "keys": ["duration_s"],
        "note": "seconds of English speech",
    },
    {
        "name": "Word error rate, whisper-telugu-small on the Telugu clip, in the tab",
        "file": "docs/runs-browser/te-fleurs-0000-telugu-2026-12-28.json",
        "keys": ["wer"],
        "note": "measured in a browser with no GPU; 0 of 19 reference words wrong",
    },
    {
        "name": "Decode time, whisper-telugu-small on the Telugu clip, in the tab",
        "file": "docs/runs-browser/te-fleurs-0000-telugu-2026-12-28.json",
        "keys": ["stt.wall_ms"],
        "note": "milliseconds to transcribe 10.98 s of Telugu in the visitor's tab",
    },
    {
        "name": "Headline claim: language pairs usable",
        "file": "README.md",
        "keys": [],
        "value": "3 of 4",
        "derivable": False,
        "note": "a judgement over four corpora rather than a field in a run - three of the four "
                "language pairs usable; the README alt text and the header both state it as "
                "3 of 4, and the check requires that string to still be there",
    },
]


def resolve(doc, path: str):
    node = doc
    for part in path.split("."):
        node = node[int(part)] if isinstance(node, list) else node[part]
    return node


def fmt(value, scale=1.0, places=None) -> str:
    if scale != 1.0:
        value = float(value) * scale
    if places is not None:
        return ("%%.%df" % places) % float(value)
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, str):
        return value
    if isinstance(value, int):
        return "{:,}".format(value)
    rounded = round(float(value), 4)
    if rounded == int(rounded):
        return "{:,}".format(int(rounded))
    text = ("%.4f" % rounded).rstrip("0").rstrip(".")
    head, _, tail = text.partition(".")
    return "{:,}".format(int(head)) + ("." + tail if tail else "")


def _load(rel: str):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as fh:
        return json.load(fh)


def entry(src: dict) -> dict:
    derivable = src.get("derivable", True)
    out = {"name": src["name"], "file": src["file"], "keys": src["keys"], "note": src["note"]}
    if src.get("hub_name"):
        # The label a citing project uses for this figure, where it uses one. Kept
        # beside the name rather than instead of it: the reader joins on this, and a
        # wrong mapping is worse than a missing one.
        out["hub_name"] = src["hub_name"]
    if derivable:
        doc = _load(src["file"])
        resolved = [resolve(doc, key) for key in src["keys"]]
        out["value"] = "/".join(
            fmt(v, src.get("scale", 1.0), src.get("round")) for v in resolved)
        if src.get("scale", 1.0) != 1.0:
            # The file says how the published form was derived from the field, so a reader
            # can get back to the stored number and the check can re-derive the same text.
            out["scale"] = src["scale"]
        if src.get("round") is not None:
            out["round"] = src["round"]
        # what the source file holds, unformatted, for a reader that wants the number
        out["computed"] = resolved[0] if len(resolved) == 1 else out["value"]
    else:
        out["value"] = src["value"]
    out["derivable"] = derivable
    return out


def render() -> str:
    figures = [entry(src) for src in SOURCES]
    doc = {
        "_comment": "Every figure this tool publishes, with the file it lives in and the key "
                    "inside it. A citation reads this file at HEAD; a commit is provenance, not "
                    "the gate. Generated by scripts/render_figures.py - do not edit by hand.",
        "tool": "shruti",
        "version": VERSION,
        "figures": figures,
    }
    return json.dumps(doc, indent=1, ensure_ascii=False) + "\n"


def _number(text: str):
    try:
        return float(text.replace(",", ""))
    except ValueError:
        return None


def _decimals(text: str) -> int:
    return len(text.split(".")[1]) if "." in text else 0


def validate(committed: dict) -> list:
    """Resolve every committed entry against its own source file."""
    problems = []
    for fig in committed.get("figures", []):
        name = fig.get("name", "?")
        rel = fig.get("file", "")
        value = str(fig.get("value", ""))
        path = os.path.join(ROOT, rel)
        if not os.path.exists(path):
            problems.append("%r names %s, which is not in the repository" % (name, rel))
            continue
        if fig.get("derivable", True) is False:
            text = open(path, encoding="utf-8", errors="replace").read()
            if value not in text:
                problems.append("%r publishes %r, which does not appear in %s" % (name, value, rel))
            continue
        try:
            doc = _load(rel)
            computed = [fmt(resolve(doc, key), fig.get("scale", 1.0), fig.get("round"))
                        for key in fig.get("keys", [])]
        except Exception as exc:  # a key that no longer resolves is a broken citation
            problems.append("%r cannot read %s in %s (%s)" % (name, fig.get("keys"), rel, exc))
            continue
        want = value.split("/")
        if len(want) != len(computed):
            problems.append("%r publishes %r from %d field(s) in %s"
                            % (name, value, len(computed), rel))
            continue
        for got, have in zip(want, computed):
            g, h = _number(got), _number(have)
            if g is None or h is None:
                if got != have:
                    problems.append("%r publishes %r; %s says %r" % (name, value, rel, have))
                continue
            tolerance = 0.5 * 10 ** -_decimals(got)
            if abs(g - h) > tolerance:
                problems.append("%r publishes %s; %s says %s"
                                % (name, got, rel, have))
    return problems


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    if not (args.write or args.check):
        ap.error("give --write or --check")

    text = render()
    if args.write:
        os.makedirs(os.path.dirname(OUT), exist_ok=True)
        with open(OUT, "w", encoding="utf-8") as fh:
            fh.write(text)
        print("wrote results/figures.json: %d figures, each read from its own file" % len(SOURCES))
        return 0

    if not os.path.exists(OUT):
        print("FAIL results/figures.json does not exist")
        return 1
    try:
        committed = json.load(open(OUT, encoding="utf-8"))
    except ValueError as exc:      # a broken citation file must fail, not crash
        print("figures: results/figures.json is not valid JSON (%s)" % exc)
        return 1
    problems = validate(committed)
    if problems:
        for problem in problems:
            print("figures: %s" % problem)
        return 1
    if open(OUT, encoding="utf-8").read() != text:
        print("figures: results/figures.json is not what the sources produce; "
              "run --write (an entry was edited, added or lost its source)")
        return 1
    print("results/figures.json: %d figures, each resolving to its own file" % len(committed.get("figures", [])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
