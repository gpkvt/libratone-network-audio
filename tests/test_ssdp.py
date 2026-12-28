import socket
import unittest
import xml.etree.ElementTree as ET
from unittest.mock import patch

from libratone_network_audio import ssdp
from libratone_network_audio.ssdp import _parse_ssdp, _text


class SSDPParsingTests(unittest.TestCase):
    def test_text_ignores_xml_namespace(self):
        root = ET.fromstring('<root xmlns="urn:test"><friendlyName>Living Room</friendlyName></root>')
        self.assertEqual(_text(root, "friendlyName"), "Living Room")

    def test_parse_search_response_headers(self):
        status, headers = _parse_ssdp(
            b"HTTP/1.1 200 OK\r\nLOCATION: http://192.168.42.132/description.xml\r\nST: urn:test\r\n\r\n"
        )
        self.assertEqual(status, "HTTP/1.1 200 OK")
        self.assertEqual(headers["location"], "http://192.168.42.132/description.xml")

    def test_parse_alive_announcement(self):
        status, headers = _parse_ssdp(
            b"NOTIFY * HTTP/1.1\r\nNTS: ssdp:alive\r\nNT: urn:schemas-upnp-org:device:MediaRenderer:1\r\nLOCATION: http://192.168.42.133:49152/description.xml\r\n\r\n"
        )
        self.assertEqual(status, "NOTIFY * HTTP/1.1")
        self.assertEqual(headers["nts"], "ssdp:alive")
        self.assertEqual(headers["location"], "http://192.168.42.133:49152/description.xml")

    def test_discovery_joins_multicast_and_accepts_alive_announcement(self):
        class FakeSocket:
            def __init__(self):
                self.options = []
                self.bound = None
                self.closed = False
                self.messages = 0

            def setsockopt(self, level, option, value):
                self.options.append((level, option, value))

            def bind(self, address):
                self.bound = address

            def settimeout(self, timeout):
                pass

            def sendto(self, message, address):
                self.destination = address

            def recvfrom(self, size):
                if self.messages == 0:
                    self.messages += 1
                    return (
                        b"NOTIFY * HTTP/1.1\r\nNTS: ssdp:alive\r\n"
                        b"NT: urn:schemas-upnp-org:device:MediaRenderer:1\r\n"
                        b"LOCATION: http://192.168.42.133:49152/description.xml\r\n\r\n",
                        ("192.168.42.133", 1900),
                    )
                raise socket.timeout

            def close(self):
                self.closed = True

        fake = FakeSocket()
        renderer = ssdp.Renderer(
            "Schlaf",
            "http://192.168.42.133:49152/description.xml",
            "http://192.168.42.133:49152/upnp/control/rendertransport1",
            "urn:schemas-upnp-org:service:AVTransport:1",
        )
        with patch.object(ssdp, "_interface_ipv4", return_value="192.168.42.127"), \
             patch.object(ssdp.socket, "socket", return_value=fake), \
             patch.object(ssdp, "describe", return_value=renderer), \
             patch.object(ssdp.time, "monotonic", side_effect=[0.0, 0.0, 4.0]):
            devices = ssdp.discover(interface="wlan0")

        self.assertEqual(devices, [renderer])
        self.assertIn(
            (socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP,
             socket.inet_aton("239.255.255.250") + socket.inet_aton("192.168.42.127")),
            fake.options,
        )
        self.assertEqual(fake.bound, ("", 1900))
        self.assertEqual(fake.destination, ("239.255.255.250", 1900))
        self.assertTrue(fake.closed)


if __name__ == "__main__":
    unittest.main()
