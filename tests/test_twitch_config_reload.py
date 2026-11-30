"""The bridge reloads conf.yaml in its own session without restarting the server."""

import json
import unittest
from pathlib import Path

import twitch_bridge

ROOT = Path(__file__).resolve().parents[1]


class ConfigReloadTests(unittest.TestCase):
    def test_model_ready_marks_config_ready(self):
        twitch_bridge.config_ready.clear()
        self.addCleanup(twitch_bridge.config_ready.clear)
        twitch_bridge.handle_server_message(
            json.dumps({"type": "set-model-and-conf", "client_uid": "probe"})
        )
        self.assertTrue(twitch_bridge.config_ready.is_set())

    def test_switch_payload_targets_conf_yaml(self):
        self.assertEqual(
            json.loads(twitch_bridge.CONFIG_SWITCH_PAYLOAD),
            {"type": "switch-config", "file": "conf.yaml"},
        )

    def test_ws_loop_sends_switch_once_per_connection(self):
        source = (ROOT / "twitch_bridge.py").read_text(encoding="utf-8")
        self.assertIn("if not config_switched and config_ready.is_set():", source)
        self.assertIn("await ws.send(CONFIG_SWITCH_PAYLOAD)", source)


if __name__ == "__main__":
    unittest.main()
