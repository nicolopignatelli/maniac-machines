# SPDX-License-Identifier: GPL-3.0-or-later
"""maniac.runtime.game: referring to things by name, labelling replies."""

import shlex
import unittest

from fakes import SYMBOLS, FakeBridge

from maniac.base.symbols import Symbols
from maniac.runtime.bridge import BridgeError
from maniac.runtime.game import Game, declare_idle, translate
from maniac.runtime.playtest import ExpectationFailed, check_expect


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

    def test_the_actor_the_camera_follows_is_named(self):
        reply = self.g.label({"room": 1, "camera": {"x": 160, "mode": "follow", "follows": 1}})
        self.assertEqual(reply["camera"]["follows_symbol"], "hero")
        self.assertNotIn("follows_symbol", self.g.label({"camera": {"follows": 0}})["camera"])

    def test_expectations_take_names(self):
        self.assertEqual(check_expect(self.g, ["room", "Street"], [], []), "room Street")
        self.assertEqual(check_expect(self.g, ["bitvar", "introDone", "1"], [], []), "bitvar introDone == 1")
        self.assertIn("bitvar 0", self.b.sent)


class SharedNamesTest(unittest.TestCase):
    """An item lying in a room and the same item carried share a name; the
    one the player can reach is meant."""
    SYMBOLS = Symbols(SYMBOLS.entries + [
        {"type": "object", "name": "key", "id": 21, "room": "Street"},
        {"type": "object", "name": "key", "id": 40, "room": "Items"},
    ])

    def test_the_key_on_the_floor_until_it_is_picked_up(self):
        lying = Game(FakeBridge({21: "the key"}), self.SYMBOLS)
        self.assertEqual(lying.object_id("key"), 21)
        carried = Game(FakeBridge({21: "the key"}, inventory={40: "the key"}, untouchable={21}), self.SYMBOLS)
        self.assertEqual(carried.object_id("key"), 40)
        self.assertEqual(carried.object_id("Street::key"), 21)


class StateNamesTest(unittest.TestCase):
    """A story names object states; the build adds them to the symbol table."""
    SYMBOLS = Symbols(SYMBOLS.entries + [
        {"type": "state", "name": "closed", "id": 0, "object": 18, "room": "Street"},
        {"type": "state", "name": "open", "id": 1, "object": 18, "room": "Street"},
    ])

    def test_states_by_name(self):
        b = FakeBridge({18: "the door"})
        b.objs[0]["state"] = 1
        g = Game(b, self.SYMBOLS)
        self.assertEqual(g.state()["objects"][0]["state_name"], "open")
        self.assertEqual(check_expect(g, ["state", "door", "open"], [], []), "state door == open")
        check_expect(g, ["state", "door", "1"], [], [])
        with self.assertRaisesRegex(ExpectationFailed, "got 1 \\(open\\)"):
            check_expect(g, ["state", "door", "closed"], [], [])
        with self.assertRaisesRegex(ExpectationFailed, "no state called 'ajar'"):
            check_expect(g, ["state", "door", "ajar"], [], [])


class DialogueLinesTest(unittest.TestCase):
    def setUp(self):
        self.g = Game(FakeBridge(verbs=[
            {"id": 64, "name": "Who are you? ", "mode": "visible"},
            {"id": 65, "name": "Bye.", "mode": "hidden"},       # an old line, put away
        ]))

    def test_lines_on_offer(self):
        self.assertEqual([v["id"] for v in self.g.shown_verbs("who are you?")], [64])
        self.assertEqual(self.g.shown_verbs("Bye."), [])
        self.assertEqual(check_expect(self.g, ["offered", "Who", "are", "you?"], [], []), "offered 'Who are you?'")
        check_expect(self.g, ["not_offered", "Bye."], [], [])
        with self.assertRaisesRegex(ExpectationFailed, "on screen: \\['Who are you\\? '\\]"):
            check_expect(self.g, ["offered", "Bye."], [], [])


class DeclareIdleTest(unittest.TestCase):
    def test_a_game_that_declares_awaiting_player_says_when_it_is_idle(self):
        syms = Symbols(SYMBOLS.entries + [{"type": "bitvar", "name": "awaitingPlayer", "id": 5}])
        b = FakeBridge()
        self.assertEqual(declare_idle(Game(b, syms)), "bitvar 5")
        self.assertIn("idle_source bitvar 5", b.sent)

    def test_otherwise_the_convention(self):
        b = FakeBridge()
        self.assertEqual(declare_idle(Game(b, SYMBOLS)), "convention")


if __name__ == "__main__":
    unittest.main()
