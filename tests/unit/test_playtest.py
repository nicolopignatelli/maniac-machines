# SPDX-License-Identifier: GPL-3.0-or-later
"""maniac.playtest: expectations, field checks, engine warnings."""

import shlex
import unittest

from fakes import SYMBOLS, ActorBridge, FakeBridge

from maniac.game import Game
from maniac.playtest import ExpectationFailed, Transcript, check_expect, field_value, strip_comment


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


if __name__ == "__main__":
    unittest.main()
