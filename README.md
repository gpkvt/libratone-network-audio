# Libratone Network Audio

A Linux system-audio-to-Libratone DLNA bridge for Pop!_OS 24.04 / COSMIC.

## Implemented

- SSDP discovery of UPnP MediaRenderer devices and their AVTransport service, with multicast explicitly bound to the configured LAN interface.
- UPnP AVTransport SetAVTransportURI, Play, Pause and Stop actions.
- Live MP3 stream endpoint. When a speaker requests `/stream.mp3`, FFmpeg captures the configured PipeWire PulseAudio monitor and encodes MP3 in real time.
- CLI commands for discovery and transport control.

This is an early playback implementation. It does not yet create/manage the virtual sink, provide a speaker chooser, coordinate SoundSpace groups, or automatically reconnect. Hardware compatibility, continuous playback, latency and stream buffering must still be verified with Libratone devices.

## APT dependencies

Install only distro packages:

```sh
sudo apt install python3 python3-venv python3-pip ffmpeg pipewire pipewire-pulse wireplumber
```

Python 3.11 or newer is required. No third-party Python runtime packages are required.

## Install

```sh
make install
```

This clears the terminal, pulls the latest changes, and installs the program into its own virtual environment below `~/.local`, with the command in `~/.local/bin`. It also installs a systemd user service and creates `~/.config/libratone-network-audio/config.toml` if it does not exist. Run it again to update; the service is restarted if it is running. `make install UPDATE=0` skips the pull, and `make uninstall` removes everything except the configuration.

Create the virtual sink first (`scripts/create-virtual-sink.sh`), then start the live stream as a service:

```sh
systemctl --user enable --now libratone-network-audio.service
```

## Install for development

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e .
mkdir -p ~/.config/libratone-network-audio
cp config.example.toml ~/.config/libratone-network-audio/config.toml
```

## Discover speakers

SSDP multicast is sent over the configured LAN interface, rather than relying on the system multicast route. This matters when a VPN (such as Proton VPN) captures the default multicast route.

Set `[network].interface` in the TOML file to the interface connected to the speakers' LAN (for example, `wlan0`), or override it for one run:

```sh
libratone-network-audio --config ~/.config/libratone-network-audio/config.toml discover
libratone-network-audio --config ~/.config/libratone-network-audio/config.toml discover --interface wlan0
```

The command prints each renderer's description URL and AVTransport control URL.

## Start the live stream

Ensure the configured monitor source exists (for example, create the project's virtual sink first), then run:

```sh
libratone-network-audio --config ~/.config/libratone-network-audio/config.toml serve
```

Check `http://127.0.0.1:8765/health`. The speaker must be able to reach the host's LAN address on TCP port 8765. Do not use 127.0.0.1 in the stream URL sent to the speaker.

## Start playback

In another terminal, substitute the renderer description URL from discovery and the computer's LAN IP:

```sh
libratone-network-audio --config ~/.config/libratone-network-audio/config.toml play \
  --renderer-url http://192.168.42.132:49152/description.xml \
  --stream-url http://192.168.42.X:8765/stream.mp3
```

Pause and stop use the same renderer URL:

```sh
libratone-network-audio --config ~/.config/libratone-network-audio/config.toml pause --renderer-url http://192.168.42.132:49152/description.xml
libratone-network-audio --config ~/.config/libratone-network-audio/config.toml stop --renderer-url http://192.168.42.132:49152/description.xml
```

The stream is pulled by the renderer. If the speaker cannot fetch the URL, check UFW and ensure TCP 8765 is allowed from the LAN.

## Current limitations

- One HTTP stream client currently starts one FFmpeg capture process; multiple simultaneous speakers do not yet share a synchronized encoded stream.
- No automatic network-interface/IP selection, virtual-sink lifecycle, group management, recovery loop, or COSMIC UI.
- The HTTP health endpoint confirms service availability, not that a speaker is playing.
- Real Libratone hardware testing is required before claiming playback support.

## More

- [Documentation](docs/README.md): configuration and troubleshooting
- [Changelog](CHANGELOG.md)
- [Contributing](CONTRIBUTING.md), [support](SUPPORT.md) and [security](SECURITY.md)

## License

[MIT](LICENSE)
