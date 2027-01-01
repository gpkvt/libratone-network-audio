import socket
import unittest
import xml.etree.ElementTree as ET
from unittest.mock import patch

from libratone_network_audio import ssdp
from libratone_network_audio.ssdp import _text


class SSDPParsingTests(unittest.TestCase):
    def test_text_ignores_xml_namespace(self):
        root = ET.fromstring('<root xmlns="urn:test"><friendlyName>Living Room</friendlyName></root>')
        self.assertEqual(_text(root, "friendlyName"), "Living Room")

    def test_discovery_binds_multicast_to_selected_interface(self):
        class FakeSocket:
            def __init__(self):
                self.options = []
                self.bound = None
                self.closed = False

            def setsockopt(self, level, option, value):
                self.options.append((level, option, value))

            def bind(self, address):
                self.bound = address

            def settimeout(self, timeout):
                pass

            def sendto(self, message, address):
                self.destination = address

            def recvfrom(self, size):
                raise socket.timeout

            def close(self):
                self.closed = True

            def fileno(self):
                return 1

        fake = FakeSocket()
        with patch.object(ssdp, "_interface_ipv4", return_value="192.168.42.127"), \
             patch.object(ssdp.socket, "socket", return_value=fake), \
             patch.object(ssdp.time, "monotonic", side_effect=[0.0, 4.0]):
            self.assertEqual(ssdp.discover(interface="wlan0"), [])

        self.assertIn(
            (socket.IPPROTO_IP, socket.IP_MULTICAST_IF, socket.inet_aton("192.168.42.127")),
            fake.options,
        )
        self.assertEqual(fake.bound[0], "192.168.42.127")
        self.assertEqual(fake.destination, ("239.255.255.250", 1900))
        self.assertTrue(fake.closed)


if __name__ == "__main__":
    unittest.main()
