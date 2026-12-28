#!/usr/bin/env bash
# Start Oli as a LAN music server (accessible from phones, tablets, and other PCs on your Wi-Fi).
# Usage:
#   ./lan-server.sh [MUSIC_FOLDER] [PORT]
#
# If MUSIC_FOLDER is omitted, auto-detects an attached library under mounted media drives or ~/Music.

set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
MUSIC_DIR="${1:-}"
PORT="${2:-8080}"

find_library_root() {
    local base="$1"
    if [[ -f "${base}/_Player/library.js" ]]; then
        printf '%s\n' "$base"
        return 0
    fi
    local hit
    hit="$(find "$base" -maxdepth 2 -path "*/_Player/library.js" -print -quit 2>/dev/null || true)"
    if [[ -n "$hit" ]]; then
        dirname "$(dirname "$hit")"
        return 0
    fi
    return 1
}

if [[ -z "$MUSIC_DIR" ]]; then
    for root in "/run/media/${USER}"/* "/media/${USER}"/* "/Volumes"/* "${HOME}/Music"; do
        [[ -d "$root" ]] || continue
        if found="$(find_library_root "$root")"; then
            MUSIC_DIR="$found"
            break
        fi
    done
fi

if [[ -z "$MUSIC_DIR" || ! -d "$MUSIC_DIR" ]]; then
    echo "Could not find a music folder automatically." >&2
    echo "Usage: $0 /path/to/music [port]" >&2
    exit 1
fi

need_web_build() {
    local index="${HERE}/dist/index.html"
    [[ ! -f "$index" ]] && return 0
    [[ -n "$(find "${HERE}/page" "${HERE}/presets" "${HERE}/screens" "${HERE}/build_web.py" "${HERE}/build_player.py" "${HERE}/eq_presets.py" "${HERE}/oli.ico" -maxdepth 2 -newer "$index" -print -quit 2>/dev/null || true)" ]]
}

if need_web_build; then
    echo "Building Oli web bundle in ${HERE}/dist..."
    python3 "${HERE}/build_web.py" --out "${HERE}/dist"
fi

# songs that are new or changed since the last time. If the build stops, such as when many songs are missing, the old library is served
if [[ -f "${MUSIC_DIR}/_Player/library.js" ]]; then
    echo "Looking for new songs..."
    python3 "${HERE}/build_player.py" "$MUSIC_DIR" || echo "The library stays as it was."
fi

echo "Starting Oli LAN server for: ${MUSIC_DIR}"
echo "Tip: if another device on Wi-Fi cannot connect, allow port ${PORT} in your firewall."
echo ""

# each listener has a profile. The "Owner code" that is printed below makes the one who types it in Oli the owner of the server
exec python3 "${HERE}/serve.py" "$MUSIC_DIR" \
    --host 0.0.0.0 \
    --profiles \
    --rescan 60 \
    --port "$PORT" \
    --web-dir "${HERE}/dist" \
    --cache-dir "${HOME}/.cache/oli-transcode"
