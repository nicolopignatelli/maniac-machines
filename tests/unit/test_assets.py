# SPDX-License-Identifier: GPL-3.0-or-later
"""maniac.assets: palettes, indexed BMPs and sprites."""

import struct
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from maniac.assets import EGA, Palette, check_size, paste, save_bmp, sprite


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
