#!/bin/bash
# Deploy changed files of the live site, then prove they are live.
#
#   scripts/ship.sh frontend/public/akara/lib.jsx frontend/public/darshan.html
#   scripts/ship.sh --dry-run <files...>     show the plan, upload nothing
#   scripts/ship.sh --verify  <files...>     only compare live bytes (and type) to local
#
# A .jsx in the list is compiled first and its public/akara/js/*.js is shipped with it
# (browsers load the .js; the .jsx stays live for old pages still on Babel).
#
# Each file path must sit under frontend/public/; its S3 key is the path below that.
# Steps: check.sh -> back up the live object -> upload with the live object's own
# Content-Type/Cache-Control -> one CloudFront invalidation -> wait -> curl each URL
# and compare its sha256 to the local file. Exit 1 if any byte differs.
# Last, each shipped page must be in the LIVE sitemap; exit 4 = files are live, sitemap is not.
set -euo pipefail
cd "$(dirname "$0")/.."

BUCKET=akara-frontend-738983679688-us-east-1
DIST=EBWBTLYBASPTD
SITE=https://www.akara.studio
MODE=ship
case "${1:-}" in --dry-run) MODE=dry; shift ;; --verify) MODE=verify; shift ;; esac
[ $# -gt 0 ] || { sed -n '2,12p' "$0"; exit 2; }

[ "$MODE" = verify ] || node scripts/build-jsx.mjs 2>/dev/null
files=()
for f in "$@"; do
  files+=("$f")
  case "$f" in frontend/public/akara/*.jsx) b=${f##*/}; files+=("frontend/public/akara/js/${b%.jsx}.js") ;; esac
done
IFS=$'\n' read -r -d '' -a files < <(printf '%s\n' "${files[@]}" | awk '!seen[$0]++' && printf '\0')
keys=()
for f in "${files[@]}"; do
  [ -f "$f" ] || { echo "no such file: $f"; exit 2; }
  case "$f" in frontend/public/*) ;; *) echo "refused: $f is not under frontend/public/"; exit 2 ;; esac
  key=${f#frontend/public/}
  # The prerendered root index.html is a Next build output; patching it blanks the site.
  [ "$key" = index.html ] && { echo "refused: root index.html is a build output (see memory: never patch prerendered index)"; exit 2; }
  keys+=("$key")
done

sha() { shasum -a 256 | cut -c1-64; }

# Content-Type and Cache-Control for a NEW object, by file kind. Every kind we ship needs a line:
# the fallback (octet-stream) breaks fonts and images in some browsers.
newtype() {
  case "$1" in
    *.html) echo "text/html; charset=utf-8|no-cache" ;;
    akara/vendor/*.js) echo "text/javascript; charset=utf-8|public, max-age=31536000, immutable" ;;
    *.js) echo "text/javascript; charset=utf-8|public, max-age=300" ;;
    *.json) echo "application/json|no-cache" ;;
    *.xml) echo "application/xml|no-cache" ;;
    *.css) echo "text/css; charset=utf-8|public, max-age=300" ;;
    # akara/assets files get a NEW name when they change (e.g. -v2), so browsers may keep them a year.
    akara/assets/*.webp) echo "image/webp|public, max-age=31536000, immutable" ;;
    akara/assets/*.png) echo "image/png|public, max-age=31536000, immutable" ;;
    akara/assets/*.jpg) echo "image/jpeg|public, max-age=31536000, immutable" ;;
    akara/assets/*.mp4) echo "video/mp4|public, max-age=31536000, immutable" ;;
    # versioned page videos (name ends -v2, -v3 ...): a change gets a new name, so a year is safe.
    akara/*/video/*-v[0-9]*.mp4) echo "video/mp4|public, max-age=31536000, immutable" ;;
    *.webp) echo "image/webp|public, max-age=300" ;;
    *.jpg|*.jpeg) echo "image/jpeg|public, max-age=300" ;;
    *.png) echo "image/png|public, max-age=300" ;;
    *.svg) echo "image/svg+xml|public, max-age=300" ;;
    *.woff2) echo "font/woff2|public, max-age=300" ;;
    *.mp3) echo "audio/mpeg|public, max-age=300" ;;
    *.mp4) echo "video/mp4|public, max-age=300" ;;
    *) echo "binary/octet-stream|public, max-age=300" ;;
  esac
}

verify() {
  local bad=0
  for i in "${!keys[@]}"; do
    local key=${keys[$i]}
    local want got body hdr live_type kind
    want=$(sha < "frontend/public/$key")
    body=$(mktemp); hdr=$(mktemp)
    curl -fsS -D "$hdr" -o "$body" "$SITE/$key?v=$(date +%s)" && got=$(sha < "$body") || got=fetch-failed
    # Same bytes is not enough: a wrong Content-Type (octet-stream) breaks fonts and images.
    live_type=$(tr -d '\r' < "$hdr" | awk -F': ' 'tolower($1)=="content-type"{t=$2} END{print t}')
    rm -f "$body" "$hdr"
    kind=$(newtype "$key"); kind=${kind%%|*}
    if [ "$want" != "$got" ]; then echo "STALE $SITE/$key"; bad=1
    elif [[ "$live_type" == *octet-stream* && "$kind" != *octet-stream* ]]; then
      echo "BAD-TYPE $SITE/$key is served as '$live_type', want '$kind'"; bad=1
    else echo "LIVE  $SITE/$key"; fi
  done
  return $bad
}

if [ "$MODE" = verify ]; then verify . && node scripts/live-sitemap.mjs "${keys[@]}"; exit $?; fi

./scripts/check.sh

# Fail before any work if the AWS keys in use cannot write the site bucket.
# A dry-run copy asks S3 nothing, so test with a real, tiny write and delete it.
if [ "$MODE" = ship ]; then
  who=$(aws sts get-caller-identity --query Arn --output text 2>/dev/null) || { echo "STOP: no working AWS keys in this shell."; exit 3; }
  probe=".ship-probe-$$"
  if printf ok | aws s3 cp - "s3://$BUCKET/$probe" --only-show-errors 2>/dev/null; then
    aws s3 rm "s3://$BUCKET/$probe" --only-show-errors
  else
    echo "STOP: $who cannot write to $BUCKET. Nothing was uploaded."
    echo "The keys exported in ~/.zshenv override ~/.aws/credentials. Ask the owner, then run:"
    echo "  env -u AWS_ACCESS_KEY_ID -u AWS_SECRET_ACCESS_KEY bash scripts/ship.sh $*"
    exit 3
  fi
fi

backup="../_backup_ship_$(date +%Y-%m-%d_%H%M%S)"
for key in "${keys[@]}"; do
  meta=$(aws s3api head-object --bucket "$BUCKET" --key "$key" \
           --query '[ContentType,CacheControl]' --output text 2>/dev/null || echo "NEW")
  if [ "$meta" = NEW ]; then
    IFS="|" read -r ctype cache <<<"$(newtype "$key")"
  else
    ctype=$(cut -f1 <<<"$meta"); cache=$(cut -f2 <<<"$meta")
    # No Cache-Control on the live object: pages must revalidate, everything else 5 min.
    if [ "$cache" = None ]; then case "$key" in *.html) cache="no-cache" ;; *) cache="public, max-age=300" ;; esac; fi
  fi
  echo "$MODE  s3://$BUCKET/$key  [$ctype | $cache]$([ "$meta" = NEW ] && echo '  (new object)')"
  [ "$MODE" = dry ] && continue
  if [ "$meta" != NEW ]; then
    mkdir -p "$backup/$(dirname "$key")"
    aws s3 cp "s3://$BUCKET/$key" "$backup/$key" --only-show-errors
  fi
  aws s3 cp "frontend/public/$key" "s3://$BUCKET/$key" \
    --content-type "$ctype" --cache-control "$cache" --only-show-errors
done
[ "$MODE" = dry ] && exit 0
[ -d "$backup" ] && echo "backup of old live files: $backup"

paths=(); for key in "${keys[@]}"; do paths+=("/$key"); done
inv=$(aws cloudfront create-invalidation --distribution-id "$DIST" --paths "${paths[@]}" \
        --query Invalidation.Id --output text)
echo "invalidation $inv, waiting..."
aws cloudfront wait invalidation-completed --distribution-id "$DIST" --id "$inv"
verify .
node scripts/live-sitemap.mjs "${keys[@]}"
