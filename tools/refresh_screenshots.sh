#!/usr/bin/env bash
# Retake all scripted README/website screenshots (EN + ES) from the current app. Usage: tools/refresh_screenshots.sh
set -euo pipefail
SRC=$(cd "$(dirname "$0")/.." && pwd); T=$(mktemp -d); cp -r "$SRC" "$T/ts"; cd "$T/ts"
mkdir -p data; echo '{"provider":"anthropic","anthropic":{"api_key":"sk-ant-demo"},"github":{"token":"demo","repo":"you/songs"}}' > data/config.json
TIDAL_GHCI=$PWD/docs/screenshot-tool/fake-ghci TIDAL_SCLANG=$PWD/docs/screenshot-tool/fake-sclang python3 server/app.py --port 8765 --no-browser >/dev/null 2>&1 & SP=$!
trap 'kill $SP' EXIT; for _ in $(seq 60); do curl -s -o /dev/null http://127.0.0.1:8765/ && break; sleep 1; done; curl -s -o /dev/null -X POST "http://127.0.0.1:8765/api/samples/upload?name=my_kick&filename=my_kick.wav&type=kick" --data-binary @docs/screenshot-tool/my_kick.wav; cd docs/screenshot-tool; mkdir -p "$T/en" "$T/es/es"
OUT="$T/en" node scenes.js; LANGS=es OUT="$T/es" node scenes.js
for s in v031-shots.js v031-more.js v031-loops.js v033.js v033b.js v034.js v0343.js locations.js v035.js v035lat.js themes.js; do OUT="$T/en" node $s; LANGS=es OUT="$T/es" node $s; done
for f in "$T"/en/*.png; do if [ -f "$SRC/docs/screenshots/$(basename "$f")" ]; then cp "$f" "$SRC/docs/screenshots/"; fi; done
for f in "$T"/es/es/*.png; do if [ -f "$SRC/docs/screenshots/es/$(basename "$f")" ]; then cp "$f" "$SRC/docs/screenshots/es/"; fi; done
echo "Done. Review git status, then follow docs/RELEASE_CHECKLIST.md"
