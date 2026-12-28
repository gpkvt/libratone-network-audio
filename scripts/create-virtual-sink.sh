#!/usr/bin/env bash
set -euo pipefail

# Creates a PipeWire/PulseAudio-compatible virtual sink using pactl.
# Run as the logged-in desktop user, not with sudo.
SINK_NAME="libratone_audio_sink"

if ! command -v pactl >/dev/null 2>&1; then
    echo "pactl is missing. Install the distro package pipewire-pulse." >&2
    exit 1
fi

if pactl list short sinks | awk '{print $2}' | grep -Fxq "$SINK_NAME"; then
    echo "Sink '$SINK_NAME' already exists."
    exit 0
fi

pactl load-module module-null-sink \
    sink_name="$SINK_NAME" \
    sink_properties="device.description=Libratone_Network_Audio"

echo "Created virtual sink '$SINK_NAME'. Select it in COSMIC sound settings."
echo "Monitor source: ${SINK_NAME}.monitor"
