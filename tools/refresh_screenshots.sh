#!/usr/bin/env bash
# Retake all scripted README/website screenshots (EN + ES) from the current app. Usage: tools/refresh_screenshots.sh
set -euo pipefail
SRC=$(cd "$(dirname "$0")/.." && pwd); T=$(mktemp -d); mkdir "$T/ts"; tar -C "$SRC" --exclude=.git --exclude=.claude --exclude=__pycache__ --exclude=node_modules -cf - . | tar -C "$T/ts" -xf -; cd "$T/ts"  # no .git or .claude: copying them (2.4 GB per run) filled the cloud disk/time and aborted the run
mkdir -p data; echo '{"provider":"anthropic","anthropic":{"api_key":"sk-ant-demo"},"github":{"token":"demo","repo":"you/songs"}}' > data/config.json
TIDAL_GHCI=$PWD/docs/screenshot-tool/fake-ghci TIDAL_SCLANG=$PWD/docs/screenshot-tool/fake-sclang python3 server/app.py --port 8765 --no-browser >/dev/null 2>&1 & SP=$!
trap 'kill $SP' EXIT; for _ in $(seq 60); do curl -s -o /dev/null http://127.0.0.1:8765/ && break; sleep 1; done; curl -s -o /dev/null -X POST "http://127.0.0.1:8765/api/samples/upload?name=my_kick&filename=my_kick.wav&type=kick" --data-binary @docs/screenshot-tool/my_kick.wav; cd docs/screenshot-tool; mkdir -p "$T/en" "$T/es/es"
OUT="$T/en" node scenes.js; LANGS=es OUT="$T/es" node scenes.js
for s in v031-shots.js v031-more.js v031-loops.js v033.js v033b.js v034.js v0343.js locations.js v035.js v035lat.js themes.js; do OUT="$T/en" node $s; LANGS=es OUT="$T/es" node $s; done
for f in "$T"/en/*.png; do if [ -f "$SRC/docs/screenshots/$(basename "$f")" ]; then cp "$f" "$SRC/docs/screenshots/"; fi; done
for f in "$T"/es/es/*.png; do if [ -f "$SRC/docs/screenshots/es/$(basename "$f")" ]; then cp "$f" "$SRC/docs/screenshots/es/"; fi; done
# New scenes are not in docs/screenshots yet: copy them too (0.38)
for n in chat-mix-card chat-options-volume; do cp "$T/en/$n.png" "$SRC/docs/screenshots/"; done
for n in chat-tarjeta-mezcla chat-opciones-volumen; do cp "$T/es/es/$n.png" "$SRC/docs/screenshots/es/"; done
echo "Done. Review git status, then follow docs/RELEASE_CHECKLIST.md"
