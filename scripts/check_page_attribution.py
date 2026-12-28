#!/usr/bin/env python3
"""No page or document may tell a reader that an agent produced it.

The project carries his name. A commit authored by an agent breaks that publicly, and so
does a sentence on the page saying an agent is holding the key, signing the seal or
generating the output - which is what happened in another of his projects, where a public
page rendered "verified (agent-held second key (dastavej task agent))".

This is the narrow, checkable part of that rule:

  * a "<verb> by <agent word>" sentence in user-facing text, and
  * a literal assistant or vendor name in user-facing text.

Domain uses are left alone on purpose: "voice agent" is what the page is about, "LiveKit
Agents" is a cited project, and openai/whisper is an upstream repository path.

    python3 scripts/check_page_attribution.py
    python3 scripts/check_page_attribution.py --page /tmp/copy.html
"""

from __future__ import annotations

import argparse
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

AGENT_WORDS = r"(agent|assistant|bot|llm|ai|claude|copilot|gpt|instinct)"
AUTHORED = re.compile(
    r"\b(generated|written|built|made|produced|created|authored|drafted|prepared|signed|"
    r"verified|held)\s+(?:by|with)\s+(?:an?\s+|the\s+)?[\w-]*\s*" + AGENT_WORDS + r"\b",
    re.I)
LITERAL = re.compile(r"\b(Instinct Agent|Claude|ChatGPT|Copilot|Anthropic)\b")
ALLOWED = ("openai/whisper", "LiveKit Agents")


def rendered(path: str) -> str:
    text = open(path, encoding="utf-8", errors="ignore").read()
    if path.endswith(".html"):
        text = re.sub(r"<script\b.*?</script>", " ", text, flags=re.S | re.I)
        text = re.sub(r"<style\b.*?</style>", " ", text, flags=re.S | re.I)
        text = re.sub(r"<[^>]+>", " ", text)
    return text


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--page", action="append", default=None,
                        help="check only these files (default: the user-facing ones)")
    args = parser.parse_args()
    if args.page:
        files = args.page
    else:
        files = (["README.md"] + sorted(glob.glob(os.path.join(ROOT, "docs", "*.md")))
                 + sorted(glob.glob(os.path.join(ROOT, "docs", "*.html"))))
    failures = []
    checked = 0
    for path in files:
        text = rendered(path)
        rel = os.path.relpath(path, ROOT) if os.path.isabs(path) else path
        for pattern, what in ((AUTHORED, "a sentence saying an agent produced something"),
                              (LITERAL, "an assistant or vendor name")):
            for match in pattern.finditer(text):
                checked += 1
                context = text[max(0, match.start() - 50):match.end() + 50].replace("\n", " ")
                if any(allowed in context for allowed in ALLOWED):
                    continue
                failures.append(f"{rel}: {what}: ...{context.strip()}...")
    for line in failures:
        print(f"FAIL {line}")
    if failures:
        print(f"{len(failures)} attribution problem(s) in user-facing text")
        return 1
    print(f"no page or document attributes its content to an agent ({len(files)} files read, "
          f"{checked} candidate phrases judged)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
