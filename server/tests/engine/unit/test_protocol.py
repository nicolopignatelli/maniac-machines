# SPDX-License-Identifier: GPL-3.0-or-later
"""The bridge protocol's documentation and clients agree with the bridge."""

import re
import unittest

from protocol_spec import ROOT, commands, usage

from maniac.engine.runtime import bridge

DOC = ROOT / "docs" / "bridge-protocol.md"
HEADER = ROOT / "engine" / "agent_bridge" / "agent_bridge.h"


def documented() -> dict[str, tuple[str, str]]:
    """Command name -> (usage, reply fields) from the docs' command table."""
    out = {}
    text = DOC.read_text()
    table = text[text.index("| Command | Reply fields | Notes |"):]
    for line in table.splitlines()[2:]:
        if not line.startswith("|"):
            break
        cells = [c.strip() for c in re.split(r"(?<!\\)\|", line)[1:-1]]
        use = cells[0].strip("`").replace("\\|", "|")
        out[use.split()[0]] = (use, cells[1].strip("`"))
    return out


class ProtocolDocTest(unittest.TestCase):
    def test_every_command_is_documented_as_declared(self):
        docs = documented()
        for cmd in commands():
            with self.subTest(cmd["name"]):
                self.assertIn(cmd["name"], docs, "missing from the table in docs/bridge-protocol.md")
                self.assertEqual(docs[cmd["name"]], (usage(cmd), " ".join(cmd["reply"])))
        self.assertEqual(set(docs) - {c["name"] for c in commands()}, set(), "documented but not declared")

    def test_client_and_bridge_speak_the_same_version(self):
        m = re.search(r"kBridgeProtocol = (\d+)", HEADER.read_text())
        self.assertEqual(int(m.group(1)), bridge.PROTOCOL)


if __name__ == "__main__":
    unittest.main()
