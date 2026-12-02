#!/usr/bin/env bash
# Downloads the local-model engine (llama-server) and the model into <dest>, checking SHA-256 from localmodel.lock.
# Refuses any file whose hash is not pinned: nothing unverified ever enters an installer.
#   usage: fetch_localmodel.sh <dest-dir> [platform-key]      (platform keys are listed in localmodel.lock)
set -euo pipefail
DEST="${1:?destination dir}"; KEY="${2:-$(uname -s | tr A-Z a-z)-$(uname -m)}"
LOCK="$(dirname "$0")/localmodel.lock"
mkdir -p "$DEST"
while read -r name url sha key; do
  case "$name" in ''|\#*) continue ;; esac
  [ "$key" = "any" ] || [ "$key" = "$KEY" ] || continue
  [ -n "$sha" ] && [ "$sha" != "PIN-ME" ] || { echo "ERROR: $name has no pinned sha256 in localmodel.lock" >&2; exit 1; }
  out="$DEST/$name"
  curl -fL --retry 3 -o "$out.part" "$url"
  echo "$sha  $out.part" | shasum -a 256 -c - >/dev/null || { rm -f "$out.part"; echo "ERROR: sha256 mismatch for $name" >&2; exit 1; }
  mv "$out.part" "$out"; chmod +x "$out" 2>/dev/null || true
  echo "ok $name"
done < "$LOCK"
