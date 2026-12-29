#!/usr/bin/env python3
"""The figures drawn into the README header must be the figures the runs measured.

docs/img/shruti-header.svg is the first thing anyone sees on the repository page and
on every page that embeds the README. Its numbers are drawn as text, so no page
guard reads them and no token sweep sees them: the header carried "95% CI
0.019-0.243" while nothing in the repository owned those bounds, and it could have
carried any other pair just as easily. A drawn number no file owns cannot be checked
by anything.

This reads the figures out of the SVG's own text nodes and compares each with the
entry in results/figures.json that owns it, applying the scale the header draws in
(milliseconds as seconds, for instance). Any number drawn into the header that this
table does not name is a failure: an unchecked figure is the thing this exists to
prevent. The README alt text carries the same figures for a reader who cannot see
the image, so each drawn figure has to appear there too.

    python3 scripts/check_header_svg.py

Adapted from chainfish 8e18946, which wrote this shape after its own header shipped
"210 of 29" against an eval that said 29 of 29.
"""
from __future__ import annotations

import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SVG = os.path.join(ROOT, "docs", "img", "shruti-header.svg")
README = os.path.join(ROOT, "README.md")
FIGURES = os.path.join(ROOT, "results", "figures.json")

# What the header draws: the text node, the numbers inside it that are figures (in
# order), the figures.json entry that owns each, and the scale that turns the entry's
# value into the unit the header prints. Turn latency is stored in milliseconds and
# drawn in seconds, which is the one place the two disagree on purpose.
#
# A row whose drawn text is not a number - the language-pairs claim - names a
# `derivable: false` entry and is compared as text.
DRAWN = (
    ("0.104", ["0.104"],
     ("Mean word error rate, whisper-base on FLEURS English",), 1.0),
    ("95% CI 0.019-0.243", ["0.019", "0.243"],
     ("Lower bound of the 95% CI on mean word error rate",
      "Upper bound of the 95% CI on mean word error rate"), 1.0),
    ("21.93", ["21.93"],
     ("VTS, whisper-base on FLEURS English",), 1.0),
    ("TURN LATENCY 2.16 s", ["2.16"],
     ("Turn latency, whisper-base on FLEURS English",), 0.001),
    ("3 of 4", ["3 of 4"],
     ("Headline claim: language pairs usable",), 1.0),
)

DECIMAL = re.compile(r"\d+\.\d+")
OF = re.compile(r"\d+\s+of\s+\d+")


def figures() -> dict:
    with open(FIGURES, encoding="utf-8") as fh:
        doc = json.load(fh)
    return {entry["name"]: entry for entry in doc.get("figures", [])}


def main() -> int:
    known_entries = figures()
    with open(SVG, encoding="utf-8") as fh:
        svg = fh.read()
    with open(README, encoding="utf-8") as fh:
        readme = fh.read()

    texts = [text.strip() for text in re.findall(r">([^<>]{1,120})<", svg) if text.strip()]
    problems = []
    named = set()

    for drawn, numbers, names, scale in DRAWN:
        named.add(drawn)
        if drawn not in texts:
            problems.append("the header no longer draws %r, so the figure it carried is gone "
                            "without anyone deciding that" % drawn)
            continue
        if len(numbers) != len(names):
            problems.append("%r carries %d figure(s) here and %d entry in results/figures.json"
                            % (drawn, len(numbers), len(names)))
            continue
        for shown, name in zip(numbers, names):
            entry = known_entries.get(name)
            if entry is None:
                problems.append("%r is drawn from %r, which results/figures.json does not hold"
                                % (shown, name))
                continue
            if entry.get("derivable", True) is False:
                if shown != str(entry["value"]):
                    problems.append("the header draws %r for %r, results/figures.json says %r"
                                    % (shown, name, entry["value"]))
            else:
                want = float(str(entry["value"]).replace(",", "")) * scale
                decimals = len(shown.split(".")[1]) if "." in shown else 0
                tolerance = 0.5 * 10 ** -decimals
                if abs(float(shown.replace(",", "")) - want) > tolerance:
                    problems.append("the header draws %r for %r; results/figures.json holds %s, "
                                    "which is %s at this scale"
                                    % (shown, name, entry["value"],
                                       ("%.6f" % want).rstrip("0").rstrip(".")))
            if shown not in readme:
                problems.append("the README alt text does not state %r, the figure the header "
                                "draws for %r" % (shown, name))

    # Any other figure-shaped text drawn into the header is one nothing here knows about.
    for text in texts:
        if text in named or "github" in text.lower():
            continue
        if DECIMAL.search(text) or OF.search(text):
            problems.append("the header draws %r, which this check does not know about; add it to "
                            "DRAWN and to results/figures.json, or take it out of the header" % text)

    if problems:
        for problem in problems:
            print("header: " + problem, file=sys.stderr)
        return 1
    print("header: %d drawn figures match results/figures.json, and the README alt text states "
          "each one" % len(DRAWN))
    return 0


if __name__ == "__main__":
    sys.exit(main())
