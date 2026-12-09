# SPDX-License-Identifier: GPL-3.0-or-later
"""maniac.engine.runtime.playtest: expectations, field checks, engine warnings, regions and
marks (in screen or room coordinates), list operators."""

import shlex
import unittest

from fakes import SYMBOLS, ActorBridge, FakeBridge

from maniac.engine.build.symbols import Symbols
from maniac.engine.runtime.bridge import BridgeError
from maniac.engine.runtime.game import Game
from maniac.engine.runtime.playtest import ExpectationFailed, Transcript, check_expect, field_value, strip_comment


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
        check_expect(g, shlex.split("game room_name Street"), [], [])
        check_expect(g, shlex.split("game room 1"), [], [])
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

    def test_said_and_not_said(self):
        t = Transcript(Game(self.Events([{"type": "talk", "text": "Ahoy there!"}])))
        self.assertEqual(t.expect(["said", "ahoy"]), "said 'ahoy'")
        self.assertEqual(t.expect(["not_said", "Welcome"]), "not_said 'welcome'")
        with self.assertRaisesRegex(ExpectationFailed, r"somebody said 'ahoy'; dialogue so far: \['Ahoy there!'\]"):
            t.expect(["not_said", "ahoy"])
        with self.assertRaisesRegex(ExpectationFailed, "nobody said 'welcome'"):
            t.expect(["said", "welcome"])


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



class CommentTest(unittest.TestCase):
    def test_hash_starts_a_comment_only_outside_quotes(self):
        self.assertEqual(strip_comment('expect said "Item #3"   # the third'), "expect said 'Item #3'")
        self.assertEqual(strip_comment("wait_idle 3000      # intro"), "wait_idle 3000")
        self.assertEqual(strip_comment("# a whole-line comment"), "")
        self.assertEqual(strip_comment("click_object door"), "click_object door")

    def test_an_unclosed_quote_is_an_error(self):
        with self.assertRaisesRegex(ExpectationFailed, "cannot read the line"):
            strip_comment('expect said "oops')


CLASSES = Symbols([
    {"type": "room", "name": "Street", "id": 1},
    {"type": "object", "name": "can", "id": 18, "room": "Street"},
    {"type": "class", "name": "ClassUntouchable", "id": 32},
])


class ScreenBridge(FakeBridge):
    """Answers `region` with a picture that changes when `step` runs."""

    def __init__(self):
        super().__init__(objects={18: "the can"})
        self.objs[0]["classes"] = [5, 32]
        self.frame = 0

    def command(self, line):
        self.sent.append(line)
        if line == "events":
            return {"events": []}
        if line == "step":
            self.frame += 1
            return {}
        if line.startswith("region "):
            return {"pixels": 100, "layers": {"background": 90, "actor": 10}, "actors": {"1": 10},
                    "brightness": {"mean": 40, "min": 0, "max": 200}, "digest": f"d{self.frame}"}
        if line.startswith("pixel "):
            return {"index": 7, "layer": "background"}
        return super().command(line)


class ClassNamesTest(unittest.TestCase):
    def test_classes_are_named_by_their_symbol_else_their_number(self):
        g = Game(ScreenBridge(), CLASSES)
        self.assertEqual(g.state()["objects"][0]["class_names"], ["5", "ClassUntouchable"])

    def test_has_and_lacks(self):
        g = Game(ScreenBridge(), CLASSES)
        self.assertIn("has ClassUntouchable",
                      check_expect(g, ["object", "can", "class_names", "has", "ClassUntouchable"], [], []))
        check_expect(g, ["object", "can", "classes", "has", "5"], [], [])
        check_expect(g, ["object", "can", "classes", "lacks", "1"], [], [])
        with self.assertRaisesRegex(ExpectationFailed, "expected"):
            check_expect(g, ["object", "can", "classes", "lacks", "32"], [], [])
        with self.assertRaisesRegex(ExpectationFailed, "needs a list"):
            check_expect(g, ["object", "can", "name", "has", "can"], [], [])


class RegionTest(unittest.TestCase):
    def test_fields_of_a_region(self):
        b = ScreenBridge()
        g = Game(b, CLASSES)
        self.assertIn("(10)", check_expect(g, ["region", "0", "0", "10", "10", "layers.actor", ">", "0"], [], []))
        self.assertEqual(b.sent[-1], "region 0 0 10 10")
        check_expect(g, ["region", "0", "0", "10", "10", "actors.1", "10"], [], [])
        with self.assertRaisesRegex(ExpectationFailed, "got 200"):
            check_expect(g, ["region", "0", "0", "10", "10", "brightness.max", "<", "8"], [], [])
        with self.assertRaisesRegex(ExpectationFailed, "usage"):
            check_expect(g, ["region", "0", "0", "brightness.max", "<", "8"], [], [])

    def test_room_coordinates(self):
        b = ScreenBridge()
        g = Game(b, CLASSES)
        check_expect(g, shlex.split("region 580 88 120 28 room layers.actor 10"), [], [])
        self.assertEqual(b.sent[-1], "region 580 88 120 28 room")
        check_expect(g, shlex.split("pixel 600 90 room layer background"), [], [])
        self.assertEqual(b.sent[-1], "pixel 600 90 room")
        t = Transcript(g)
        self.assertEqual(t.mark(["roses", "584", "84", "32", "8", "room"]), "mark roses (region 584 84 32 8 room)")
        t.expect(["unchanged", "roses"])
        self.assertEqual(b.sent[-1], "region 584 84 32 8 room")
        with self.assertRaisesRegex(ExpectationFailed, "usage: mark NAME X Y W H \\[room\\]"):
            t.mark(["sea", "0", "0", "8", "8", "screen"])

    def test_marked_regions_change_or_not(self):
        b = ScreenBridge()
        t = Transcript(Game(b, CLASSES))
        t.mark(["sky", "0", "0", "320", "40"])
        self.assertEqual(t.expect(["unchanged", "sky"]), "unchanged sky")
        with self.assertRaisesRegex(ExpectationFailed, "to change"):
            t.expect(["changed", "sky"])
        b.command("step")
        self.assertEqual(t.expect(["changed", "sky"]), "changed sky")
        with self.assertRaisesRegex(ExpectationFailed, "marks: sky"):
            t.expect(["changed", "sea"])
        with self.assertRaisesRegex(ExpectationFailed, "usage: mark"):
            t.mark(["sea", "0", "0"])


SOUNDS = Symbols([
    {"type": "room", "name": "Street", "id": 1},
    {"type": "sound", "name": "knock", "id": 1, "room": "Sounds"},
    {"type": "sound", "name": "theme", "id": 2, "room": "Sounds"},
])


class SoundBridge(FakeBridge):
    """The theme plays; the knock started, ended, and was stopped once."""

    def __init__(self):
        super().__init__()
        self.pending = [
            {"type": "sound", "frame": 5, "sound": 1, "kind": "effect", "action": "start"},
            {"type": "sound", "frame": 9, "sound": 1, "kind": "effect", "action": "end"},
            {"type": "sound", "frame": 12, "sound": 2, "kind": "music", "action": "start"},
        ]

    def state(self):
        return dict(super().state(), sounds=[{"id": 2, "kind": "music", "since": 12, "frames": 30, "plays": 1}])

    def command(self, line):
        self.sent.append(line)
        if line == "events":
            out, self.pending = self.pending, []
            return {"events": out}
        if line.startswith("audio"):
            frames = int(line.split()[1])
            return {"frames": frames, "peak": 0 if frames > 10 else 900, "rms": 120, "silent": frames > 10}
        return super().command(line)


class SoundTest(unittest.TestCase):
    def test_what_was_played(self):
        t = Transcript(Game(SoundBridge(), SOUNDS))
        self.assertEqual(t.expect(["played", "knock"]), "played knock (frame 5)")
        self.assertEqual(t.expect(["ended", "1"]), "ended 1 (frame 9)")
        t.expect(["played", "theme"])
        with self.assertRaisesRegex(ExpectationFailed, r"knock was not stopped; sound so far: knock start \(frame 5\)"):
            t.expect(["stopped", "knock"])
        with self.assertRaisesRegex(ExpectationFailed, "no sound called 'bell'"):
            t.expect(["played", "bell"])

    def test_what_plays_now(self):
        g = Game(SoundBridge(), SOUNDS)
        self.assertEqual(g.state()["sounds"][0]["symbol"], "theme")
        check_expect(g, ["playing", "theme"], [], [])
        check_expect(g, ["not_playing", "knock"], [], [])
        with self.assertRaisesRegex(ExpectationFailed, "expected knock to be playing; playing: theme"):
            check_expect(g, ["playing", "knock"], [], [])
        self.assertIn("(30)", check_expect(g, ["sound", "theme", "frames", ">=", "30"], [], []))
        check_expect(g, ["sound", "theme", "kind", "music"], [], [])
        with self.assertRaisesRegex(ExpectationFailed, "sound knock is not playing"):
            check_expect(g, ["sound", "knock", "frames", "1"], [], [])

    def test_what_was_heard(self):
        b = SoundBridge()
        g = Game(b, SOUNDS)
        check_expect(g, ["audio", "peak", ">", "0"], [], [])
        self.assertEqual(b.sent[-1], "audio 1")
        check_expect(g, ["audio", "30", "silent", "true"], [], [])
        self.assertEqual(b.sent[-1], "audio 30")
        with self.assertRaisesRegex(ExpectationFailed, "usage: expect audio"):
            check_expect(g, ["audio", "30"], [], [])


VOICES = Symbols(SOUNDS.entries + [
    {"type": "actor", "name": "gardener", "id": 2},
    {"type": "voice", "name": "voice_gardener_here_f17d", "id": 8, "room": "Story"},
])
LINES = [{"id": "gardener_here_f17d", "speaker": "gardener", "text": "Here.", "source": "recording"}]


class VoiceBridge(FakeBridge):
    """The gardener says "Here.", from a recording; it plays on."""

    def __init__(self, playing=True):
        super().__init__()
        self.playing = playing
        self.pending = [
            {"type": "talk", "frame": 40, "actor": 2, "actor_name": "the gardener", "text": "Here.", "voice": 8},
            {"type": "voice", "frame": 40, "voice": 8, "actor": 2, "action": "start"},
        ]

    def state(self):
        voice = {"voice": 8, "actor": 2, "since": 40, "frames": 3} if self.playing else None
        return dict(super().state(), voice=voice)

    def command(self, line):
        self.sent.append(line)
        if line == "events":
            out, self.pending = self.pending, []
            return {"events": out}
        return super().command(line)


class VoiceTest(unittest.TestCase):
    def test_what_was_voiced(self):
        t = Transcript(Game(VoiceBridge(), VOICES, LINES))
        self.assertEqual(t.expect(["voiced", "here."]), "voiced 'here.' (frame 40)")
        with self.assertRaisesRegex(ExpectationFailed, r"no voice said 'bye'; voices so far: \['gardener_here_f17d"):
            t.expect(["voiced", "Bye"])

    def test_the_voice_playing(self):
        g = Game(VoiceBridge(), VOICES, LINES)
        now = g.state()["voice"]
        self.assertEqual((now["line"], now["text"], now["source"], now["actor_symbol"]),
                         ("gardener_here_f17d", "Here.", "recording", "gardener"))
        check_expect(g, ["voice", "line", "gardener_here_f17d"], [], [])
        check_expect(g, ["voice", "frames", "<", "5"], [], [])
        with self.assertRaisesRegex(ExpectationFailed, "expected no voice, but gardener_here_f17d plays"):
            check_expect(g, ["voice", "none"], [], [])
        quiet = Game(VoiceBridge(playing=False), VOICES, LINES)
        check_expect(quiet, ["voice", "none"], [], [])
        with self.assertRaisesRegex(ExpectationFailed, "no voice is playing"):
            check_expect(quiet, ["voice", "line", "gardener_here_f17d"], [], [])

    def test_talk_events_name_their_line(self):
        events = Game(VoiceBridge(), VOICES, LINES).command("events")["events"]
        self.assertEqual(events[0]["line"], "gardener_here_f17d")
        self.assertNotIn("actor_symbol", events[0])          # a talk event names its actor already
        self.assertEqual(events[1]["actor_symbol"], "gardener")


CYCLES = Symbols(SYMBOLS.entries + [
    {"type": "cycle", "name": "water", "id": 1, "room": "Street"},
    {"type": "cycle", "name": "lamp", "id": 2, "room": "Street"},
    {"type": "cycle", "name": "water", "id": 1, "room": "Hall"},
])


class CycleBridge(FakeBridge):
    """Room 1, Street: water flows, the lamp is stopped."""

    def state(self):
        return dict(super().state(), cycles=[
            {"number": 1, "colors": [16, 19], "delay": 8, "running": True, "backward": False, "steps": 7},
            {"number": 2, "colors": [20, 22], "delay": 0, "running": False, "backward": True, "steps": 3}])


class CycleTest(unittest.TestCase):
    def test_cycles_by_their_scene_name(self):
        g = Game(CycleBridge(), CYCLES)
        self.assertEqual([c["symbol"] for c in g.state()["cycles"]], ["water", "lamp"])  # Street's, not Hall's
        check_expect(g, ["cycle", "water", "steps", "7"], [], [])
        check_expect(g, ["cycle", "water", "steps", ">=", "5"], [], [])
        check_expect(g, ["cycle", "2", "running", "false"], [], [])
        check_expect(g, ["cycle", "lamp", "colors.1", "22"], [], [])
        with self.assertRaisesRegex(ExpectationFailed, "expected cycle lamp running == true, got false"):
            check_expect(g, ["cycle", "lamp", "running", "true"], [], [])
        with self.assertRaisesRegex(ExpectationFailed, "no colour cycle 'fire' in this room; cycles: 1:water, 2:lamp"):
            check_expect(g, ["cycle", "fire", "steps", "1"], [], [])
        with self.assertRaisesRegex(ExpectationFailed, "usage: expect cycle REF FIELD"):
            check_expect(g, ["cycle", "water"], [], [])


class TransitionBridge(FakeBridge):
    """The last room left by a cut (no screen kept but its one step), entered by an iris."""

    def state(self):
        return dict(super().state(), transitions={
            "leave": None,
            "enter": {"phase": "enter", "effect": 1, "name": "iris", "frame": 12, "steps": 13}})

    def command(self, line):
        self.sent.append(line)
        if line.startswith(("pixel ", "region ")):
            if "during" in line and not line.endswith(" 4"):
                raise BridgeError("the last enter effect (iris, frame 12) has steps 1-13, not 40")
            return {"rgb": [0, 0, 0], "brightness": {"max": 0}}
        return super().command(line)


class TransitionTest(unittest.TestCase):
    def test_the_last_of_each_phase(self):
        g = Game(TransitionBridge(), SYMBOLS)
        check_expect(g, ["transition", "enter", "name", "iris"], [], [])
        check_expect(g, ["transition", "enter", "steps", ">", "10"], [], [])
        with self.assertRaisesRegex(ExpectationFailed, "no screen effect has taken away a room yet"):
            check_expect(g, ["transition", "leave", "name", "cut"], [], [])
        with self.assertRaisesRegex(ExpectationFailed, "the phase is leave or enter"):
            check_expect(g, ["transition", "out", "name", "cut"], [], [])

    def test_pixels_and_regions_during_a_step(self):
        b = TransitionBridge()
        g = Game(b, SYMBOLS)
        check_expect(g, ["pixel", "10", "20", "during", "enter", "4", "rgb", "[0, 0, 0]"], [], [])
        check_expect(g, ["region", "0", "0", "8", "8", "during", "enter", "4", "brightness.max", "0"], [], [])
        self.assertEqual(b.sent[-2:], ["pixel 10 20 during enter 4", "region 0 0 8 8 during enter 4"])
        with self.assertRaisesRegex(ExpectationFailed, "has steps 1-13, not 40"):
            check_expect(g, ["pixel", "10", "20", "during", "enter", "40", "rgb", "[0, 0, 0]"], [], [])
        with self.assertRaisesRegex(ExpectationFailed, r"usage: expect pixel X Y \[room \| during PHASE STEP\]"):
            check_expect(g, ["pixel", "10", "20", "during", "sideways", "4", "rgb", "[0, 0, 0]"], [], [])


if __name__ == "__main__":
    unittest.main()
