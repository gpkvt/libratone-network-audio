from __future__ import annotations

import fcntl
import logging
import socket
import struct
import time
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from urllib.parse import urljoin


SSDP_GROUP = "239.255.255.250"
SSDP_PORT = 1900
MEDIA_RENDERER = "urn:schemas-upnp-org:device:MediaRenderer:1"
LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True)
class Renderer:
    name: str
    location: str
    control_url: str
    service_type: str


def _text(root: ET.Element, name: str, default: str = "") -> str:
    for node in root.iter():
        if node.tag.rsplit("}", 1)[-1] == name and node.text:
            return node.text.strip()
    return default


def _interface_ipv4(interface: str) -> str:
    if not interface or len(interface.encode()) > 15:
        raise ValueError("A valid Linux network interface name is required.")
    probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        request = struct.pack("256s", interface.encode())
        response = fcntl.ioctl(probe.fileno(), 0x8915, request)
        return socket.inet_ntoa(response[20:24])
    finally:
        probe.close()


def _parse_ssdp(data: bytes) -> tuple[str, dict[str, str]]:
    lines = data.decode("utf-8", "ignore").splitlines()
    if not lines:
        return "", {}
    headers: dict[str, str] = {}
    for line in lines[1:]:
        if ":" in line:
            key, value = line.split(":", 1)
            headers[key.strip().lower()] = value.strip()
    return lines[0].strip().upper(), headers


def describe(location: str, timeout: float = 3.0) -> Renderer | None:
    request = urllib.request.Request(location, headers={"User-Agent": "LibratoneNetworkAudio/0.2"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        xml = response.read(2_000_000)
    root = ET.fromstring(xml)
    base = _text(root, "URLBase", location)
    name = _text(root, "friendlyName", "Unknown renderer")
    for service in root.iter():
        if service.tag.rsplit("}", 1)[-1] != "service":
            continue
        fields = {child.tag.rsplit("}", 1)[-1]: (child.text or "").strip() for child in service}
        service_type = fields.get("serviceType", "")
        if service_type.endswith(":AVTransport:1") or service_type.endswith(":AVTransport:2"):
            control = urljoin(base.rstrip("/") + "/", fields.get("controlURL", ""))
            return Renderer(name, location, control, service_type)
    return None


def discover(timeout: float = 3.0, interface: str = "wlan0") -> list[Renderer]:
    local_address = _interface_ipv4(interface)
    LOGGER.info("Starting SSDP discovery on %s (%s), listening on UDP %s", interface, local_address, SSDP_PORT)
    message = "\r\n".join([
        "M-SEARCH * HTTP/1.1",
        f"HOST: {SSDP_GROUP}:{SSDP_PORT}",
        'MAN: "ssdp:discover"',
        "MX: 2",
        f"ST: {MEDIA_RENDERER}",
        "", "",
    ]).encode("ascii")
    found: dict[str, Renderer] = {}
    attempted: set[str] = set()
    received = 0
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
    try:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_IF, socket.inet_aton(local_address))
        sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 2)
        membership = socket.inet_aton(SSDP_GROUP) + socket.inet_aton(local_address)
        sock.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP, membership)
        sock.bind(("", SSDP_PORT))
        LOGGER.info("SSDP socket bound to UDP %s; joined %s on %s", SSDP_PORT, SSDP_GROUP, interface)
        sock.settimeout(0.25)
        sock.sendto(message, (SSDP_GROUP, SSDP_PORT))
        LOGGER.info("Sent MediaRenderer M-SEARCH via %s to %s:%s", local_address, SSDP_GROUP, SSDP_PORT)
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            try:
                data, source = sock.recvfrom(65507)
            except socket.timeout:
                continue
            status, headers = _parse_ssdp(data)
            if source[0] == local_address and source[1] == SSDP_PORT and status.startswith("M-SEARCH "):
                continue
            received += 1
            location = headers.get("location", "")
            LOGGER.info(
                "SSDP datagram #%d from %s: %s; NT=%s; NTS=%s; LOCATION=%s",
                received, source, status, headers.get("nt", headers.get("st", "")),
                headers.get("nts", ""), location,
            )
            if status.startswith("NOTIFY ") and headers.get("nts", "").lower() != "ssdp:alive":
                continue
            if not (status.startswith("HTTP/") or status.startswith("NOTIFY ")):
                continue
            if not location or location in attempted:
                continue
            attempted.add(location)
            LOGGER.info("Inspecting SSDP device description from %s (announced by %s)", location, source)
            try:
                renderer = describe(location)
                if renderer:
                    found[location] = renderer
                    LOGGER.info("Discovered MediaRenderer: %s at %s", renderer.name, location)
                else:
                    LOGGER.info("Device at %s has no supported AVTransport service", location)
            except (OSError, ValueError, ET.ParseError) as error:
                LOGGER.warning("Could not inspect SSDP device at %s: %s", location, error)
        LOGGER.info("SSDP discovery finished: received %d datagrams, inspected %d descriptions, found %d renderers",
                    received, len(attempted), len(found))
    finally:
        sock.close()
    return sorted(found.values(), key=lambda item: item.name.casefold())
