#!/usr/bin/env python3
"""Every section of the page carries something a reader can look at, not only words.

This exists because a commit message claimed a section had gained a paragraph that was never in
the file, and nothing caught it: the edit script exited 0, the commit landed, and only a grep of
the served page found the paragraph missing. A claim about a page is checkable against the page,
so this reads the built HTML and counts, per section, the things that are drawn rather than said.

A section with no visual is a failure. A section that genuinely has nothing to draw - a list of
what the tool does not claim is the one case here - is named in EXEMPT with the reason, so the
skip is visible rather than a pass that watched nothing.

    python3 scripts/check_section_visuals.py
"""
from __future__ import annotations

import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = os.path.join(ROOT, "docs", "index.html")

# section id -> why it has no drawing of its own
EXEMPT = {
    "limits": "a list of what the tool does not claim; there is no figure to draw for an absence",
}

# A <pre> counts: the run section carries the actual commands a reader types, which is a real
# object from the product rather than prose about it.
VISUAL = re.compile(
    r"<(svg|img|figure|table|picture|pre)\b"
    r"|class=\"(flow|stats|runbox|score|mech-hud)\"", re.I)


def sections(page: str) -> list[tuple[str, str]]:
    out = []
    for m in re.finditer(r'<section\b[^>]*id="([^"]+)"[^>]*>', page):
        start = m.end()
        end = page.find("</section>", start)
        if end == -1:
            end = len(page)
        out.append((m.group(1), page[start:end]))
    return out


def main() -> int:
    page = open(PAGE, encoding="utf-8").read()
    found = sections(page)
    if not found:
        print("no <section id=...> found: nothing was examined, so this is not a pass",
              file=sys.stderr)
        return 1
    problems, bare = [], []
    for name, body in found:
        count = len(VISUAL.findall(body))
        if count:
            continue
        if name in EXEMPT:
            bare.append("%s (%s)" % (name, EXEMPT[name]))
            continue
        problems.append(name)
    for name in problems:
        print("SECTION WITHOUT A VISUAL: %s carries text only" % name, file=sys.stderr)
    print("%d section(s) examined, %d with a visual, %d exempt by name"
          % (len(found), len(found) - len(problems) - len(bare), len(bare)))
    for line in bare:
        print("  exempt: " + line)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
