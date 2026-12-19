# SPDX-License-Identifier: GPL-3.0-or-later
"""maniac.engine.resources.charset: SCUMM charsets rendered from TrueType fonts, and measured."""

import subprocess
import tempfile
import unittest
from pathlib import Path

from maniac.engine.resources import charset as charsets
from maniac.engine.resources.charset import FONTS, cmap_codepoints, font_path, make_charset, write_charset
from maniac.engine.resources.text import CODE_PAGE, decode
from maniac.toolchain import TOOLCHAIN
from scumm_formats import read_charset

FONT = "press-start-2p"  # installed by tools/bootstrap; designed at 8 px
PRINTABLE = [CODE_PAGE[chr(c)] for c in range(32, 127)]   # printable ASCII's bytes


@unittest.skipUnless((FONTS / f"{FONT}.ttf").is_file(), "toolchain fonts missing (run tools/bootstrap)")
class CharsetTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)

    def make(self, name="t", **kw):
        kw.setdefault("style", "plain")
        kw.setdefault("line_gap", 0)
        return read_charset(make_charset(self.dir / f"{name}.char", FONT, 8, **kw))

    def test_plain_matches_scummc_char(self):
        # ScummC's own `char` tool renders the same font through FreeType:
        # every glyph must have the same pixels, the same advance and the
        # charset the same line height. `char` puts each character at its
        # Latin-1 byte: those the code page puts there too are compared.
        ref_path = self.dir / "ref.char"
        subprocess.run([str(TOOLCHAIN / "bin" / "char"), "-ochar", str(ref_path),
                        "-font", str(font_path(FONT)), "-ch", str(8 * 64), "-hdpi", "72", "-vdpi", "72"],
                       check=True, capture_output=True)
        ref, ours = read_charset(ref_path), self.make()
        self.assertEqual((ours.bpp, ours.height), (ref.bpp, ref.height))
        mapped = cmap_codepoints(font_path(FONT))
        for code in range(32, 255):
            if code not in mapped or CODE_PAGE.get(chr(code)) != code:
                continue  # `char` draws a placeholder box there; we leave a gap
            with self.subTest(char=chr(code)):
                self.assertEqual(ours.glyphs[code].advance, ref.glyphs[code].advance)
                self.assertEqual(ours.glyphs[code].ink(), ref.glyphs[code].ink())

    def test_each_character_is_at_its_byte_in_the_code_page(self):
        cs = self.make()
        euro, at, o_grave = (cs.glyphs.get(CODE_PAGE[c]) for c in "€@ò")
        self.assertEqual((CODE_PAGE["€"], CODE_PAGE["@"], CODE_PAGE["ò"]), (0x80, 0x81, 0xF2))
        self.assertTrue(euro and at and o_grave and euro.ink() and at.ink() and o_grave.ink())
        self.assertNotIn(0x40, cs.glyphs)            # where the engine never draws
        self.assertNotIn(0xFE, cs.glyphs)            # the engine's codes start there
        measured = charsets.read_charset(self.dir / "t.char")
        self.assertEqual(measured.width("Nicolò"), measured.width("Nicolo"))   # the ò takes an o's room

    def test_outline_surrounds_the_plain_glyph(self):
        plain, outlined = self.make("p"), self.make("o", style="outline", outline_color=7)
        self.assertEqual(outlined.bpp, 2)
        self.assertEqual(outlined.height, plain.height + 2)
        self.assertEqual(outlined.colors[1], 7)  # pixel value 2 -> room colour 7
        for code in PRINTABLE:
            p, o = plain.glyphs[code], outlined.glyphs[code]
            with self.subTest(char=chr(code)):
                self.assertEqual(o.advance, p.advance)
                body = {(x, y - 1) for x, y in o.ink(1)}  # outline adds a row on top
                self.assertEqual(body, set(p.ink()))
                ring = {(x + dx, y + dy) for x, y in p.ink() for dx in (-1, 0, 1) for dy in (-1, 0, 1)}
                self.assertEqual({(x, y - 1) for x, y in o.ink(2)}, ring - set(p.ink()))

    def test_shadow_falls_down_right(self):
        plain, shadowed = self.make("p"), self.make("s", style="shadow")
        self.assertEqual(shadowed.height, plain.height + 1)
        for code in PRINTABLE:
            p, s = plain.glyphs[code], shadowed.glyphs[code]
            with self.subTest(char=chr(code)):
                self.assertEqual(set(s.ink(1)), set(p.ink()))
                self.assertEqual(set(s.ink(2)), {(x + 1, y + 1) for x, y in p.ink()} - set(p.ink()))

    def test_line_gap_adds_to_the_height(self):
        self.assertEqual(self.make("g", line_gap=3).height, self.make("n").height + 3)

    def test_font_license_is_copied_next_to_the_charset(self):
        self.make()
        self.assertTrue((self.dir / f"{FONT}.OFL.txt").is_file())

    def test_measures_agree_with_the_decoder(self):
        # maniac.engine.resources.charset.read_charset measures what make_charset and ScummC's
        # `char` write as the independent decoder reads it.
        ref_path = self.dir / "ref.char"
        subprocess.run([str(TOOLCHAIN / "bin" / "char"), "-ochar", str(ref_path),
                        "-font", str(font_path(FONT)), "-ch", str(8 * 64), "-hdpi", "72", "-vdpi", "72"],
                       check=True, capture_output=True)
        ours = make_charset(self.dir / "o.char", FONT, 8, style="outline")
        for path in (ref_path, ours):
            decoded, measured = read_charset(path), charsets.read_charset(path)
            self.assertEqual(measured.height, decoded.height)
            self.assertEqual(set(measured.glyphs), set(decoded.glyphs))
            space = decoded.glyphs[32]
            for code, g in decoded.glyphs.items():
                ch = decode(bytes([code]))
                if CODE_PAGE.get(ch) != code:
                    continue   # a byte game text never holds (`char` fills them)
                self.assertEqual(measured.width(ch), g.w)                    # drawn first
                self.assertEqual(measured.width(" " + ch), space.w + g.advance)
                self.assertEqual(measured.bottom(ch), g.y + g.h)

    def test_unknown_style_is_rejected(self):
        with self.assertRaises(ValueError):
            self.make(style="glow")

    def test_unknown_font_is_reported(self):
        with self.assertRaises(FileNotFoundError):
            font_path("no-such-font")


class MeasureTest(unittest.TestCase):
    def test_text_is_measured_as_the_engine_draws_it(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "m.char"
            # "A" 5 wide from the pen, "j" 3 wide drawn 1 left and 2 below
            # the others, a space 4 wide with nothing drawn.
            write_charset(path, {65: (0, 0, 5, [[1] * 5] * 7), 106: (-1, 2, 3, [[1] * 3] * 8),
                                 32: (0, 0, 4, [])}, 10, bpp=1)
            cs = charsets.read_charset(path)
        self.assertEqual(cs.height, 10)
        self.assertEqual(cs.width("A"), 5)
        self.assertEqual(cs.width("Aj A"), 5 + 2 + 4 + 5)    # each advances by x + width
        self.assertEqual(cs.width("jA"), 3 + 5)              # but the first, drawn at the pen
        self.assertEqual(cs.width("A?"), 5)                  # no glyph: nothing drawn, no room taken
        self.assertEqual(cs.bottom("A"), 7)
        self.assertEqual(cs.bottom("Aj"), 10)
        self.assertEqual(cs.bottom(" "), 0)


if __name__ == "__main__":
    unittest.main()


class SheetTest(unittest.TestCase):
    """Charsets from a glyph sheet: glyphs drawn in a picture, one per cell."""

    # Two 4x5 cells side by side: an "I" one pixel wide, then an "L" three wide.
    CELLS = ["..#.....",
             "..#.#...",
             "..#.#...",
             "..#.#...",
             "..#.###."]

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)
        from PIL import Image
        img = Image.new("RGB", (8, 5), (20, 20, 40))
        for y, row in enumerate(self.CELLS):
            for x, c in enumerate(row):
                if c == "#":
                    img.putpixel((x, y), (230, 220, 190))
        self.sheet = self.dir / "sheet.png"
        img.save(self.sheet)

    def make(self, chars="IL", **kw):
        return charsets.read_charset(charsets.make_charset_from_sheet(self.dir / "s.char", self.sheet, chars,
                                                                      (4, 5), **kw))

    def test_a_proportional_font_keeps_each_glyphs_ink(self):
        cs = self.make(style="plain", line_gap=0)
        self.assertEqual(cs.height, 5)
        eye, ell = cs.glyphs[ord("I")], cs.glyphs[ord("L")]
        self.assertEqual((eye.width, eye.height, ell.height), (2, 5, 4))   # ink plus one pixel of spacing
        self.assertEqual(ell.y, 1)                                          # its top a row below the cell's
        self.assertEqual(cs.width("IL"), 2 + 4)

    def test_a_monospaced_font_moves_by_the_cell(self):
        cs = self.make(style="plain", monospace=True)
        self.assertEqual(cs.width("IL"), 2 + 4)                      # the first glyph's offset doesn't count
        self.assertEqual(cs.glyphs[ord("L")].x + cs.glyphs[ord("L")].width, 4)

    def test_an_outline_grows_the_glyphs_and_the_line(self):
        plain, outlined = self.make(style="plain", line_gap=0), self.make(style="outline", line_gap=0)
        self.assertEqual(outlined.height, plain.height + 2)
        self.assertEqual(outlined.glyphs[ord("I")].height, plain.glyphs[ord("I")].height + 2)

    def test_each_cell_is_at_its_characters_byte_in_the_code_page(self):
        cs = self.make("ò€", style="plain", line_gap=0)
        self.assertEqual(sorted(cs.glyphs), [0x80, 0xF2])
        self.assertEqual(cs.width("ò€"), 2 + 4)
        self.assertEqual(cs.width("ò→€"), 2 + 4)                     # what the code page can't hold draws nothing

    def test_mistakes_in_a_sheet(self):
        with self.assertRaisesRegex(ValueError, "don't fit"):
            self.make("ILX")
        with self.assertRaisesRegex(ValueError, "not a character game text can hold"):
            self.make("IŁ")
        with self.assertRaisesRegex(ValueError, "drawn twice"):
            self.make("II")
        with self.assertRaisesRegex(ValueError, "has ink"):
            self.make(" L")
