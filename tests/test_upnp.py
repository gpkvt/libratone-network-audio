import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

from libratone_network_audio.ssdp import Renderer
from libratone_network_audio import upnp


class UPnPTests(unittest.TestCase):
    def setUp(self):
        self.renderer = Renderer(
            "Libratone", "http://192.0.2.10/description.xml",
            "http://192.0.2.10/upnp/control/AVTransport1",
            "urn:schemas-upnp-org:service:AVTransport:1",
        )

    def test_metadata_contains_dlna_mp3_resource(self):
        metadata = ET.fromstring(upnp._metadata("http://192.0.2.20:8765/stream.mp3"))
        resource = next(node for node in metadata.iter() if node.tag.endswith("res"))
        self.assertEqual(resource.text, "http://192.0.2.20:8765/stream.mp3")
        self.assertIn("audio/mpeg", resource.attrib["protocolInfo"])
        self.assertIn("DLNA.ORG_PN=MP3", resource.attrib["protocolInfo"])

    @patch("libratone_network_audio.upnp.action")
    def test_play_sets_uri_with_didl_metadata_then_starts(self, action):
        upnp.play(self.renderer, "http://192.0.2.20:8765/stream.mp3")
        self.assertEqual(action.call_count, 2)
        self.assertEqual(action.call_args_list[0].args[1], "SetAVTransportURI")
        metadata = action.call_args_list[0].args[2]["CurrentURIMetaData"]
        self.assertIn("DIDL-Lite", metadata)
        self.assertEqual(action.call_args_list[1].args[1], "Play")

    @patch("libratone_network_audio.upnp.action")
    def test_stop(self, action):
        upnp.stop(self.renderer)
        action.assert_called_once_with(self.renderer, "Stop", {"InstanceID": "0"})

    @patch("libratone_network_audio.upnp.action")
    def test_pause(self, action):
        upnp.pause(self.renderer)
        action.assert_called_once_with(self.renderer, "Pause", {"InstanceID": "0"})


if __name__ == "__main__":
    unittest.main()
