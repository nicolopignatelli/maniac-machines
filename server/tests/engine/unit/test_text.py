# SPDX-License-Identifier: GPL-3.0-or-later
"""maniac.engine.resources.text and maniac.engine.build.text: game text in the
Studio's code page, and sources with their text written in it."""

import unittest

from maniac.engine.build.text import SourceTextError, encode_source
from maniac.engine.resources.text import CHARACTERS, CODE_PAGE, UnwritableText, decode, encode


class CodePageTest(unittest.TestCase):
    def test_windows_1252_but_for_what_the_engine_cant_take(self):
        for c in "Aa0 ~àèìòù€™“”–—…«»":
            with self.subTest(char=c):
                self.assertEqual(encode(c), c.encode("cp1252"))
        # "@" is never drawn by a v6 game, 0xFE and 0xFF start its codes.
        self.assertEqual(encode("@þÿ"), bytes([0x81, 0x8D, 0x8F]))
        used = set(CODE_PAGE.values())
        self.assertTrue(used.isdisjoint({0x40, 0xFE, 0xFF}) and all(0x20 <= b < 0xFF for b in used))
        self.assertEqual(len(used), len(CODE_PAGE))     # a byte for each character, each its own

    def test_text_comes_back_as_it_went(self):
        self.assertEqual(decode(encode(CHARACTERS)), CHARACTERS)
        self.assertEqual(decode(b"\x01a"), "\x01a")           # a byte it gives no character stays as it is

    def test_a_character_it_cant_hold(self):
        for text, bad in (("Łódź", "Ł"), ("a\nb", "\n"), ("→", "→")):
            with self.subTest(text=text), self.assertRaises(UnwritableText) as e:
                encode(text)
            self.assertEqual(e.exception.character, bad)


class SourceTest(unittest.TestCase):
    def test_strings_and_characters_go_into_the_code_page(self):
        src = 'name = "Nicolò 5€"; c = \'è\'; s = "a \\"ò\\" b";'
        self.assertEqual(encode_source(src), src.encode("cp1252"))

    def test_the_rest_stays_as_it_is(self):
        src = '// già\n/* «più» */ x = 1; // "ò"\n'
        self.assertEqual(encode_source(src), src.encode())

    def test_a_character_it_cant_hold_is_said_with_its_line(self):
        with self.assertRaises(SourceTextError) as e:
            encode_source('// first\nx = "fine";\ny = "Łódź";\n')
        self.assertEqual(e.exception.line, 3)
        self.assertIn("'Ł'", str(e.exception))
        encode_source("// Łódź, in a comment\n")


if __name__ == "__main__":
    unittest.main()
