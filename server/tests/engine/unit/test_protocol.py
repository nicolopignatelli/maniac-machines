# SPDX-License-Identifier: GPL-3.0-or-later
"""The bridge describes its commands, and its client speaks its protocol."""

import re
import unittest

from protocol_spec import ROOT, commands

from maniac.engine.runtime import bridge

HEADER = ROOT / "engine" / "agent_bridge" / "agent_bridge.h"


class ProtocolTest(unittest.TestCase):
    def test_every_command_says_what_it_does(self):
        # `help` is the command reference (docs/bridge-protocol.md points to it).
        names = [c["name"] for c in commands()]
        self.assertTrue(names)
        self.assertEqual(len(names), len(set(names)), "a command is declared twice")
        for cmd in commands():
            with self.subTest(cmd["name"]):
                self.assertTrue(cmd["about"].strip(), "no description in agent_bridge_commands.h")

    def test_client_and_bridge_speak_the_same_version(self):
        m = re.search(r"kBridgeProtocol = (\d+)", HEADER.read_text())
        self.assertEqual(int(m.group(1)), bridge.PROTOCOL)


if __name__ == "__main__":
    unittest.main()
