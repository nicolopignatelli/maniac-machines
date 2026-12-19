# SPDX-License-Identifier: GPL-3.0-or-later
"""maniac.sdk: names, verbs, and the default presentation configured."""

import unittest

from maniac.sdk.default import MAX_LINES, Colors, VerbGrid, VerbRow, constants, setup_script
from maniac.sdk.names import GameError, game_text, identifier, string
from maniac.sdk.verbs import ACTION_VERBS, PREP_VERBS, UI_VERBS, Verb

WALK, LOOK, USE = Verb("Walk to"), Verb("Look at"), Verb("Use", prep="with")


class NamesTest(unittest.TestCase):
    def test_identifiers_and_scummc_keywords(self):
        self.assertEqual(identifier("room", "Den", None), "Den")
        with self.assertRaisesRegex(GameError, "must be an identifier"):
            identifier("room", "the den", None)
        with self.assertRaisesRegex(GameError, "ScummC keeps for itself"):
            identifier("verb", "room", None, symbol=True)

    def test_game_text_is_what_the_code_page_holds(self):
        for good in ("Look at", 'say "hi"', "50%", "caffè", "5€ — ™", "a@b \\"):
            self.assertEqual(game_text("label", good, None), good)
        for bad in ("Łódź", "two\nlines", "→"):
            with self.assertRaises(GameError):
                game_text("label", bad, "story.py:3")
        with self.assertRaisesRegex(GameError, "^story.py:3: .*'Ł'"):
            game_text("label", "Łódź", "story.py:3")

    def test_a_scummc_string_escapes_what_scummc_reads_in_strings(self):
        self.assertEqual(string('say "hi" at 50% \\ ò'), '"say \\"hi\\" at 50%% \\\\ ò"')


class VerbsTest(unittest.TestCase):
    def test_a_verb_names_itself_from_its_label(self):
        self.assertEqual((LOOK.ident, LOOK.key), ("LookAt", "l"))
        self.assertEqual(Verb("Pull", key="y").key, "y")
        with self.assertRaisesRegex(GameError, "one character"):
            Verb("Pull", key="yy")

    def test_the_number_ranges_follow_the_engine(self):
        self.assertEqual((ACTION_VERBS.start, UI_VERBS.start, PREP_VERBS.start), (2, 40, 72))
        self.assertEqual(ACTION_VERBS.stop, UI_VERBS.start)
        self.assertEqual(UI_VERBS.stop, PREP_VERBS.start)


class DefaultUiTest(unittest.TestCase):
    def test_a_grid_leaves_144_rows_for_the_room(self):
        lay = VerbGrid([WALK, LOOK, USE]).layout(has_items=True)
        self.assertEqual(lay.view_height, 144)
        self.assertEqual(len(lay.slots), 4)
        self.assertTrue(all(144 <= y < 200 for _, y in lay.lines))

    def test_a_row_without_items_leaves_more(self):
        self.assertEqual(VerbRow([WALK, LOOK, USE]).layout(has_items=False).view_height, 176)
        with self.assertRaisesRegex(GameError, "3 verbs but 2 positions"):
            VerbRow([WALK, LOOK, USE], x=[0, 10]).layout(has_items=False)

    def test_constants_for_game_sch(self):
        lay = VerbGrid([LOOK, USE], colors=Colors(verb=3, right=9)).layout(has_items=True)
        self.assertEqual(constants(lay, [WALK, LOOK, USE]),
                         {"FIRST_BUTTON": 2, "INV_SLOTS": 4, "INV_COLUMNS": 2, "CHOICE_LINES": 4,
                          "VIEW_HEIGHT": 144, "VERB_COLOR": 3, "RIGHT_COLOR": 9})
        with_walk = VerbGrid([WALK, LOOK]).layout(has_items=False)
        self.assertEqual(constants(with_walk, [WALK, LOOK])["FIRST_BUTTON"], 1)

    def test_the_setup_script_places_every_verb(self):
        lay = VerbRow([LOOK, USE], x=[24, 128]).layout(has_items=True)
        lines = setup_script(lay, [WALK, LOOK, USE], {"with": "Prep0"})
        text = "\n".join(lines)
        self.assertEqual(lines[0], "    script setupInterface() {")
        self.assertEqual(lines[-1], "    }")
        self.assertIn('setCurrentVerb(LookAt);\n        initVerb();\n        setVerbName("Look at");\n'
                      f"        setVerbXY(24, {lay.buttons[0].y});", text)
        self.assertIn('setCurrentVerb(Prep0);\n        initVerb();\n        setVerbName("with");', text)
        self.assertEqual(text.count("setCurrentVerb(InvSlot0 + "), len(lay.slots))
        self.assertEqual(text.count("setCurrentVerb(Choice0 + "), min(len(lay.lines), MAX_LINES))
        self.assertIn('setVerbName("<");', text)    # a row's inventory arrows


if __name__ == "__main__":
    unittest.main()
