from __future__ import annotations

import argparse
import logging
import tomllib
from pathlib import Path

from .ssdp import discover, describe
from .stream import run_server
from .upnp import pause as pause_renderer, play as play_renderer, stop as stop_renderer


def load_config(path: Path) -> dict:
    if not path.exists():
        return {}
    with path.open("rb") as stream:
        return tomllib.load(stream)


def main() -> None:
    parser = argparse.ArgumentParser(description="PipeWire-to-Libratone DLNA audio bridge")
    parser.add_argument("--config", type=Path, default=Path("~/.config/libratone-network-audio/config.toml").expanduser())
    sub = parser.add_subparsers(dest="command")
    sub.add_parser("serve", help="serve the live PipeWire monitor as MP3")
    discover_parser = sub.add_parser("discover", help="discover UPnP media renderers")
    discover_parser.add_argument("--interface", help="LAN interface for SSDP multicast (default: config or wlan0)")
    discover_parser.add_argument("--timeout", type=float, default=10.0, help="seconds to listen for SSDP responses and announcements (default: 10)")
    for command in ("play", "stop", "pause"):
        item = sub.add_parser(command, help=f"{command} on a renderer")
        item.add_argument("--renderer-url", required=True, help="renderer description.xml URL")
        if command == "play":
            item.add_argument("--stream-url", required=True, help="HTTP URL reachable by the speaker")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    config = load_config(args.config)
    server = config.get("server", {})
    audio = config.get("audio", {})
    network = config.get("network", {})
    command = args.command or "serve"

    if command == "serve":
        run_server(server.get("host", "0.0.0.0"), int(server.get("port", 8765)),
                   audio.get("monitor_source", "libratone_audio_sink.monitor"),
                   int(audio.get("sample_rate", 44100)), int(audio.get("channels", 2)))
    elif command == "discover":
        interface = args.interface or network.get("interface", "wlan0")
        try:
            devices = discover(timeout=args.timeout, interface=interface)
        except (OSError, ValueError) as error:
            raise SystemExit(
                f"SSDP discovery on interface {interface!r} failed: {error}\n"
                "Select your LAN interface with --interface or [network].interface (see 'ip -br addr')."
            ) from error
        if not devices:
            print("No UPnP MediaRenderer devices found.")
        for device in devices:
            print(f"{device.name}\n  description: {device.location}\n  AVTransport: {device.control_url}")
    else:
        renderer = describe(args.renderer_url)
        if renderer is None:
            raise SystemExit("The selected device does not expose UPnP AVTransport.")
        if command == "play":
            play_renderer(renderer, args.stream_url)
        elif command == "stop":
            stop_renderer(renderer)
        elif command == "pause":
            pause_renderer(renderer)
        print(f"{command.capitalize()} command sent to {renderer.name}.")


if __name__ == "__main__":
    main()
