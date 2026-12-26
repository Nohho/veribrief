#!/usr/bin/env bash
# VeriBrief publish: run all gates on the latest issue, then commit + push.
# GitHub Pages serves the repo root, so a push is a publish.
# Usage: ./publish.sh [--dry-run]
set -euo pipefail
cd "$(dirname "$0")"

echo "== gates =="
python3 scripts/check-sensitive.py
python3 scripts/check-fields.py
python3 scripts/check-source-domains.py
python3 scripts/check-quota.py

if [[ "${1:-}" == "--dry-run" ]]; then
  echo "dry run: gates passed, nothing committed"
  exit 0
fi

LATEST=$(python3 -c "import json;print(json.load(open('data/index.json'))['dates'][0])")
git add config.json index.html data scripts docs tests README.md README.zh-CN.md LICENSE publish.sh .gitignore sources.example.json notify.example.json
if git diff --cached --quiet; then
  echo "nothing to publish"
  exit 0
fi
git commit -m "briefing ${LATEST}"
git push
echo "published ${LATEST}"
