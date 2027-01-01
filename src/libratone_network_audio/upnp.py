from __future__ import annotations

import urllib.error
import urllib.request
import xml.etree.ElementTree as ET

from .ssdp import Renderer


class UPnPError(RuntimeError):
    pass


def _metadata(stream_url: str, title: str = "Libratone Network Audio") -> str:
    """Build the DIDL-Lite resource metadata expected by DLNA renderers."""
    didl = ET.Element("DIDL-Lite", {
        "xmlns": "urn:schemas-upnp-org:metadata-1-0/DIDL-Lite/",
        "xmlns:dc": "http://purl.org/dc/elements/1.1/",
        "xmlns:upnp": "urn:schemas-upnp-org:metadata-1-0/upnp/",
        "xmlns:dlna": "urn:schemas-dlna-org:metadata-1-0/",
    })
    item = ET.SubElement(didl, "item", {
        "id": "0",
        "parentID": "0",
        "restricted": "1",
    })
    ET.SubElement(item, "dc:title").text = title
    ET.SubElement(item, "upnp:class").text = "object.item.audioItem.musicTrack"
    resource = ET.SubElement(item, "res", {
        "protocolInfo": (
            "http-get:*:audio/mpeg:"
            "DLNA.ORG_PN=MP3;DLNA.ORG_OP=00;DLNA.ORG_CI=0;"
            "DLNA.ORG_FLAGS=01700000000000000000000000000000"
        ),
    })
    resource.text = stream_url
    return ET.tostring(didl, encoding="unicode")


def action(renderer: Renderer, name: str, arguments: dict[str, str] | None = None) -> str:
    arguments = arguments or {}
    envelope = ET.Element("s:Envelope", {
        "xmlns:s": "http://schemas.xmlsoap.org/soap/envelope/",
        "s:encodingStyle": "http://schemas.xmlsoap.org/soap/encoding/",
    })
    body = ET.SubElement(envelope, "s:Body")
    command = ET.SubElement(body, f"u:{name}", {"xmlns:u": renderer.service_type})
    for key, value in arguments.items():
        ET.SubElement(command, key).text = value
    payload = ET.tostring(envelope, encoding="utf-8", xml_declaration=True)
    request = urllib.request.Request(
        renderer.control_url,
        data=payload,
        headers={
            "Content-Type": 'text/xml; charset="utf-8"',
            "SOAPAction": f'"{renderer.service_type}#{name}"',
            "User-Agent": "LibratoneNetworkAudio/0.3",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=8) as response:
            return response.read(1_000_000).decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        detail = exc.read(1_000_000).decode("utf-8", "replace")
        raise UPnPError(f"{name} failed: HTTP {exc.code}: {detail[:500]}") from exc
    except OSError as exc:
        raise UPnPError(f"{name} failed: {exc}") from exc


def play(renderer: Renderer, stream_url: str) -> None:
    action(renderer, "SetAVTransportURI", {
        "InstanceID": "0",
        "CurrentURI": stream_url,
        "CurrentURIMetaData": _metadata(stream_url),
    })
    action(renderer, "Play", {"InstanceID": "0", "Speed": "1"})


def stop(renderer: Renderer) -> None:
    action(renderer, "Stop", {"InstanceID": "0"})


def pause(renderer: Renderer) -> None:
    action(renderer, "Pause", {"InstanceID": "0"})
