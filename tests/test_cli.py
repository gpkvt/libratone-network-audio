import unittest
from pathlib import Path
from unittest.mock import patch

from libratone_network_audio import cli


class DiscoverCommandTests(unittest.TestCase):
    def test_missing_config_uses_defaults(self):
        self.assertEqual(cli.load_config(Path("/nonexistent/config.toml")), {})

    def test_unusable_interface_exits_with_a_hint(self):
        argv = ["libratone-network-audio", "--config", "/nonexistent/config.toml", "discover", "--interface", "nope0"]
        with patch("sys.argv", argv), \
             patch.object(cli, "discover", side_effect=OSError(19, "No such device")):
            with self.assertRaises(SystemExit) as raised:
                cli.main()
        self.assertIn("'nope0'", str(raised.exception))
        self.assertIn("--interface", str(raised.exception))


if __name__ == "__main__":
    unittest.main()
