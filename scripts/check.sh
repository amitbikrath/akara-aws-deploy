#!/bin/sh
# Static checks for akara.studio. Runs in the pre-commit hook; run it by hand before any deploy.
set -e
cd "$(dirname "$0")/.."
node scripts/check-site.mjs
node scripts/build-jsx.mjs --check
node docs/tests/shop-logic.test.mjs > /dev/null
echo "shop logic ok"
for f in lambdas/*/index.js; do node --check "$f"; done
echo "lambdas ok: $(ls lambdas/*/index.js | wc -l | tr -d ' ') index.js files parse"
python3 -I scripts/check_sanskrit.py $(grep -v '^#' content/sanskrit/pages.txt)
python3 -I scripts/lessons_check.py
# Stotra carousels and pages are built from posts/<work>/work.json: hand edits to the output fail here.
for w in ../posts/*/work.json; do [ -f "$w" ] && python3 -I scripts/stotra_build.py "$w" --check; done
