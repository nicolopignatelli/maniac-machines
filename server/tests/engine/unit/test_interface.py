# SPDX-License-Identifier: GPL-3.0-or-later
"""maniac.engine.build.interface: game.sch, how a game configures the interface."""

import re
import unittest
from pathlib import Path

from maniac.engine.build.interface import CONSTANTS, InterfaceError, header
from maniac.engine.build.pipeline import LIB


class HeaderTest(unittest.TestCase):
    def test_every_constant_the_interface_reads_has_a_default(self):
        text = header()
        self.assertIn('#include "maniac.sch"', text)
        for name, default in CONSTANTS.items():
            self.assertIn(f"#define {name} {default}\n", text)

    def test_given_constants_and_declarations(self):
        text = header("actor hero;", "A test game.", INV_SLOTS=4, ITEMS_ROOM="Items")
        self.assertIn("#define INV_SLOTS 4\n", text)
        self.assertIn("#define ITEMS_ROOM Items\n", text)
        self.assertIn("// A test game.", text)
        self.assertTrue(text.rstrip().endswith("actor hero;"))

    def test_a_constant_the_interface_does_not_read(self):
        with self.assertRaisesRegex(InterfaceError, "no INVENTORY"):
            header(INVENTORY=4)

    def test_the_constants_are_the_ones_the_interface_reads(self):
        lib = (LIB / "maniac.scc").read_text() + (LIB / "maniac.sch").read_text()
        used = {name for name in CONSTANTS if re.search(rf"\b{name}\b", lib)}
        self.assertEqual(used, set(CONSTANTS))
        self.assertTrue(Path(LIB / "maniac.sch").is_file())


if __name__ == "__main__":
    unittest.main()
