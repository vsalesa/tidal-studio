#!/usr/bin/env bash
# Retake EVERY README/website screenshot (EN + ES) from the current app, with the fakes of docs/screenshot-tool.
# Usage: tools/refresh_screenshots.sh [stage ...]     stages: main update github tabs llm memory sync autotune (default: all)
# It works on a copy of the repo (without .git/.claude), starts the studios it needs on ports 8765+ (set PORT0) and
# copies the new images into docs/screenshots (and docs/screenshots/es). See docs/screenshot-tool/README.md.
set -euo pipefail
# Work dir is STABLE (W, default /tmp/tidal-shots) so a killed run resumes: finished stages are skipped (FRESH=1 starts over)
# and the images are copied into docs/screenshots after EVERY stage, so a crash never loses everything.
SRC=$(cd "$(dirname "$0")/.." && pwd); T=${W:-/tmp/tidal-shots}; [ "${FRESH:-0}" = 1 ] && rm -rf "$T"; mkdir -p "$T"; rm -rf "$T/ts"; mkdir "$T/ts"
tar -C "$SRC" --exclude=.git --exclude=.claude --exclude=__pycache__ --exclude=node_modules -cf - . | tar -C "$T/ts" -xf -   # no .git/.claude: copying them (2.4 GB per run) filled the cloud disk and aborted the run
cd "$T/ts"; TS=$PWD; TOOL=$TS/docs/screenshot-tool
PORT0=${PORT0:-8765}; STAGES=${*:-main update github tabs llm memory sync autotune}
mkdir -p "$T/en" "$T/es/es" "$T/Music" "$T/done"
PIDS=(); trap 'kill ${PIDS[@]} 2>/dev/null || true' EXIT
CFG='{"provider":"anthropic","anthropic":{"api_key":"sk-ant-demo"},"github":{"token":"demo","repo":"you/songs"}}'

# start_studio PORT USERDATA [ENV=VAL ...]: a studio with the fake sound engine (data in its own folder)
start_studio() {
  local port=$1 ud=$2; shift 2; mkdir -p "$ud"
  [ -f "$ud/config.json" ] || echo "$CFG" > "$ud/config.json"
  env TIDAL_STUDIO_USERDATA="$ud" TIDAL_STUDIO_DATA="$ud" TIDAL_GHCI=$TOOL/fake-ghci TIDAL_SCLANG=$TOOL/fake-sclang "$@" \
    python3 "$TS/server/app.py" --port "$port" --no-browser >"$T/studio-$port.log" 2>&1 & PIDS+=($!)
  for _ in $(seq 60); do curl -s -o /dev/null "http://127.0.0.1:$port/" && return 0; sleep 1; done
  echo "studio on $port did not start"; tail -5 "$T/studio-$port.log"; return 1
}
stop_last() { local p=${PIDS[-1]}; kill "$p" 2>/dev/null || true; wait "$p" 2>/dev/null || true; unset 'PIDS[-1]'; sleep 2; }
# shots PORT script...: run per-feature scripts in English and Spanish against the studio on PORT (a failing scene is reported, not fatal)
mksongs() {   # songs on disk for the tabs and the GitHub importer (the importer trashes them, so recreate before every run)
  for n in night-drive rain-loops; do
    printf -- '-- tidal-studio: {"name": "%s", "bpm": 100}\nsetcps (100/60/4)\nd1 $ s "bd*4"\nd2 $ s "~ cp ~ cp" # room 0.2\nd3 $ n "c2 ~ g2 ~" # s "superpiano"\n' "$n" > "$T/Music/$n.tidal"
  done
}
shots() {
  local port=$1; shift; cd "$TOOL"
  for s in "$@"; do
    # every scene+language is a checkpoint: a killed run resumes from the next one and its images are already copied
    if [ ! -f "$T/done/shot-$s-en" ]; then mksongs
      if BASE=http://127.0.0.1:$port SONGS=$T/Music L=en OUT="$T/en" node "$s.js"; then touch "$T/done/shot-$s-en"; else echo "FAIL $s en"; fi; copy_out; fi
    if [ ! -f "$T/done/shot-$s-es" ]; then mksongs
      if BASE=http://127.0.0.1:$port SONGS=$T/Music L=es LANGS=es OUT="$T/es" node "$s.js"; then touch "$T/done/shot-$s-es"; else echo "FAIL $s es"; fi; copy_out; fi
  done
}
want() { [[ " $STAGES " == *" $1 "* ]] && [ ! -f "$T/done/$1" ]; }
# copy every image that already exists in docs/screenshots, plus the new ones, then mark the stage done
NEW_EN="chat-mix-card chat-options-volume models-per-role components-status ai-usage-export autotune-settings autotune-inbox autotune-parameters autotune-chat autotune-health autotune-versions autotune-timeline autotune-tokens"
NEW_ES="chat-tarjeta-mezcla chat-opciones-volumen modelos-por-rol estado-componentes uso-ia-maestro autotune-ajustes autotune-bandeja autotune-parametros autotune-chat autotune-salud autotune-versiones autotune-cronologia autotune-tokens"
copy_out() {
  for f in "$T"/en/*.png; do [ -f "$f" ] && [ -f "$SRC/docs/screenshots/$(basename "$f")" ] && cp "$f" "$SRC/docs/screenshots/"; done
  for f in "$T"/es/es/*.png; do [ -f "$f" ] && [ -f "$SRC/docs/screenshots/es/$(basename "$f")" ] && cp "$f" "$SRC/docs/screenshots/es/"; done
  for n in $NEW_EN; do [ -f "$T/en/$n.png" ] && cp "$T/en/$n.png" "$SRC/docs/screenshots/" || true; done
  for n in $NEW_ES; do [ -f "$T/es/es/$n.png" ] && cp "$T/es/es/$n.png" "$SRC/docs/screenshots/es/" || true; done
}
finish_stage() { copy_out; touch "$T/done/$1"; echo "stage $1 done, images copied"; }
UD() { echo "$T/user-$1"; }

if want main; then
  mkdir -p data; echo "$CFG" > data/config.json
  start_studio "$PORT0" "$TS/data"
  curl -s -o /dev/null -X POST "http://127.0.0.1:$PORT0/api/samples/upload?name=my_kick&filename=my_kick.wav&type=kick" --data-binary @"$TOOL/my_kick.wav"
  cd "$TOOL"
  [ -f "$T/done/scenes-en" ] || { BASE=http://127.0.0.1:$PORT0 OUT="$T/en" node scenes.js && touch "$T/done/scenes-en"; copy_out; }
  [ -f "$T/done/scenes-es" ] || { BASE=http://127.0.0.1:$PORT0 LANGS=es OUT="$T/es" node scenes.js && touch "$T/done/scenes-es"; copy_out; }
  shots "$PORT0" v031-shots v031-more v031-loops v033 v033b v034 v0343 locations v035 v035lat themes \
    v013 v016 v017 v022 v024 v0251 v0261 v027 v0272 v028 v029 v030 v031 v0381 v038docs
  stop_last
  finish_stage main
fi

if want update; then   # a studio that believes it runs 0.37.0 and a local Release feed (0.38.0) with a slow installer
  mkdir -p "$T/rt"; echo 0.37.0 > "$T/rt/VERSION"
  python3 "$TOOL/fake-release.py" $((PORT0+1)) "$T/rel" >/dev/null 2>&1 & PIDS+=($!); sleep 2
  export HOME_BAK=$HOME; export HOME=$T/home-update; mkdir -p "$HOME"
  start_studio $((PORT0+2)) "$(UD update)" TIDAL_STUDIO_RUNTIME="$T/rt" TIDAL_STUDIO_UPDATE_FEED="$T/rel/release.json"
  shots $((PORT0+2)) app-update
  stop_last; kill "${PIDS[-1]}" 2>/dev/null || true; unset 'PIDS[-1]'; export HOME=$HOME_BAK
  finish_stage update
fi


if want github; then
  python3 "$TOOL/fake-github.py" $((PORT0+3)) >/dev/null 2>&1 & PIDS+=($!); sleep 2
  UDG=$(UD github); mkdir -p "$UDG"
  echo '{"provider":"anthropic","anthropic":{"api_key":"sk-ant-demo"},"github":{"token":"demo","repo":"victor/canciones","folder":"songs","api_url":"http://127.0.0.1:'$((PORT0+3))'"}}' > "$UDG/config.json"
  start_studio $((PORT0+4)) "$UDG"
  curl -s -o /dev/null -X POST "http://127.0.0.1:$((PORT0+4))/api/github/save" -H 'Content-Type: application/json' \
    -d '{"project":{"name":"Night drive","bpm":100,"tracks":[{"id":"d1","name":"Kick","kind":"percusion","code":"s \"bd*4\""}]}}'
  shots $((PORT0+4)) ghimport
  stop_last; kill "${PIDS[-1]}" 2>/dev/null || true; unset 'PIDS[-1]'
  finish_stage github
fi

if want tabs; then
  start_studio $((PORT0+5)) "$(UD tabs)"
  shots $((PORT0+5)) tabs
  stop_last
  finish_stage tabs
fi

if want llm; then   # a fake OpenAI-compatible LLM with fixed replies
  python3 "$TOOL/fake-llm.py" $((PORT0+6)) & PIDS+=($!); sleep 1
  LLMCFG='{"provider":"openai","openai":{"base_url":"http://127.0.0.1:'$((PORT0+6))'/v1","api_key":"x","model":"fake","stream":false},"github":{"token":"demo","repo":"you/songs"}}'
  mkdir -p "$(UD llm)"; echo "$LLMCFG" > "$(UD llm)/config.json"
  start_studio $((PORT0+7)) "$(UD llm)"
  shots $((PORT0+7)) v014 v015 v020 v021
  stop_last; kill "${PIDS[-1]}" 2>/dev/null || true; unset 'PIDS[-1]'
  finish_stage llm
fi

if want memory; then   # v018/v0201/v025: empty data folders
  start_studio $((PORT0+8)) "$(UD memory)"
  shots $((PORT0+8)) v018 v0201
  stop_last
  mkdir -p "$T/userdata-v025/songs"
  start_studio $((PORT0+9)) "$T/userdata-v025"
  shots $((PORT0+9)) v025
  stop_last
  finish_stage memory
fi

if want sync; then   # v019: a second computer that gets its memory back from (fake) GitHub, plus another person's shared memory
  python3 "$TOOL/fake-github-sync.py" $((PORT0+10)) >/dev/null 2>&1 & PIDS+=($!); sleep 2
  SCFG='{"provider":"anthropic","anthropic":{"api_key":"sk-ant-demo"},"github":{"token":"demo","repo":"victor/canciones","api_url":"http://127.0.0.1:'$((PORT0+10))'"}}'
  for w in syncA syncB; do mkdir -p "$(UD $w)"; echo "$SCFG" > "$(UD $w)/config.json"; done
  start_studio $((PORT0+11)) "$(UD syncA)"
  ( cd "$TOOL"; BASE=http://127.0.0.1:$((PORT0+11)) L=en OUT="$T/en" node v018.js none || true ); sleep 40
  stop_last
  start_studio $((PORT0+12)) "$(UD syncB)"
  curl -s -o /dev/null "http://127.0.0.1:$((PORT0+12))/api/memory" || true; sleep 15   # let the second computer pull its memory first
  shots $((PORT0+12)) v019
  stop_last; kill "${PIDS[-1]}" 2>/dev/null || true; unset 'PIDS[-1]'
  finish_stage sync
fi

if want autotune; then   # 0.38.4: a studio with seeded Autotune data (versions, changes, 33 days of requests) -> v0384.js
  UDA=$(UD autotune); rm -rf "$UDA"; mkdir -p "$UDA"
  python3 "$TS/tools/seed_autotune_demo.py" "$UDA" >/dev/null
  start_studio $((PORT0+13)) "$UDA"
  shots $((PORT0+13)) v0384
  stop_last
  finish_stage autotune
fi

copy_out
# a complete run stamps the screenshots with the app version (tests/test_screenshots_stamp.py checks it)
if [ "$STAGES" = "main update github tabs llm memory sync autotune" ]; then cp "$SRC/packaging/VERSION" "$SRC/docs/screenshots/.version"; fi
echo "Done. Output kept in $T. Review git status, then follow docs/RELEASE_CHECKLIST.md"
