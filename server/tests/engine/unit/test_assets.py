# SPDX-License-Identifier: GPL-3.0-or-later
"""maniac.engine.resources.assets: palettes, indexed BMPs, sprites, translucency, checks."""

import struct
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from maniac.engine.resources.assets import (
    EGA,
    Palette,
    check_costume,
    check_size,
    paste,
    save_bmp,
    save_zplane,
    shadow_table,
    sprite,
    write_defines,
)
from scumm_formats import read_indexed_bmp


class PaletteTest(unittest.TestCase):
    def test_starts_with_ega_and_appends(self):
        pal = Palette()
        self.assertEqual(pal.colors[:16], EGA)
        self.assertEqual(pal.add("sky", (1, 2, 3)), 16)
        self.assertEqual(pal["sky"], 16)

    def test_fixed_index_and_ramp(self):
        pal = Palette()
        self.assertEqual(pal.add("hero", (9, 9, 9), index=224), 224)
        ramp = pal.ramp("g", (0, 0, 0), (100, 100, 100), 3)
        self.assertEqual(ramp, [16, 17, 18])
        self.assertEqual(pal.colors[17], (50, 50, 50))

    def test_full_palette_is_rejected(self):
        with self.assertRaises(ValueError):
            Palette().add("x", (0, 0, 0), index=256)

    def test_colours_the_engine_keeps_are_rejected(self):
        # Past entry 15, the engine doesn't load a colour all of whose
        # channels are 252 or more.
        pal = Palette()
        self.assertEqual(pal.colors[15], (255, 255, 255))      # EGA white: loaded
        with self.assertRaisesRegex(ValueError, r"palette entry 16 is \(252, 255, 253\).*at most 251"):
            pal.add("snow", (252, 255, 253))
        pal.add("snow", (255, 255, 251))                       # one channel below is enough


class ShadeTest(unittest.TestCase):
    """Translucency: the colours a shadow-mode actor turns others into."""
    LIGHT = (330, 300, 220)

    def setUp(self):
        self.pal = Palette()
        self.pave = self.pal.add("pave", (88, 88, 98))
        self.pole = self.pal.add("pole", (34, 36, 42))
        self.skin = self.pal.add("skin", (236, 188, 150))

    def test_shade_adds_the_scaled_colours(self):
        first, last = self.pal.shade("lit", [self.pave, self.pole, self.skin, self.pave], self.LIGHT)
        self.assertEqual((first, last), (19, 21))  # one each; the repeated source adds nothing
        # 6-bit components (as the engine compares them) scaled by LIGHT/256,
        # clamped at the brightest: skin's red would be 76.
        self.assertEqual(self.pal.colors[19], (28 << 2, 25 << 2, 20 << 2))  # (22, 22, 24) scaled
        self.assertEqual(self.pal.colors[21], (63 << 2, 55 << 2, 31 << 2))
        self.assertEqual(self.pal["lit0"], 19)

    def test_a_shade_of_white_is_one_the_engine_loads(self):
        bright = (300, 300, 300)
        first, last = self.pal.shade("lit", [15], bright)              # EGA white, brighter
        self.assertEqual(self.pal.colors[first], (252, 252, 251))      # not (252, 252, 252)
        table = shadow_table(self.pal.colors, bright, first, last)
        self.assertEqual(table[15], first)

    def test_the_table_maps_each_source_to_its_shade(self):
        first, last = self.pal.shade("lit", [self.pave, self.pole, self.skin], self.LIGHT)
        table = shadow_table(self.pal.colors, self.LIGHT, first, last)
        self.assertEqual([table[i] for i in (self.pave, self.pole, self.skin)], [19, 20, 21])
        self.assertTrue(all(first <= t <= last for t in table))  # everything maps into the range

    def test_matching_follows_the_engine(self):
        # Sum of absolute 6-bit differences; the first of equal matches wins.
        colors = [(0, 0, 0), (40, 40, 40), (48, 48, 48), (48, 48, 48)]
        table = shadow_table(colors, (256, 256, 256), 1, 3)
        self.assertEqual(table[:4], [1, 1, 2, 2])
        self.assertEqual(len(table), 256)


class CostumeCheckTest(unittest.TestCase):
    def test_costume_palette_over_the_shadow_colour(self):
        with tempfile.TemporaryDirectory() as d:
            scost = Path(d) / "c.scost"
            scost.write_text("palette([224-239]);\n")
            self.assertEqual(check_costume(scost), [])
            scost.write_text("palette([0-15]);\n")
            self.assertIn("room colour 13", check_costume(scost)[0])
            scost.write_text("palette([1, 5, 13, 20]);\n")
            self.assertEqual(len(check_costume(scost)), 1)
            scost.write_text("//palette([0-31]);\n/* palette([0-15]); */\npalette([144-175]);\n")
            self.assertEqual(check_costume(scost), [])  # comments don't count



class DefinesTest(unittest.TestCase):
    def test_header_for_scripts(self):
        with tempfile.TemporaryDirectory() as d:
            path = write_defines(Path(d) / "light.sch", {"LIGHT_FIRST": 60, "LIGHT_LAST": 82}, "the light")
            text = path.read_text()
            self.assertIn("#define LIGHT_FIRST 60\n#define LIGHT_LAST 82\n", text)
            self.assertIn("SPDX-License-Identifier: GPL-3.0-or-later", text)
            with self.assertRaises(ValueError):
                write_defines(Path(d) / "bad.sch", {"2BAD": 1})


class BmpTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)

    def test_palette_size_and_pixels(self):
        img = Image.new("P", (8, 8), 0)
        img.putpixel((3, 4), 9)
        path = save_bmp(img, self.dir / "c.bmp", [(0, 0, 0)] * 16, ncolors=16)
        header = path.read_bytes()
        bpp, = struct.unpack_from("<H", header, 28)
        colors_used, = struct.unpack_from("<I", header, 46)
        self.assertEqual((bpp, colors_used), (8, 16))  # ScummC reads ncol from here
        back = Image.open(path)
        self.assertEqual(back.getpixel((3, 4)), 9)

    def test_needs_an_indexed_image(self):
        with self.assertRaises(ValueError):
            save_bmp(Image.new("RGB", (8, 8)), self.dir / "x.bmp", Palette())

    def test_sizes_must_be_multiples_of_8(self):
        check_size(Image.new("P", (320, 200)), "ok")
        with self.assertRaises(ValueError):
            check_size(Image.new("P", (30, 16)), "bad")


class ZplaneTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)

    def test_two_colours_and_raw_indices(self):
        mask = Image.new("P", (16, 8), 0)
        mask.putpalette([255, 255, 255] * 256)  # index 0 is white: only indices count
        mask.putpixel((3, 2), 40)
        bmp = read_indexed_bmp(save_zplane(mask, self.dir / "z.bmp"))
        self.assertEqual(bmp.ncolors, 2)  # ScummC warns about anything else
        self.assertEqual(bmp.pixels[2][3], 1)
        self.assertEqual(sum(map(sum, bmp.pixels)), 1)

    def test_bilevel_images(self):
        mask = Image.new("1", (8, 8), 0)
        mask.putpixel((7, 7), 1)
        bmp = read_indexed_bmp(save_zplane(mask, self.dir / "z.bmp"))
        self.assertEqual(bmp.pixels[7][7], 1)

    def test_needs_a_mask_image_in_multiples_of_8(self):
        with self.assertRaises(ValueError):
            save_zplane(Image.new("RGB", (8, 8)), self.dir / "z.bmp")
        with self.assertRaises(ValueError):
            save_zplane(Image.new("P", (12, 8)), self.dir / "z.bmp")


class SpriteTest(unittest.TestCase):
    def test_ascii_art_with_outline(self):
        img = sprite(["AB"], {"A": 5, "B": 6}, outline=1)
        self.assertEqual(img.size, (4, 3))
        self.assertEqual([img.getpixel((x, 1)) for x in range(4)], [1, 5, 6, 1])
        self.assertEqual(img.getpixel((0, 0)), 0)  # corners stay transparent

    def test_paste_keeps_index_0_transparent(self):
        dst = Image.new("P", (3, 1), 7)
        paste(dst, sprite(["A.A"], {"A": 2}), (0, 0))
        self.assertEqual([dst.getpixel((x, 0)) for x in range(3)], [2, 7, 2])


if __name__ == "__main__":
    unittest.main()
