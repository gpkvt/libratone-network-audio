#!/usr/bin/env bash
set -euo pipefail
SINK_NAME="libratone_audio_sink"
if command -v pactl >/dev/null 2>&1; then
    pactl list short modules | awk '$2 == "module-null-sink" && $0 ~ /libratone_audio_sink/ {print $1}' |
    while read -r module_id; do
        pactl unload-module "$module_id"
    done
fi
echo "Removed prototype virtual sink (if it was loaded)."
