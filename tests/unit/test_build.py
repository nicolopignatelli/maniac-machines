# SPDX-License-Identifier: GPL-3.0-or-later
"""maniac.build: compiling a game, and the errors it explains."""

import tempfile
import unittest
from pathlib import Path

from PIL import Image

from maniac.assets import Box, Palette, save_bmp, write_boxes
from maniac.build import BuildError, build, charset_command
from maniac.symbols import Symbols
from maniac.toolchain import TOOLCHAIN
from scumm_formats import read_index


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

    @unittest.skipUnless((TOOLCHAIN / "bin" / "scc").is_file(), "toolchain missing (run tools/bootstrap)")
    def test_build_writes_the_symbol_table(self):
        with tempfile.TemporaryDirectory() as d:
            game = Path(d)
            save_bmp(Image.new("P", (320, 200), 0), game / "bg.bmp", Palette())
            write_boxes(game / "floor.box", [Box.rect(0, 150, 100, 190, name="left"),
                                             Box.rect(100, 150, 200, 190, name="right")])
            (game / "game.scc").write_text(
                '// SPDX-License-Identifier: GPL-3.0-or-later\n'
                'verb Open;\n'
                'bit flagA, flagB;\n'
                'int counter;\n'
                'room Test {\n'
                '    image = "bg.bmp";\n'
                '    boxd = "floor.box";\n'
                '    object lamp { x = 0; y = 0; w = 8; h = 8; name = "the lamp"; }\n'
                '    local script blink() { flagB = 1; }\n'
                '    script main(int bootParam) { flagA = 1; counter = Open; }\n'
                '}\n')
            build(game, game / "out")
            syms = Symbols.load(game / "out")
            self.assertEqual(syms.lookup("room", "Test")["id"], 1)
            self.assertEqual(syms.lookup("object", "lamp")["room"], "Test")
            self.assertEqual(syms.lookup("local_script", "blink")["id"], 200)
            self.assertEqual(syms.lookup("script", "main")["id"], 1)
            # Bit variables by bit number, as the engine and the bridge count them.
            self.assertEqual(sorted(syms.id("bitvar", n) for n in ("flagA", "flagB")), [0, 1])
            self.assertGreater(syms.id("var", "counter"), 0)
            self.assertGreater(syms.id("verb", "Open"), 0)
            # Walkboxes as the engine numbers them: box 0 is its dummy box.
            self.assertEqual([syms.id("box", n) for n in ("left", "right")], [1, 2])

    @unittest.skipUnless((TOOLCHAIN / "bin" / "scc").is_file(), "toolchain missing (run tools/bootstrap)")
    def test_a_game_without_objects_or_verbs_declares_room_for_the_engine(self):
        # The engine indexes its object tables by actor numbers (actors are
        # objects), and its verb loops assume a slot after the unused slot 0;
        # too small counts overflowed its heap (patched in ScummC's sld).
        with tempfile.TemporaryDirectory() as d:
            game = Path(d)
            save_bmp(Image.new("P", (320, 200), 0), game / "bg.bmp", Palette())
            (game / "game.scc").write_text(
                '// SPDX-License-Identifier: GPL-3.0-or-later\n'
                'room Bare {\n'
                '    image = "bg.bmp";\n'
                '    script main(int bootParam) { }\n'
                '}\n')
            build(game, game / "out")
            counts = read_index(game / "out" / "scummc6.000")
            self.assertGreaterEqual(counts["global_objects"], 17)  # v6 has 13 actors; objects start at 17
            self.assertEqual(counts["dobj"], counts["global_objects"])
            self.assertGreaterEqual(counts["verbs"], 2)

    def test_missing_charset_explains_how_to_make_one(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(BuildError) as cm:
                charset_command("text", [Path(d)])
            self.assertIn("make_charset", str(cm.exception))


if __name__ == "__main__":
    unittest.main()
