#!/bin/zsh
# Render a stotra carousel (posts/<work>/deck.html, built by stotra_build.py) to 1080x1350 PNGs.
# Usage: stotra_render.sh posts/<work> [frame numbers]     e.g. stotra_render.sh posts/kalabhairava 3 7
# Writes posts/<work>/frames/<slug>-NN.png. Local Chrome, local fonts, no network, ~34 s a frame.
# Frames render one at a time in the foreground: backgrounding headless Chrome here hangs.
set -e
W="${1:A}"; shift
S="${0:A:h}"
slug=$(python3 -I -c "import json,sys;print(json.load(open(sys.argv[1]))['slug'])" "$W/work.json")
n=$(python3 -I -c "import json,sys;print(len(json.load(open(sys.argv[1]))['frames']))" "$W/work.json")
python3 -I "$S/stotra_build.py" "$W/work.json" --check
CH="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
P="${TMPDIR:-/tmp}/akara-deck-chrome"
mkdir -p "$W/frames"
for i in ${@:-$(seq 1 $n)}; do
  out=$(printf "%s/frames/%s-%02d.png" "$W" "$slug" $i)
  "$CH" --headless=new --user-data-dir="$P" --no-first-run --disable-gpu --hide-scrollbars \
    --force-device-scale-factor=1 --window-size=1080,1350 --virtual-time-budget=3000 \
    --screenshot="$out" "file://${W// /%20}/deck.html?f=$i" 2>&1 | grep -E 'written' || true
done
# The web page shows the same art: a fix made to the deck art must reach the page too.
A="$S/../frontend/public/akara/$slug/art"
[ -d "$A" ] && python3 -I "$S/check_art_sync.py" "$W/art" "$A"
echo "next: python3 -I $S/stotra_closeups.py $W/work.json"
