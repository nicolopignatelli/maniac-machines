# SPDX-License-Identifier: GPL-3.0-or-later
"""maniac.stash.scene: the scene contract between asset scripts and stories."""

import json
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from maniac.engine.resources.assets import Box, Palette, Scale
from maniac.stash.scene import Scene, SceneError, load
from scumm_formats import read_indexed_bmp


def background(w=64, h=48):
    return Image.new("P", (w, h), 3)


class SceneTest(unittest.TestCase):
    def test_saves_images_and_a_scene_file(self):
        s = Scene("hall", background())
        mask = Image.new("L", (64, 48), 0)
        mask.paste(255, (8, 8, 16, 40))
        self.assertEqual(s.zplane(mask), 1)
        s.walkboxes([Box.rect(0, 30, 63, 47, mask=1)])
        s.area("door", (16, 8, 16, 24), hotspot=(24, 40), facing="north",
               pictures={"open": Image.new("P", (16, 24), 5)})
        s.area("rug", (33, 40, 10, 5), hotspot=(38, 44))
        s.point("arrive", (30, 40))
        cone = Image.new("P", (64, 48), 0)
        cone.paste(1, (20, 10, 30, 47))
        s.light("glow", cone, feet=(25, 47), scale=(300, 300, 300), colors=(40, 50))
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            path = s.save(out, Palette())
            self.assertEqual(path.name, "hall.scene.json")
            data = load(path)
            self.assertEqual(data["image"], "hall.bmp")
            self.assertEqual(data["size"], [64, 48])
            self.assertEqual(data["zplanes"], ["hall_z1.bmp"])
            self.assertEqual(data["boxes"], "hall.box")
            self.assertEqual(data["areas"]["door"], {"rect": [16, 8, 16, 24], "hotspot": [24, 40],
                                                     "facing": "north",
                                                     "pictures": {"open": "hall_door_open.bmp"}})
            self.assertEqual(data["areas"]["rug"]["pictures"], {})
            self.assertEqual(data["points"], {"arrive": [30, 40]})
            self.assertEqual(data["lights"]["glow"], {"costume": "hall_glow", "feet": [25, 47],
                                                      "scale": [300, 300, 300], "colors": [40, 50]})
            for f in ("hall.bmp", "hall_z1.bmp", "hall.box", "hall_door_open.bmp", "hall_glow.bmp", "hall_glow.scost"):
                self.assertTrue((out / f).is_file(), f)
            # The light's costume picture is cropped to where it falls, and
            # placed relative to the actor's feet.
            bmp = read_indexed_bmp(out / "hall_glow.bmp")
            self.assertEqual((bmp.width, bmp.height), (10, 37))
            self.assertEqual({v for row in bmp.pixels for v in row}, {1})
            self.assertIn("position = { -5, -37 }", (out / "hall_glow.scost").read_text())

    def test_pictures_need_the_engine_alignment(self):
        s = Scene("hall", background())
        with self.assertRaisesRegex(SceneError, "multiples of 8"):
            s.area("door", (12, 8, 16, 24), hotspot=(20, 40), pictures={"open": Image.new("P", (16, 24))})
        with self.assertRaisesRegex(SceneError, "picture 'open' is 8x8, the area 16x24"):
            s.area("door", (16, 8, 16, 24), hotspot=(20, 40), pictures={"open": Image.new("P", (8, 8))})

    def test_names_and_positions_are_checked(self):
        s = Scene("hall", background())
        s.point("arrive", (1, 1))
        with self.assertRaisesRegex(SceneError, "already used"):
            s.area("arrive", (0, 0, 8, 8), hotspot=(1, 1))
        with self.assertRaisesRegex(SceneError, "outside the room"):
            s.point("far", (64, 10))
        with self.assertRaisesRegex(SceneError, "identifier"):
            s.point("two words", (1, 1))
        with self.assertRaisesRegex(SceneError, "faces"):
            s.area("rug", (0, 0, 8, 8), hotspot=(1, 1), facing="up")
        with self.assertRaisesRegex(SceneError, "z-plane 2"):
            s.walkboxes([Box.rect(0, 0, 10, 10, mask=2)])

    def test_walkboxes_are_checked_for_smooth_scaling(self):
        s = Scene("hall", background())
        with self.assertRaisesRegex(SceneError, "scene hall: box #1: its Scale gives"):
            s.walkboxes([Box.rect(0, 0, 10, 40, scale=Scale(far=(0, 200), near=(20, 255)))])

    def test_colour_cycles(self):
        pal = Palette()
        water = pal.cycle("water", [(0, 0, 100), (0, 0, 150), (0, 0, 200)])
        self.assertEqual(water, (16, 18))
        self.assertEqual([pal["water0"], pal["water2"]], [16, 18])
        lamp = pal.cycle("lamp", [(255, 255, 0), (40, 40, 0)])
        s = Scene("hall", background())
        s.cycle("water", water, delay=8)
        s.cycle("lamp", lamp, delay=30, backward=True)
        with tempfile.TemporaryDirectory() as tmp:
            data = load(s.save(Path(tmp), pal))
        self.assertEqual(data["cycles"], {"water": {"colors": [16, 18], "delay": 8, "backward": False},
                                          "lamp": {"colors": [19, 20], "delay": 30, "backward": True}})
        self.assertEqual(list(data["cycles"]), ["water", "lamp"])   # their order numbers them

    def test_colour_cycles_are_checked(self):
        s = Scene("hall", background())
        s.cycle("water", (16, 19), delay=8)
        for kw, msg in ((dict(name="lamp", colors=(19, 22), delay=8), "overlap cycle water's \\(16-19\\)"),
                        (dict(name="lamp", colors=(30, 30), delay=8), "at least 2 palette entries"),
                        (dict(name="lamp", colors=(30, 31), delay=1), "steps at most once a frame"),
                        (dict(name="lamp", colors=(30, 31), delay=139), "can't be stored exactly .* 138, 140"),
                        (dict(name="water", colors=(30, 31), delay=8), "already used")):
            with self.subTest(kw=kw), self.assertRaisesRegex(SceneError, msg):
                s.cycle(**kw)
        for i in range(14):
            s.cycle(f"c{i}", (40 + 2 * i, 41 + 2 * i), delay=8)
        with self.assertRaisesRegex(SceneError, "at most 15 colour cycles"):
            s.cycle("one_more", (100, 101), delay=8)
        with tempfile.TemporaryDirectory() as tmp, self.assertRaisesRegex(SceneError, "go past the palette's 16"):
            s.save(Path(tmp), Palette())

    def test_a_palette_must_be_one_the_engine_loads(self):
        s = Scene("hall", Image.new("P", (320, 144), 3))
        colors = list(Palette().colors) + [(253, 252, 255)]
        with tempfile.TemporaryDirectory() as tmp, \
                self.assertRaisesRegex(SceneError, r"scene hall: palette entry 16 is \(253, 252, 255\)"):
            s.save(Path(tmp), colors)

    def test_a_light_must_not_fall_on_cycling_colours(self):
        pal = Palette()
        water = pal.cycle("water", [(0, 0, 100), (0, 0, 150)])
        lit = pal.shade("lit", range(16), (300, 300, 300))
        bg = background()
        bg.paste(water[0], (40, 30, 48, 34))            # water, to the right of the light
        cone = Image.new("P", (64, 48), 0)
        cone.paste(1, (0, 0, 32, 48))
        s = Scene("hall", bg)
        s.light("glow", cone, feet=(16, 47), scale=(300, 300, 300), colors=lit)
        s.cycle("water", water, delay=8)
        with tempfile.TemporaryDirectory() as tmp:
            s.save(Path(tmp), pal)                          # the light falls next to the water
            # An object's picture counts too, where the light falls on it.
            s.area("pool", (24, 8, 8, 8), hotspot=(28, 40), pictures={"full": Image.new("P", (8, 8), water[1])})
            with self.assertRaisesRegex(SceneError, r"light glow falls on colours of cycle water \(at \(24, 8\)\)"):
                s.save(Path(tmp), pal)
            del s.areas["pool"]
            s.cycles.clear()
            s.cycle("water", (lit[0], lit[0] + 1), delay=8)
            with self.assertRaisesRegex(SceneError, "overlap the colours light glow shades to"):
                s.save(Path(tmp), pal)

    def test_load_rejects_other_formats(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "x.scene.json"
            p.write_text(json.dumps({"format": 99}))
            with self.assertRaisesRegex(SceneError, "rebuild"):
                load(p)


if __name__ == "__main__":
    unittest.main()
