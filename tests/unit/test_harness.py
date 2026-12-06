# SPDX-License-Identifier: GPL-3.0-or-later
"""Harness logic that doesn't need a running engine."""

import shlex
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from maniac.playtest import ExpectationFailed, Transcript, check_expect, field_value
from maniac.assets import Box, Palette, save_bmp, write_boxes
from maniac.bridge import BridgeError
from maniac.build import BuildError, build, charset_command, costume_warnings
from maniac.game import Game, translate
from maniac.session import TOOLCHAIN
from maniac.symbols import SymbolError, Symbols


SYMBOLS = Symbols([
    {"type": "room", "name": "Street", "id": 1},
    {"type": "room", "name": "Hall", "id": 2},
    {"type": "object", "name": "door", "id": 18, "room": "Street"},
    {"type": "object", "name": "door", "id": 30, "room": "Hall"},
    {"type": "object", "name": "bell", "id": 19, "room": "Street"},
    {"type": "actor", "name": "hero", "id": 1},
    {"type": "verb", "name": "LookAt", "id": 2},
    {"type": "bitvar", "name": "introDone", "id": 0},
    {"type": "var", "name": "coins", "id": 40},
    {"type": "script", "name": "main", "id": 1, "room": "Street"},
    {"type": "local_script", "name": "blink", "id": 200, "room": "Street"},
    {"type": "box", "name": "porch", "id": 2, "room": "Street"},
])


class FakeBridge:
    """Answers state() like the bridge would in room 1."""

    def __init__(self, objects=None, actors=None, verbs=None):
        self.objs = [{"id": i, "name": n} for i, n in (objects or {}).items()]
        self.actors = actors or []
        self.verbs = verbs or []
        self.sent = []

    def state(self):
        return {"room": 1, "objects": self.objs, "actors": self.actors, "verbs": self.verbs,
                "inventory": []}

    def command(self, line):
        self.sent.append(line)
        if line.startswith(("var ", "bitvar ")):
            return {"value": 1}
        if line == "scripts":
            return {"scripts": [{"number": 1}, {"number": 200}, {"number": 7}]}
        return {}


class ObjectNamesTest(unittest.TestCase):
    g = Game(FakeBridge({17: "cursor", 18: "the door", 19: "door bell", 20: "front window"}))

    def test_ids_pass_through(self):
        self.assertEqual(self.g.object_id("42"), 42)

    def test_exact_name_wins_over_substring(self):
        self.assertEqual(self.g.object_id("door"), 18)  # not "door bell"
        self.assertEqual(self.g.object_id("The Door"), 18)

    def test_unique_substring(self):
        self.assertEqual(self.g.object_id("window"), 20)

    def test_ambiguous_and_missing_names_are_errors(self):
        with self.assertRaisesRegex(BridgeError, "ambiguous"):
            Game(FakeBridge({1: "red key", 2: "blue key"})).object_id("key")
        with self.assertRaisesRegex(BridgeError, "no object called"):
            self.g.object_id("piano")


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


class GameNamesTest(unittest.TestCase):
    def setUp(self):
        self.b = FakeBridge({18: "the door", 19: "door bell"},
                            actors=[{"id": 1, "name": "you"}],
                            verbs=[{"id": 2, "name": "Look at"}, {"id": 3, "name": "Open"}])
        self.g = Game(self.b, SYMBOLS)

    def send(self, line):
        return translate(self.g, shlex.split(line))

    def test_symbols_of_the_current_room_win(self):
        self.assertEqual(self.send("click_object door"), ["click_object", "18"])
        self.assertEqual(self.send("click_object bell right"), ["click_object", "19", "right"])
        self.assertEqual(self.send("click_object hero"), ["click_object", "1"])

    def test_display_names_still_work(self):
        self.assertEqual(self.send('click_object "door bell"'), ["click_object", "19"])
        self.assertEqual(self.send('click_verb "Open"'), ["click_verb", "3"])

    def test_verbs_and_variables(self):
        self.assertEqual(self.send("click_verb LookAt"), ["click_verb", "2"])
        self.assertEqual(self.send("setvar coins 5"), ["setvar", "40", "5"])
        self.assertEqual(self.send("bitvar introDone"), ["bitvar", "0"])
        with self.assertRaisesRegex(BridgeError, "no var/array called 'gold'"):
            self.send("var gold")

    def test_replies_are_labelled(self):
        st = self.g.state()
        self.assertEqual(st["room_name"], "Street")
        self.assertEqual([o.get("symbol") for o in st["objects"]], ["door", "bell"])
        self.assertEqual(st["verbs"][0]["symbol"], "LookAt")
        scripts = self.g.command("scripts")["scripts"]
        self.assertEqual([s.get("symbol") for s in scripts], ["main", "blink", None])

    def test_pixel_replies_are_labelled(self):
        g = Game(self.b, Symbols(SYMBOLS.entries + [{"type": "actor", "name": "light", "id": 3}]))
        reply = g.label({"layer": "object", "object": 18, "tinted_by": [3, 9]})
        self.assertEqual(reply["object_symbol"], "door")
        self.assertEqual(reply["tinted_by_symbols"], ["light", "9"])

    def test_expectations_take_names(self):
        self.assertEqual(check_expect(self.g, ["room", "Street"], [], []), "room Street")
        self.assertEqual(check_expect(self.g, ["bitvar", "introDone", "1"], [], []), "bitvar introDone == 1")
        self.assertIn("bitvar 0", self.b.sent)


class ActorBridge(FakeBridge):
    def __init__(self):
        super().__init__(actors=[
            {"id": 1, "name": "you", "in_room": True, "walkbox": 2, "zplane": 1,
             "drawn": {"rect": [10, 20, 8, 30], "hidden": 12, "limbs": [[15, 2]]}},
            {"id": 2, "name": "host", "in_room": True, "walkbox": 0, "zplane": 0},
        ])


class ExpectActorTest(unittest.TestCase):
    g = Game(ActorBridge(), SYMBOLS)

    def expect(self, line):
        return check_expect(self.g, line.split(), [], [])

    def test_by_name_symbol_or_id(self):
        self.assertEqual(self.expect("actor you zplane 1"), "actor you zplane == 1 (1)")
        self.expect("actor hero zplane 1")
        self.expect("actor 2 walkbox 0")
        self.expect("actor You in_room true")  # names and booleans ignore case
        self.expect("actor hero walkbox_name porch")  # named walkboxes

    def test_mismatch_and_unknown_names_fail(self):
        with self.assertRaisesRegex(ExpectationFailed, "got 1"):
            self.expect("actor you zplane 0")
        with self.assertRaisesRegex(ExpectationFailed, "no actor called 'ghost'"):
            self.expect("actor ghost zplane 0")
        with self.assertRaisesRegex(ExpectationFailed, "no field 'depth'"):
            self.expect("actor you depth 1")


class FieldChecksTest(unittest.TestCase):
    g = Game(ActorBridge(), SYMBOLS)

    def expect(self, line):
        return check_expect(self.g, shlex.split(line), [], [])

    def test_dotted_paths_reach_inside(self):
        self.expect("actor hero drawn.rect.2 8")
        self.expect("actor hero drawn.limbs.0.1 2")
        self.assertEqual(field_value({"a": [1, {"b": 3}]}, "a.1.b"), 3)
        with self.assertRaisesRegex(ExpectationFailed, "no field 'drawn.depth'"):
            self.expect("actor hero drawn.depth 1")

    def test_comparisons(self):
        self.expect("actor hero drawn.hidden > 0")
        self.expect("actor hero drawn.hidden <= 12")
        self.expect("actor hero zplane != 0")
        self.expect("actor hero zplane == 1.0")  # numbers compare as numbers
        with self.assertRaisesRegex(ExpectationFailed, r"drawn.hidden < 5, got 12"):
            self.expect("actor hero drawn.hidden < 5")
        with self.assertRaisesRegex(ExpectationFailed, "needs numbers"):
            self.expect("actor hero name > 3")

    def test_pixel_and_text(self):
        class Screen(FakeBridge):
            def command(self, line):
                if line == "pixel 96 165":
                    return {"x": 96, "y": 165, "index": 44, "layer": "background"}
                return super().command(line)

            def state(self):
                return dict(super().state(), text={"pixels": 0, "rect": [0, 0, 0, 0]})
        g = Game(Screen(), SYMBOLS)
        check_expect(g, shlex.split("pixel 96 165 layer background"), [], [])
        check_expect(g, shlex.split("pixel 96 165 index 44"), [], [])
        check_expect(g, shlex.split("text pixels == 0"), [], [])
        with self.assertRaisesRegex(ExpectationFailed, "usage: expect pixel"):
            check_expect(g, shlex.split("pixel 96 layer"), [], [])


class WarningsTest(unittest.TestCase):
    class Events(FakeBridge):
        def __init__(self, events):
            super().__init__()
            self.pending = events

        def command(self, line):
            if line == "events":
                out, self.pending = self.pending, []
                return {"events": out}
            return super().command(line)

    def test_expected_and_unexpected_warnings(self):
        t = Transcript(Game(self.Events([
            {"type": "warning", "text": "Code for object 999 not in room 1"},
            {"type": "warning", "text": "Something else"},
            {"type": "talk", "text": "hello"},
        ])))
        t.line = 7
        self.assertEqual(t.expect(shlex.split('warned "object 999"')), "warned 'object 999'")
        self.assertEqual(t.unexpected_warnings(), ["line 7: Something else"])
        self.assertEqual(t.said, ["hello"])
        with self.assertRaisesRegex(ExpectationFailed, "didn't warn 'sound'"):
            t.expect(["warned", "sound"])


class ExpectVerbTest(unittest.TestCase):
    g = Game(FakeBridge({18: "the door"}, verbs=[
        {"id": 2, "name": "Look at", "mode": "visible"},
        {"id": 9, "name": "Look at the door  ", "mode": "visible"},  # a sentence line
    ]), SYMBOLS)

    def expect(self, line):
        return check_expect(self.g, shlex.split(line), [], [])

    def test_verbs_and_objects_by_symbol_text_or_id(self):
        self.expect('verb LookAt mode visible')
        self.expect('verb 9 name "look at the door"')  # trailing blanks and case ignored
        self.expect('object door id 18')
        with self.assertRaisesRegex(ExpectationFailed, "got Look at the door"):
            self.expect('verb 9 name "Open the door"')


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

    def test_costume_palette_over_the_shadow_colour(self):
        with tempfile.TemporaryDirectory() as d:
            scost = Path(d) / "c.scost"
            scost.write_text("palette([224-239]);\n")
            self.assertEqual(costume_warnings(scost), [])
            scost.write_text("palette([0-15]);\n")
            self.assertIn("room colour 13", costume_warnings(scost)[0])
            scost.write_text("palette([1, 5, 13, 20]);\n")
            self.assertEqual(len(costume_warnings(scost)), 1)
            scost.write_text("//palette([0-31]);\n/* palette([0-15]); */\npalette([144-175]);\n")
            self.assertEqual(costume_warnings(scost), [])  # comments don't count

    def test_missing_charset_explains_how_to_make_one(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(BuildError) as cm:
                charset_command("text", [Path(d)])
            self.assertIn("make_charset", str(cm.exception))


if __name__ == "__main__":
    unittest.main()
