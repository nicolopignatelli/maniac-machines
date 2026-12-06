# SPDX-License-Identifier: GPL-3.0-or-later
"""Harness logic that doesn't need a running engine."""

import tempfile
import unittest
from pathlib import Path

from PIL import Image

from maniac.__main__ import ExpectationFailed, check_expect, resolve_object
from maniac.assets import Palette, save_bmp
from maniac.bridge import BridgeError
from maniac.build import BuildError, build, charset_command
from maniac.session import TOOLCHAIN


class FakeBridge:
    def __init__(self, names):
        self.objs = [{"id": i, "name": n} for i, n in names.items()]

    def state(self):
        return {"objects": self.objs}


class ResolveObjectTest(unittest.TestCase):
    b = FakeBridge({17: "cursor", 18: "the door", 19: "door bell", 20: "front window"})

    def test_ids_pass_through(self):
        self.assertEqual(resolve_object(self.b, "42"), 42)

    def test_exact_name_wins_over_substring(self):
        self.assertEqual(resolve_object(self.b, "door"), 18)  # not "door bell"
        self.assertEqual(resolve_object(self.b, "The Door"), 18)

    def test_unique_substring(self):
        self.assertEqual(resolve_object(self.b, "window"), 20)

    def test_ambiguous_and_missing_names_are_errors(self):
        with self.assertRaisesRegex(BridgeError, "ambiguous"):
            resolve_object(FakeBridge({1: "red key", 2: "blue key"}), "key")
        with self.assertRaisesRegex(BridgeError, "no object named"):
            resolve_object(self.b, "piano")


class ActorBridge:
    def state(self):
        return {"actors": [
            {"id": 1, "name": "you", "in_room": True, "walkbox": 2, "zplane": 1},
            {"id": 2, "name": "host", "in_room": True, "walkbox": 0, "zplane": 0},
        ]}


class ExpectActorTest(unittest.TestCase):
    b = ActorBridge()

    def expect(self, line):
        return check_expect(self.b, line.split(), [], [])

    def test_by_name_or_id(self):
        self.assertEqual(self.expect("actor you zplane 1"), "actor you zplane == 1")
        self.expect("actor 2 walkbox 0")
        self.expect("actor You in_room true")  # names and booleans ignore case

    def test_mismatch_and_unknown_names_fail(self):
        with self.assertRaisesRegex(ExpectationFailed, "got 1"):
            self.expect("actor you zplane 0")
        with self.assertRaisesRegex(ExpectationFailed, "no actor 'ghost'"):
            self.expect("actor ghost zplane 0")
        with self.assertRaisesRegex(ExpectationFailed, "no field 'depth'"):
            self.expect("actor you depth 1")


class BuildErrorsTest(unittest.TestCase):
    def test_game_without_scripts(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(BuildError, "scan"):
                build(Path(d), Path(d) / "out")

    @unittest.skipUnless((TOOLCHAIN / "bin" / "scc").is_file(), "toolchain missing (run tools/bootstrap)")
    def test_zplane_of_the_wrong_size(self):
        # ScummC (patched) refuses it; unpatched, it encoded a garbled mask.
        with tempfile.TemporaryDirectory() as d:
            game = Path(d)
            save_bmp(Image.new("P", (320, 200), 0), game / "bg.bmp", Palette())
            save_bmp(Image.new("P", (320, 144), 0), game / "z1.bmp", [(0, 0, 0), (255, 255, 255)], ncolors=2)
            (game / "game.scc").write_text(
                '// SPDX-License-Identifier: GPL-3.0-or-later\n'
                'room Test {\n'
                '    image = "bg.bmp";\n'
                '    zplane = { "z1.bmp" };\n'
                '    script main(int bootParam) { }\n'
                '}\n')
            with self.assertRaises(BuildError) as cm:
                build(game, game / "out")
            self.assertIn("Z-plane 1 is 320x144 but the room image is 320x200", cm.exception.output)

    def test_missing_charset_explains_how_to_make_one(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(BuildError) as cm:
                charset_command("text", [Path(d)])
            self.assertIn("make_charset", str(cm.exception))


if __name__ == "__main__":
    unittest.main()
