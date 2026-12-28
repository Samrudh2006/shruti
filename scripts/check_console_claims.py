#!/usr/bin/env python3
"""One page, one claim per model.

The console states the same measurement in three places: the hint under the model
select, the language panel's tables, and docs/CONSOLE.md. Twice tonight a figure was
fixed in the hint while the panel's own table went on saying the opposite - the page
told a reader that indicwav2vec-hindi was "not measured here" while the hint above it
published a browser decode time for that model.

This checks the contradiction that class produces: a model whose hint carries a
browser measurement must not be described anywhere on the page as unmeasured.

It also holds the one figure in docs/CONSOLE.md that can be checked exactly: the
document's uncompressed size. That number moved every time the page gained a section,
and nothing read it back, so the table said 14,755 bytes while the file was 71,381.

    python3 scripts/check_console_claims.py
"""

from __future__ import annotations

import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = os.path.join(ROOT, "docs", "console.html")
DOC = os.path.join(ROOT, "docs", "CONSOLE.md")
UNCOMPRESSED = re.compile(r"the same document, uncompressed \| ([\d,]+) \|")

UNMEASURED = ("not measured here", "not yet measured in a browser",
              "not measured in a browser")


def hints(html: str) -> dict:
    """model id -> hint text, read from the HINTS object the page ships."""
    block = re.search(r"const HINTS = \{(.*?)\n\};", html, re.S)
    if not block:
        return {}
    found = {}
    for key, value in re.findall(r'"(.*?)":\s*"((?:[^"\\]|\\.)*)"', block.group(1)):
        found[key] = value.encode().decode("unicode_escape")
    return found


def main() -> int:
    html = open(PAGE, encoding="utf-8").read()
    table = hints(html)
    if not table:
        print("FAIL no HINTS object found in %s" % PAGE)
        return 1

    failures = []
    checked = 0
    for model, text in table.items():
        last = model.split("/")[-1]
        # "onnx-community/indicwav2vec-hindi-ONNX" is written in the table as
        # "indicwav2vec-hindi", so both spellings count as naming the same model.
        names = {last, re.sub(r"-ONNX$", "", last)}
        # Only a hint that carries a browser measurement is a claim the tables must agree with.
        if "measured here" not in text:
            continue
        checked += 1
        for phrase in UNMEASURED:
            for match in re.finditer(re.escape(phrase), html):
                line_start = html.rfind("<tr", 0, match.start())
                line_end = html.find("</tr>", match.start())
                if line_start < 0 or line_end < 0:
                    continue
                row = html[line_start:line_end]
                if any(n and n in row for n in names):
                    failures.append(
                        "%s: the hint publishes a browser measurement, and the row at "
                        "line %d still says %r" % (last, html.count("\n", 0, line_start) + 1, phrase))

    # The document's own size, held to the committed file.
    doc = open(DOC, encoding="utf-8").read()
    match = UNCOMPRESSED.search(doc)
    checked += 1
    if not match:
        failures.append("CONSOLE.md no longer carries the uncompressed document size row")
    else:
        want = os.path.getsize(PAGE)
        got = int(match.group(1).replace(",", ""))
        if got != want:
            failures.append("CONSOLE.md says the document is %s bytes uncompressed, "
                            "the file is %d" % (match.group(1), want))

    for f in failures:
        print("FAIL " + f)
    if failures:
        print("%d contradiction(s) between a hint and a table" % len(failures))
        return 1
    print("every model with a browser measurement in its hint agrees with every table "
          "row that mentions it, and the document's stated size is the file's "
          "(%d checks)" % checked)
    return 0


if __name__ == "__main__":
    sys.exit(main())
