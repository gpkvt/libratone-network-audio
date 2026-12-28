from __future__ import annotations

import fcntl
import socket
import struct
import time
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from urllib.parse import urljoin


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
    message = "\r\n".join([
        "M-SEARCH * HTTP/1.1",
        "HOST: 239.255.255.250:1900",
        'MAN: "ssdp:discover"',
        "MX: 2",
        "ST: urn:schemas-upnp-org:device:MediaRenderer:1",
        "", "",
    ]).encode("ascii")
    found: dict[str, Renderer] = {}
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
    sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_IF, socket.inet_aton(local_address))
    sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 2)
    sock.bind((local_address, 0))
    sock.settimeout(0.25)
    try:
        sock.sendto(message, ("239.255.255.250", 1900))
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            try:
                data, _ = sock.recvfrom(65507)
            except socket.timeout:
                continue
            headers = {}
            for line in data.decode("utf-8", "ignore").splitlines()[1:]:
                if ":" in line:
                    key, value = line.split(":", 1)
                    headers[key.strip().lower()] = value.strip()
            location = headers.get("location")
            if not location or location in found:
                continue
            try:
                renderer = describe(location)
                if renderer:
                    found[location] = renderer
            except (OSError, ValueError, ET.ParseError):
                continue
    finally:
        sock.close()
    return sorted(found.values(), key=lambda item: item.name.casefold())
