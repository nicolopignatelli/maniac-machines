# SPDX-License-Identifier: GPL-3.0-or-later
"""maniac.scene: the scene contract between asset scripts and stories."""

import json
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from maniac.assets import Box, Palette, Scene, SceneError
from maniac.scene import load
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

    def test_load_rejects_other_formats(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "x.scene.json"
            p.write_text(json.dumps({"format": 99}))
            with self.assertRaisesRegex(SceneError, "rebuild"):
                load(p)


if __name__ == "__main__":
    unittest.main()
