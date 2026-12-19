# SPDX-License-Identifier: GPL-3.0-or-later
"""maniac.engine.build.interface: game.sch, how a game configures the interface; and the
interface's two parts, its machinery and the default presentation."""

import re
import unittest
from pathlib import Path

from maniac.engine.build.interface import CONSTANTS, DEFAULT_CONSTANTS, InterfaceError, header
from maniac.engine.build.pipeline import LIB, OWN_UI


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
        default = (LIB / "default.scc").read_text() + (LIB / "default.sch").read_text()
        used = {name for name in DEFAULT_CONSTANTS if re.search(rf"\b{name}\b", default)}
        self.assertEqual(used, set(DEFAULT_CONSTANTS))

    def test_the_default_presentation_by_default(self):
        text = header()
        self.assertIn('#include "maniac.sch"\n#include "default.sch"\n', text)
        for name, default in DEFAULT_CONSTANTS.items():
            self.assertIn(f"#define {name} {default}\n", text)

    def test_a_game_with_its_own_presentation(self):
        text = header("verb Line @ 40;", default_ui=False, LAST_ACTION=2)
        self.assertNotIn("default.sch", text)
        self.assertNotIn("#define INV_SLOTS", text)
        self.assertIn("#define LAST_ACTION 2\n", text)
        with self.assertRaisesRegex(InterfaceError, "no INV_SLOTS"):
            header(default_ui=False, INV_SLOTS=4)


class PartsTest(unittest.TestCase):
    def test_the_machinery_names_nothing_of_a_presentation(self):
        machinery = (LIB / "maniac.scc").read_text() + (LIB / "maniac.sch").read_text()
        for name in ["SentenceLine", "InvSlot0", "InvUp", "Choice0", "ChoiceUp", "invOffset", "choiceOffset",
                     "rightShown", *DEFAULT_CONSTANTS]:
            self.assertIsNone(re.search(rf"\b{name}\b", machinery), name)

    def test_a_game_brings_its_own_presentation_by_declaring_room_ui(self):
        self.assertTrue(OWN_UI.search("// mine\nroom Ui {\n"))
        self.assertTrue(OWN_UI.search("  room Ui{"))
        self.assertFalse(OWN_UI.search("room UiParts {"))
        self.assertFalse(OWN_UI.search("// room Ui is the presentation"))


if __name__ == "__main__":
    unittest.main()
