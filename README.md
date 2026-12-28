# Libratone Network Audio (prototype)

A Linux system-audio-to-Libratone DLNA bridge prototype for Pop!_OS 24.04 / COSMIC.

## Current scope

This first scaffold establishes the project layout and a basic user-space HTTP audio stream endpoint.
It is **not yet a complete speaker driver**: UPnP discovery/control, PipeWire monitor capture,
codec pipeline, speaker/group selection, and reconnect logic are follow-up implementation steps.

The intended architecture:
- PipeWire virtual sink for all desktop audio
- daemon captures its monitor stream and exposes a continuous HTTP audio stream
- UPnP AVTransport starts that stream on a Libratone renderer
- user service + distro-packaged dependencies; no manually downloaded upstream binaries

## Requirements (APT)

```sh
sudo apt install python3 python3-venv python3-gi gir1.2-glib-2.0 pipewire pipewire-pulse wireplumber ffmpeg
```

The packages above are a development starting point; exact runtime dependencies will be refined as the GStreamer/PipeWire capture implementation lands.

## Run the prototype

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e .
libratone-network-audio --config config.example.toml
```

Then check `http://127.0.0.1:8765/health`.

## Roadmap

1. PipeWire virtual sink installer and safe removal
2. UPnP/SSDP discovery with device details and friendly names
3. AVTransport control and one-speaker streaming proof of concept
4. Capture virtual-sink monitor and encode a continuous DLNA-compatible stream
5. Start/stop/pause, reconnection, backoff and playback recovery
6. Libratone group support and COSMIC-friendly device chooser
7. Debian package, systemd user service, integration tests and hardware validation

## Hardware validation

Test with a standalone Libratone renderer first, then existing SoundSpace Link groups.
DLNA live streams can introduce buffering and may behave differently from file playback;
latency, uninterrupted streaming, pause/resume and recovery need real-speaker validation.
