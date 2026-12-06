# SPDX-License-Identifier: GPL-3.0-or-later
"""maniac.game: referring to things by name, labelling replies."""

import shlex
import unittest

from fakes import SYMBOLS, FakeBridge

from maniac.bridge import BridgeError
from maniac.game import Game, declare_idle, translate
from maniac.playtest import check_expect
from maniac.symbols import Symbols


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

    def test_expectations_take_names(self):
        self.assertEqual(check_expect(self.g, ["room", "Street"], [], []), "room Street")
        self.assertEqual(check_expect(self.g, ["bitvar", "introDone", "1"], [], []), "bitvar introDone == 1")
        self.assertIn("bitvar 0", self.b.sent)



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
