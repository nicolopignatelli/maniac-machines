# SPDX-License-Identifier: GPL-3.0-or-later
"""The solver (maniac.stash.solve): its model of a story, the search, dead ends,
what nothing reaches, and kinds of move. Stories here need no scenes: the
model only reads the story."""

import unittest
from pathlib import Path

from maniac.stash import solve
from maniac.stash.solve import Model, Move, Ref
from maniac.stash.story import (
    GIVE,
    LOOK_AT,
    OPEN,
    PICK_UP,
    TALK_TO,
    USE,
    WALK_TO,
    Game,
    Room,
    StoryError,
    VerbGrid,
    action,
    add,
    end_game,
    give,
    has,
    is_state,
    load,
    place,
    say,
    set_flag,
    set_state,
    take,
    talk,
    when,
)

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"   # the stash's


def game() -> tuple[Game, Room]:
    g = Game("Test", font="text", interface=VerbGrid())
    hero = g.actor("hero", "you", costume="hero")
    g.player = hero
    room = g.room("Hall", scene="hall")
    g.start(room, at="start")
    return g, room


def moves_to(sol: solve.Solution) -> list[str]:
    return [sol.model.describe(m) for m in sol.walkthrough or []]


class ModelTest(unittest.TestCase):
    def test_the_start_runs_the_first_rooms_entry(self):
        g, hall = game()
        seen = g.flag("seen")
        hall.on_enter(set_flag(seen))
        m = Model(g)
        s = m.start().state
        self.assertEqual(s.room, "Hall")
        self.assertEqual(s.flags, (True,))
        self.assertEqual(s.actors, ("Hall",))   # placed at the start point

    def test_moves_are_every_verb_on_what_can_be_pointed_at(self):
        g, hall = game()
        hall.object("lamp", "the lamp")
        m = Model(g)
        moves = m.moves(m.start().state)
        self.assertEqual({m.describe(x) for x in moves}, {f"{v.label} the lamp" for v in g.verbs})

    def test_a_carried_item_waits_for_a_second_thing_unless_it_has_its_own_handler(self):
        g, hall = game()
        door = hall.object("door", "the door")
        key = g.item("key", "the key", carried=True)
        key.on(USE, door, say("Click."))
        note = g.item("note", "the note", carried=True)
        note.on(USE, say("I read it again."))
        m = Model(g)
        said = {m.describe(x) for x in m.moves(m.start().state)}
        self.assertIn("Use the key with the door", said)
        self.assertIn("Use the key with the note", said)
        self.assertNotIn("Use the key", said)
        self.assertIn("Use the note", said)
        self.assertNotIn("Walk to the key", said)     # Walk to on an item is Use
        self.assertNotIn("Give the key with the key", said)

    def test_two_items_used_together_work_in_either_order(self):
        g, hall = game()
        can = g.item("can", "the can", carried=True)
        rag = g.item("rag", "the rag", carried=True)
        oily = g.flag("oily")
        can.on(USE, rag, set_flag(oily), end_game())
        m = Model(g)
        start = m.start().state
        pair = ("Use the can with the rag", "Use the rag with the can")
        either = [x for x in m.moves(start) if m.describe(x) in pair]
        self.assertEqual(len(either), 2)
        for move in either:
            self.assertEqual(m.step(start, move).state.flags, (True,), m.describe(move))
        sol = solve.solve(m)
        self.assertFalse(any("rag" in w for w in sol.unreachable), sol.unreachable)   # one handler, done either way

    def test_a_move_nothing_handles_gives_the_verbs_reply(self):
        g, hall = game()
        hall.object("lamp", "the lamp")
        m = Model(g)
        s = m.start().state
        out = m.step(s, Move(OPEN.ident, Ref("object", "lamp", "Hall")))
        self.assertEqual(out.said, [OPEN.reply])
        self.assertEqual(out.state, s)
        self.assertEqual(m.step(s, Move(WALK_TO.ident, Ref("object", "lamp", "Hall"))).said, [])

    def test_picking_up_an_item_lying_in_a_room(self):
        g, hall = game()
        coin = g.item("coin", "the coin")
        hall.item(coin)
        coin.on(PICK_UP, say("Lucky."))
        m = Model(g)
        s = m.start().state
        self.assertIn(Ref("object", "coin", "Hall"), m.pointable(s))
        out = m.step(s, Move(PICK_UP.ident, Ref("object", "coin", "Hall")))
        self.assertEqual(out.state.carried, frozenset({"coin"}))
        self.assertEqual(out.said, ["Lucky."])
        self.assertNotIn(Ref("object", "coin", "Hall"), m.pointable(out.state))
        self.assertIn(Ref("item", "coin"), m.pointable(out.state))

    def test_an_item_takes_itself_last_in_its_own_handler(self):
        g, hall = game()
        door = hall.object("door", "the door", states=["shut", "open"])
        key = g.item("key", "the key", carried=True)
        key.on(USE, door, take(key), when(has(key), set_state(door, "open")))
        m = Model(g)
        out = m.step(m.start().state, Move(USE.ident, Ref("item", "key"), Ref("object", "door", "Hall")))
        self.assertEqual(out.state.objects, ("open",))
        self.assertEqual(out.state.carried, frozenset())

    def test_exits_lead_to_their_room_and_run_its_entry(self):
        g, hall = game()
        yard = g.room("Yard", scene="yard")
        dog = g.actor("dog", "the dog", costume="dog")
        hall.exit("door", "the door", to=yard, at="in")
        yard.on_enter(place(dog, "kennel"))
        m = Model(g)
        out = m.step(m.start().state, Move(WALK_TO.ident, Ref("object", "door", "Hall")))
        self.assertEqual(out.state.room, "Yard")
        self.assertEqual(out.state.actors, ("Yard", "Yard"))
        self.assertIn(Ref("actor", "dog"), m.pointable(out.state))

    def test_actors_without_a_costume_cant_be_pointed_at(self):
        g, hall = game()
        ghost = g.actor("ghost", "the ghost")
        hall.on_enter(place(ghost, "corner"))
        m = Model(g)
        self.assertNotIn(Ref("actor", "ghost"), m.pointable(m.start().state))

    def test_a_dialogue_offers_its_lines_and_goes_on_after_it_ends(self):
        g, hall = game()
        cook = g.actor("cook", "the cook", costume="cook")
        hall.on_enter(place(cook, "stove"))
        fed = g.flag("fed")
        chat = g.dialogue("chat")
        n = chat.node("hi")
        n.option("Hungry.", set_flag(fed))
        n.option("Once only.", once=True)
        n.option("Fed?", when=fed)
        n.option("Bye.", end=True)
        cook.on(TALK_TO, talk(chat), when(fed, say("Full now.")))
        m = Model(g)
        s = m.step(m.start().state, Move(TALK_TO.ident, Ref("actor", "cook"))).state
        self.assertIsNotNone(s.talk)
        self.assertEqual([o.text for o in m.offers(s)], ["Hungry.", "Once only.", "Bye."])
        s = m.step(s, Move(line=("chat", 2))).state
        s = m.step(s, Move(line=("chat", 1))).state
        self.assertEqual([o.text for o in m.offers(s)], ["Hungry.", "Fed?", "Bye."])
        out = m.step(s, Move(line=("chat", 4)))
        self.assertIsNone(out.state.talk)
        self.assertEqual(out.said, ["Bye.", "Full now."])

    def test_a_dialogue_offering_nothing_ends_at_once(self):
        g, hall = game()
        never = g.flag("never")
        chat = g.dialogue("chat")
        chat.node("hi").option("Psst.", when=never, end=True)
        done = g.flag("done")
        hall.on_enter(talk(chat), set_flag(done))
        s = Model(g).start().state
        self.assertIsNone(s.talk)
        self.assertEqual(s.flags[1], True)

    def test_a_custom_action_runs_its_effect(self):
        g, hall = game()
        rings = g.counter("rings")

        @action(changes=[rings], effect=lambda n: add(rings, n))
        def ring(n):
            return f"rings += {n};"
        bell = hall.object("bell", "the bell")
        bell.on(USE, ring(2), when(rings.at_least(4), end_game()))
        m = Model(g)
        out = m.step(m.start().state, Move(USE.ident, Ref("object", "bell", "Hall")))
        self.assertEqual(out.state.counters, (2,))
        self.assertTrue(out.custom)
        self.assertEqual(moves_to(solve.solve(m)), ["Use the bell", "Use the bell"])


class EffectTest(unittest.TestCase):
    def test_an_effect_changes_only_what_the_action_declares(self):
        g, _ = game()
        a, b = g.flag("a"), g.flag("b")
        with self.assertRaisesRegex(StoryError, "changes b, which its changes= doesn't list"):
            action(changes=[a], effect=[set_flag(b)])(lambda: "")()

    def test_an_effect_only_changes_state(self):
        g, _ = game()
        a = g.flag("a")
        with self.assertRaisesRegex(StoryError, "not Say"):
            action(changes=[a], effect=[say("Hi.")])(lambda: "")()

    def test_a_custom_action_changing_what_a_condition_reads_needs_an_effect(self):
        g, hall = game()
        lit = g.flag("lit")

        @action(changes=[lit])
        def light():
            return "lit = 1;"
        hall.object("lamp", "the lamp").on(USE, light(), when(lit, end_game()))
        errors, _ = solve.check(g)
        self.assertEqual(len(errors), 1)
        self.assertIn("action light changes lit, which a condition of the story reads", errors[0])

    def test_what_no_condition_reads_may_change_unseen(self):
        g, hall = game()
        count = g.counter("count")

        @action(changes=[count])
        def tick():
            return "count += 1;"
        hall.object("clock", "the clock").on(USE, tick(), end_game())
        m = Model(g)
        out = m.step(m.start().state, Move(USE.ident, Ref("object", "clock", "Hall")))
        self.assertEqual(out.state.counters, (None,))   # unknown: not compared with the engine
        self.assertEqual(solve.check(g), ([], []))


class SearchTest(unittest.TestCase):
    def test_the_walkthrough_is_the_fewest_moves_to_the_end(self):
        g, hall = game()
        box = hall.object("box", "the box", states=["shut", "open"])
        key = g.item("key", "the key")
        box.on(OPEN, set_state(box, "open"), give(key))
        door = hall.object("door", "the door")
        key.on(USE, door, end_game())
        sol = solve.solve(Model(g))
        self.assertEqual(moves_to(sol), ["Open the box", "Use the key with the door"])
        self.assertEqual(sol.errors(), [])
        self.assertIn("click_verb Open", sol.playtest())

    def test_a_dead_end_is_the_move_that_loses_the_game(self):
        g, hall = game()
        troll = g.actor("troll", "the troll", costume="troll")
        hall.on_enter(place(troll, "bridge"))
        key = g.item("key", "the key", carried=True)
        door = hall.object("door", "the door")
        key.on(USE, door, end_game())
        key.on(GIVE, troll, take(key), say("Mine now.", by=troll))
        sol = solve.solve(Model(g))
        self.assertEqual(len(sol.dead_ends), 1)
        self.assertEqual([sol.model.describe(x) for x in sol.dead_ends[0].path], ["Give the key to the troll"])
        self.assertIn('dead end: after the start, "Give the key to the troll" leaves the game impossible',
                      sol.errors()[0])

    def test_a_game_that_cant_end(self):
        g, hall = game()
        never = g.flag("never")
        hall.object("door", "the door").on(USE, when(never, end_game()))
        errors, _ = solve.check(g)
        self.assertEqual(len(errors), 1)
        self.assertIn("the game can't be finished", errors[0])

    def test_a_story_without_an_end_has_nothing_to_finish(self):
        g, hall = game()
        hall.object("lamp", "the lamp", look="A lamp.")
        sol = solve.solve(Model(g))
        self.assertIsNone(sol.walkthrough)
        self.assertEqual(sol.errors(), [])
        self.assertIn("no ending", sol.report())

    def test_what_nothing_reaches(self):
        g, hall = game()
        attic = g.room("Attic", scene="attic")
        never = g.flag("never")
        gem = g.item("gem", "the gem")
        hall.object("ladder", "the ladder").on(USE, when(never, give(gem)))
        attic.object("trunk", "the trunk", look="Dusty.")
        chat = g.dialogue("chat")
        chat.node("hi").option("Secret.", when=never, end=True)
        chat.nodes[0].option("Bye.", end=True)
        hall.object("bell", "the bell").on(USE, talk(chat))
        warnings = solve.solve(Model(g)).unreachable
        self.assertTrue(any(w.startswith("room Attic") for w in warnings), warnings)
        self.assertTrue(any(w.startswith("item gem") for w in warnings), warnings)
        self.assertTrue(any("'Secret.'" in w for w in warnings), warnings)
        self.assertTrue(any(w.startswith("'Look at trunk'") for w in warnings), warnings)
        self.assertFalse(any("ladder" in w for w in warnings), warnings)

    def test_a_counter_that_only_grows_stops_counting_past_its_conditions(self):
        g, hall = game()
        knocks = g.counter("knocks")
        hall.object("door", "the door").on(USE, add(knocks), when(knocks.equals(3), say("Who's there?")))
        sol = solve.solve(Model(g))
        self.assertEqual(len(sol.nodes), 5)     # 0, 1, 2, 3, and 4 or more

    def test_a_counter_going_both_ways_without_end_is_refused(self):
        g, hall = game()
        level = g.counter("level")
        hall.object("up", "up").on(USE, add(level))
        hall.object("down", "down").on(USE, add(level, -1), when(level.equals(0), say("Floor.")))
        with self.assertRaisesRegex(StoryError, "more than 50 states"):
            solve.solve(Model(g), max_states=50)

    def test_states_differing_in_what_nothing_reads_are_one(self):
        g, hall = game()
        door = hall.object("door", "the door", states=["shut", "open"])
        door.on(OPEN, set_state(door, "open"))
        door.on(USE, set_state(door, "shut"))
        sol = solve.solve(Model(g))
        self.assertEqual(len(sol.nodes), 1)      # no condition reads the door

    def test_moves_reading_alike_are_one_kind(self):
        g, hall = game()
        lamp = hall.object("lamp", "the lamp", states=["off", "on"])
        lamp.on(USE, set_state(lamp, "on"))
        lamp.on(LOOK_AT, when(is_state(lamp, "on"), say("Bright."), otherwise=say("Dark.")))
        hall.object("rug", "the rug", look="Red.")
        sol = solve.solve(Model(g))
        self.assertEqual(len(sol.nodes), 2)
        kinds = [m for _, m in sol.classes.values()]
        look_lamp = [m for m in kinds if sol.model.describe(m) == "Look at the lamp"]
        look_rug = [m for m in kinds if sol.model.describe(m) == "Look at the rug"]
        self.assertEqual(len(look_lamp), 2)      # it reads the lamp: one per state
        self.assertEqual(len(look_rug), 1)       # it reads nothing


class FixtureTest(unittest.TestCase):
    def test_the_solvability_fixture_plays_the_solvers_walkthrough(self):
        story = FIXTURES / "solvability"
        sol = solve.solve(Model(load(story / "story.py")))
        header = "# SPDX-License-Identifier: GPL-3.0-or-later\n"
        self.assertEqual((story / "playtest.txt").read_text(), header + sol.playtest())

    def test_every_story_fixture_can_be_finished_without_dead_ends(self):
        for story in sorted(FIXTURES.glob("*/story.py")):
            with self.subTest(story.parent.name):
                errors, warnings = solve.check(load(story))
                self.assertEqual(errors, [])
                self.assertEqual(warnings, [])


if __name__ == "__main__":
    unittest.main()
