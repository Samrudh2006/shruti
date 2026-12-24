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
# Pages is enabled once, through the browser: the token carries Pages write for
# publishing, not repository administration, so it cannot create the Pages site.
echo "pages: $(curl -sS -o /dev/null -w '%{http_code}' https://samrudh2006.github.io/shruti/)"
