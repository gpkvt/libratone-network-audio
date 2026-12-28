import unittest
import xml.etree.ElementTree as ET

from libratone_network_audio.ssdp import _text


class SSDPParsingTests(unittest.TestCase):
    def test_text_ignores_xml_namespace(self):
        root = ET.fromstring('<root xmlns="urn:test"><friendlyName>Living Room</friendlyName></root>')
        self.assertEqual(_text(root, "friendlyName"), "Living Room")


if __name__ == "__main__":
    unittest.main()
