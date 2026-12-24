#!/usr/bin/env bash
# Regenerate every surface from the result files, push, and enable Pages.
# Run after the measurement matrix finishes.
set -euo pipefail
cd "$(dirname "$0")/.."
TOK=$(cat /tmp/shruti_pat)
python3 -m shruti report --results 'runs/*.json' \
  --md docs/MEASUREMENTS.md \
  --html docs/index.html \
  --csv docs/results.csv \
  --title "Measured: voice pipelines on real speech" \
  --html-title "shruti - voice pipeline benchmark" \
  --repo-url "https://github.com/Samrudh2006/shruti"
git add -A
git commit -q -m "Publish the measured table, the facts page and the CSV" || echo "nothing to commit"
git pull -q --rebase "https://x-access-token:$TOK@github.com/Samrudh2006/shruti.git" main || true
git push -q "https://x-access-token:$TOK@github.com/Samrudh2006/shruti.git" HEAD:main
echo "pushed"
curl -sS -X POST -H "Authorization: Bearer $TOK" -H "Accept: application/vnd.github+json" \
  https://api.github.com/repos/Samrudh2006/shruti/pages \
  -d '{"source":{"branch":"main","path":"/docs"}}' | head -c 400
echo
