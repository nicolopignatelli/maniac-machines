# SPDX-License-Identifier: GPL-3.0-or-later
"""maniac.engine.build.symbols: the names of a game's sources and their numbers."""

import tempfile
import unittest
from pathlib import Path

from fakes import SYMBOLS

from maniac.engine.build.symbols import SymbolError, Symbols


class SymbolsTest(unittest.TestCase):
    def test_numbers_and_names(self):
        self.assertEqual(SYMBOLS.id("bitvar", "introDone"), 0)
        self.assertEqual(SYMBOLS.id("bitvar", "7"), 7)
        self.assertEqual(SYMBOLS.name("verb", 2), "LookAt")

    def test_room_qualified_and_current_room(self):
        with self.assertRaisesRegex(SymbolError, "ambiguous: Street::door, Hall::door"):
            SYMBOLS.id("object", "door")
        self.assertEqual(SYMBOLS.id("object", "Hall::door"), 30)
        self.assertEqual(SYMBOLS.id("object", "door", room="Street"), 18)

    def test_unknown_names_list_the_known_ones(self):
        with self.assertRaisesRegex(SymbolError, "known: coins"):
            SYMBOLS.id("var", "gold")
        with self.assertRaisesRegex(SymbolError, "no symbol table"):
            Symbols().id("var", "gold")

    def test_load_reads_what_sld_writes(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "symbols.json").write_text(
                '{"version":6,"symbols":[\n  {"type":"bitvar","name":"theEnd","id":1}\n]}\n')
            self.assertEqual(Symbols.load(d).id("bitvar", "theEnd"), 1)
            self.assertFalse(Symbols.load(Path(d) / "missing"))



if __name__ == "__main__":
    unittest.main()
