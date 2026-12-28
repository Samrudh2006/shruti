#!/usr/bin/env python3
"""One page, one claim per model.

The console states the same measurement in three places: the hint under the model
select, the language panel's tables, and docs/CONSOLE.md. Twice tonight a figure was
fixed in the hint while the panel's own table went on saying the opposite - the page
told a reader that indicwav2vec-hindi was "not measured here" while the hint above it
published a browser decode time for that model.

This checks the contradiction that class produces: a model whose hint carries a
browser measurement must not be described anywhere on the page as unmeasured.

It also holds the page's per-model tables to the browser exports committed under
docs/runs-browser/, and the one figure in docs/CONSOLE.md that can be checked exactly: the
document's uncompressed size. That number moved every time the page gained a section,
and nothing read it back, so the table said 14,755 bytes while the file was 71,381.

    python3 scripts/check_console_claims.py
"""

from __future__ import annotations

import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = os.path.join(ROOT, "docs", "console.html")
DOC = os.path.join(ROOT, "docs", "CONSOLE.md")
BROWSER_RUNS = os.path.join(ROOT, "docs", "runs-browser")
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


def table_rows(html: str) -> dict:
    """model name as the page writes it -> the cells of its row, from every table."""
    found = {}
    for body in re.findall(r"<tbody[^>]*>(.*?)</tbody>", html, re.S):
        for row in re.findall(r"<tr>(.*?)</tr>", body, re.S):
            cells = [re.sub(r"<[^>]+>", "", c).strip()
                     for c in re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)]
            if not cells:
                continue
            name = re.split(r"[\s(]", cells[0])[0]
            if name:
                found.setdefault(name, cells)
    return found


def browser_exports() -> list:
    exports = []
    for path in sorted(glob.glob(os.path.join(BROWSER_RUNS, "*.json"))):
        try:
            exports.append((os.path.basename(path), json.load(open(path, encoding="utf-8"))))
        except (OSError, ValueError):
            continue
    return exports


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

    # The page's tables, held to the browser exports that measured them.
    rows = table_rows(html)
    backed = set()
    for name, data in browser_exports():
        ref_words = len((data.get("reference") or "").split())
        # An export is either a comparison (a models array) or a single run (an engine and
        # one set of figures); both name a model and a word error rate.
        rows_in_export = data.get("models")
        if rows_in_export is None and data.get("engine") and "wer" in data:
            rows_in_export = [{
                "model": data["engine"].get("model", ""),
                "wer": data.get("wer"),
                "script_purity": data.get("script_purity"),
            }]
        for row in rows_in_export or []:
            model = row.get("model", "").split("/")[-1].replace("-onnx", "")
            model = re.sub(r"-ONNX$", "", model, flags=re.I)
            cells = rows.get(model)
            checked += 1
            if not cells:
                failures.append(f"{name}: exports {model}, and the page has no row for it")
                continue
            backed.add(model)
            # Two tables, two layouts. The whisper table reads model, transcript, WER,
            # wrong/words, purity, decode. The language table reads model, what it wrote,
            # wrong/words, first load, decode, size - no WER column and no purity column,
            # so the rate is checked through the word counts it implies.
            expected = []
            rate_column = bool(re.match(r"^\d+\.\d{4}$", cells[2]))
            words_at = 3 if rate_column else 2
            if row.get("wer") is not None:
                if rate_column:
                    expected.append(("WER", cells[2], "%.4f" % row["wer"]))
                if ref_words:
                    expected.append(("wrong / words", cells[words_at],
                                     "%d / %d" % (round(row["wer"] * ref_words), ref_words)))
                if rate_column and row.get("script_purity") is not None:
                    expected.append(("script purity", cells[4], "%.3f" % row["script_purity"]))
            for what, got, want in expected:
                checked += 1
                if got != want:
                    failures.append(f"{name}: page row {model} says {what} {got!r}, the "
                                    f"export says {want!r}")
    unbacked = sorted(set(rows) - backed)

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
          "row that mentions it, every row backed by a browser export matches it, and the "
          "document's stated size is the file's (%d checks; %d row(s) with no export yet: %s)"
          % (checked, len(unbacked), ", ".join(unbacked) if unbacked else "none"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
