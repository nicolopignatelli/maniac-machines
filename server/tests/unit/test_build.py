# SPDX-License-Identifier: GPL-3.0-or-later
"""maniac.build.pipeline: compiling a game, and the errors it explains."""

import json
import struct
import tempfile
import unittest
import wave
from pathlib import Path

from PIL import Image

from maniac.base.symbols import Symbols
from maniac.base.toolchain import TOOLCHAIN
from maniac.build.pipeline import BuildError, add_states, build, charset_command, clean_out_dir, sound_command
from maniac.sdk import music, sound
from maniac.sdk.assets import Box, Palette, save_bmp, write_boxes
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

    @unittest.skipUnless((TOOLCHAIN / "bin" / "scc").is_file(), "toolchain missing (run tools/bootstrap)")
    def test_costumes_written_by_assets_py_are_compiled(self):
        with tempfile.TemporaryDirectory() as d:
            game = Path(d)
            save_bmp(Image.new("P", (320, 200), 0), game / "bg.bmp", Palette())
            (game / "assets.py").write_text(
                "# SPDX-License-Identifier: GPL-3.0-or-later\n"
                "import sys\nfrom pathlib import Path\nfrom PIL import Image\n"
                "from maniac.sdk.assets import save_bmp, write_still_costume\n"
                "OUT = Path(sys.argv[1])\n"
                "save_bmp(Image.new('P', (8, 8), 1), OUT / 'dot.bmp', [(0, 0, 0)] * 16, ncolors=16)\n"
                "save_bmp(Image.new('P', (8, 8), 2), OUT / 'dot_talk.bmp', [(0, 0, 0)] * 16, ncolors=16)\n"
                "write_still_costume(OUT / 'dot.scost', 'dot.bmp', (-4, -8), talk='dot_talk.bmp')\n")
            (game / "game.scc").write_text(
                '// SPDX-License-Identifier: GPL-3.0-or-later\n'
                'room R {\n    image = "bg.bmp";\n    cost dot = "dot.cost";\n'
                '    script main(int bootParam) { }\n}\n')
            res = build(game, game / "out")
            self.assertIn("cost dot", res.steps)
            self.assertTrue((game / "out" / "dot.cost").is_file())
            # A talking picture gives it the animations the engine plays as the actor talks.
            anims = (game / "out" / "dot_anim.sch").read_text()
            self.assertIn("dot_anim_talkStart", anims)
            self.assertIn("dot_anim_talkStop", anims)
            # The same costume written by hand too: which one is meant?
            (game / "dot.scost").write_text("palette([224-239]);\n")
            with self.assertRaisesRegex(BuildError, "dot.scost: in the game and also written by assets.py"):
                build(game, game / "out")

    @unittest.skipUnless((TOOLCHAIN / "bin" / "scc").is_file(), "toolchain missing (run tools/bootstrap)")
    def test_voices_go_into_the_sou_file(self):
        with tempfile.TemporaryDirectory() as d:
            game = Path(d)
            save_bmp(Image.new("P", (320, 200), 0), game / "bg.bmp", Palette())
            sound.save_voc(sound.tone(140, 0.1), game / "hi.voc")
            (game / "game.scc").write_text(
                '// SPDX-License-Identifier: GPL-3.0-or-later\n'
                'room R {\n    image = "bg.bmp";\n    voice hi = { "hi.voc", 20, 40 };\n'
                '    script main(int bootParam) { actorSay(1, "%V{hi}Hi."); }\n}\n')
            out = game / "out"
            build(game, out)
            # What Sound::startTalkSound reads where a string's voice code points:
            # VCTL, its size (big-endian), the mouth times, then the VOC file.
            sou = (out / "scummc6.sou").read_bytes()
            self.assertEqual(sou[:8], b"SOU \0\0\0\0")
            self.assertEqual(sou[8:20], b"VCTL" + struct.pack(">IHH", 12, 20, 40))
            self.assertTrue(sou[20:].startswith(b"Creative Voice File"))
            # The symbol table numbers a voice by where it starts in the SOU file.
            self.assertEqual(Symbols.load(out).lookup("voice", "hi")["id"], 8)
            # A rebuild without voices leaves no SOU file behind.
            (game / "game.scc").write_text(
                '// SPDX-License-Identifier: GPL-3.0-or-later\n'
                'room R {\n    image = "bg.bmp";\n    script main(int bootParam) { }\n}\n')
            build(game, out, clean=False)
            self.assertFalse((out / "scummc6.sou").exists())

    @unittest.skipUnless((TOOLCHAIN / "bin" / "scc").is_file(), "toolchain missing (run tools/bootstrap)")
    def test_colour_cycles_go_into_the_room(self):
        with tempfile.TemporaryDirectory() as d:
            game = Path(d)
            save_bmp(Image.new("P", (320, 200), 0), game / "bg.bmp", Palette())
            (game / "game.scc").write_text(
                '// SPDX-License-Identifier: GPL-3.0-or-later\n'
                'room R {\n    image = "bg.bmp";\n'
                '    cycle water @ 1 = { 8, 0, 16, 19 };\n    cycle lamp @ 2 = { 30, 2, 20, 22 };\n'
                '    script main(int bootParam) { }\n}\n'
                'room S {\n    image = "bg.bmp";\n    cycle fire @ 1 = { 4, 0, 30, 33 };\n}\n')
            out = game / "out"
            build(game, out)
            # What ScummEngine::initCycl reads: per cycle its number, 2 bytes
            # it skips, the frequency 16384 / delay and the flags (big-endian),
            # the first and last colour; 0 ends the list.
            data = (out / "scummc6.001").read_bytes()
            cycl = data.index(b"CYCL")
            size = struct.unpack_from(">I", data, cycl + 4)[0]
            entries = data[cycl + 8:cycl + size]
            self.assertEqual(entries[-1], 0)
            got = sorted(struct.unpack_from(">BHHHBB", entries, i) for i in range(0, len(entries) - 1, 9))
            self.assertEqual(got, [(1, 0, 16384 // 8, 0, 16, 19), (2, 0, 16384 // 30, 2, 20, 22)])
            # The symbol table names each room's cycles, numbered within the room.
            syms = Symbols.load(out)
            self.assertEqual(sorted((e["room"], e["id"], e["name"]) for e in syms.entries if e["type"] == "cycle"),
                             [("R", 1, "water"), ("R", 2, "lamp"), ("S", 1, "fire")])

    def test_story_states_join_the_symbol_table(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "symbols.json"
            door = {"type": "object", "name": "door", "id": 19, "room": "Street"}
            path.write_text(json.dumps({"version": 6, "symbols": [door]}))
            add_states(path, {("Street", "door"): {"closed": 0, "open": 1}, ("Hall", "gone"): {"x": 0}})
            syms = Symbols.load(tmp)
            self.assertEqual(syms.state(19, "open"), 1)
            self.assertEqual(syms.state_name(19, 0), "closed")
            self.assertIsNone(syms.state(19, "x"))

    def test_missing_charset_explains_how_to_make_one(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(BuildError) as cm:
                charset_command("text", [Path(d)])
            self.assertIn("make_charset", str(cm.exception))



class CleanOutDirTest(unittest.TestCase):
    def test_a_rebuild_keeps_the_saves(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            (out / "scummc6.000").write_bytes(b"old")
            (out / "rooms").mkdir()
            (out / "rooms" / "a.bmp").write_bytes(b"")
            (out / "saves" / "abc").mkdir(parents=True)
            (out / "saves" / "abc" / "maniac.s01").write_bytes(b"save")
            clean_out_dir(out)
            self.assertEqual(sorted(p.name for p in out.iterdir()), ["saves"])
            self.assertEqual((out / "saves" / "abc" / "maniac.s01").read_bytes(), b"save")


class SoundCommandTest(unittest.TestCase):
    def test_a_missing_sound_explains_how_to_make_one(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(BuildError) as cm:
                sound_command("knock", Path(d))
            self.assertIn("maniac.sdk.assets.sound", str(cm.exception))

    def test_a_shipped_wav_becomes_a_voc(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            with wave.open(str(out / "bell.wav"), "wb") as f:
                f.setnchannels(1)
                f.setsampwidth(2)
                f.setframerate(44100)
                f.writeframes(b"\x00\x10" * 882)
            cmd = sound_command("bell", out)
            self.assertEqual(cmd[1:3], ["-voc", str(out / "bell.voc")])
            info = sound.check_voc((out / "bell.voc").read_bytes())
            self.assertEqual((info.rate, info.samples), (22050, 441))

    def test_a_voc_the_engine_cannot_play_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            data = bytearray(sound.voc_bytes(sound.tone(100, 0.01)))
            data[26 + 5] = 4  # packed
            (out / "hiss.voc").write_bytes(bytes(data))
            with self.assertRaisesRegex(BuildError, "hiss.voc: packed"):
                sound_command("hiss", out)

    def test_music_is_prepared_for_imuse(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            song = music.Song()
            song.part(0).play("C4:4")
            song.save(out / "theme.mid")
            cmd = sound_command("theme", out)
            self.assertEqual(cmd[1:3], ["-midi", str(out / "theme.imuse.mid")])
            self.assertEqual((out / "theme.imuse.mid").read_bytes(), music.prepare(song.midi()).smf)
            sound.save_voc(sound.tone(100, 0.1), out / "theme.voc")
            with self.assertRaisesRegex(BuildError, "keep one"):
                sound_command("theme", out)


if __name__ == "__main__":
    unittest.main()
