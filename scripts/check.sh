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
# Only works already published on the site (frontend/public/<slug>.html) gate a ship.
# A work still being drafted in another session (no page yet) must not block unrelated uploads.
for w in ../posts/*/work.json; do
  [ -f "$w" ] || continue
  slug=$(basename "$(dirname "$w")")
  [ -f "frontend/public/$slug.html" ] || { echo "stotra_build: $slug skipped (no page on the site yet)"; continue; }
  # "page_public": false: work.json is a draft and does not build the site page (that page has its own builder).
  grep -q '"page_public": *false' "$w" && { echo "stotra_build: $slug skipped (work.json is a draft, page_public false)"; continue; }
  python3 -I scripts/stotra_build.py "$w" --check
done
