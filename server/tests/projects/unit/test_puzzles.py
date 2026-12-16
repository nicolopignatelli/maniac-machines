# SPDX-License-Identifier: GPL-3.0-or-later
"""A project's puzzles, chapter by chapter: what their charts refer to,
every order they can be played in, and their map over the story
(maniac.projects.puzzles)."""

import unittest

from maniac.projects import puzzles

THINGS = {"items": {"key", "oil"}, "places": {"jetty", "tower"}, "characters": {"bo"}, "rooms": {"pier", "stairs"},
          "facts": {"read", "learned", "happened", "trusting"} | {f"f{i}" for i in range(16)}}
KINDS = {"learned": "knowledge", "happened": "event", "trusting": "mind"}


def puzzle(id, needs=None, gives=None, takes=None):
    return {"id": id, "name": id.upper(), **{k: v for k, v in (("needs", needs), ("gives", gives),
                                                               ("takes", takes)) if v}}


def analyse(charts, chapters=None):
    return puzzles.analyse(charts, list(charts) if chapters is None else chapters, THINGS, KINDS)


def check(charts, chapters=None):
    return analyse(charts, chapters)[0]


class ReferencesTest(unittest.TestCase):
    def test_a_chart_is_a_chapters(self):
        self.assertEqual(check({"x": {}}, chapters=["the-dark"]),
                         {"x": "puzzles/x.json: there is no chapter 'x' (chapters.json) for it to be the puzzles of"})
        self.assertEqual(check({"x": {}}, chapters=None), {})

    def test_its_puzzles_one_per_id_its_goal_one_of_them(self):
        self.assertEqual(check({"c": {"puzzles": [puzzle("a"), puzzle("a")]}}),
                         {"c": "puzzles/c.json: two puzzles are called 'a'"})
        self.assertEqual(check({"c": {"goal": "b", "puzzles": [puzzle("a")]}}),
                         {"c": "puzzles/c.json: its goal is 'b', which isn't one of its puzzles"})

    def test_what_it_needs_gives_and_takes_is_in_the_project(self):
        for kind, folder in (("items", "items/nope.json"), ("places", "places/nope.json"),
                             ("characters", "characters/nope.json"), ("facts", "facts/nope.json")):
            name = puzzles.NAMES[kind]
            self.assertEqual(check({"c": {"puzzles": [puzzle("a", gives={kind: ["nope"]})]}}),
                             {"c": f"puzzles/c.json: puzzle 'a' gives the {name} 'nope', which isn't one of the "
                                   f"{kind} ({folder})"})
        self.assertEqual(check({"c": {"start": {"takes": {"items": ["nope"]}}}}),
                         {"c": "puzzles/c.json: its start takes the item 'nope', which isn't one of the items "
                               "(items/nope.json)"})

    def test_what_has_been_learned_or_has_happened_is_never_taken(self):
        for fact, why in (("learned", "knowledge: what has been learned stays learned"),
                          ("happened", "event: what has happened stays happened")):
            self.assertEqual(check({"c": {"puzzles": [puzzle("a", takes={"facts": [fact]})]}}),
                             {"c": f"puzzles/c.json: puzzle 'a' takes the fact {fact!r}, which is {why}"})
        self.assertEqual(check({"c": {"start": {"gives": {"facts": ["trusting"]}},
                                      "puzzles": [puzzle("a", takes={"facts": ["trusting", "read"]})]}}), {})


class PlayTest(unittest.TestCase):
    def test_a_chapter_played_in_any_order_to_its_goal_is_fine(self):
        chart = {"start": {"gives": {"places": ["jetty"]}}, "goal": "c", "puzzles": [
            puzzle("a", needs={"places": ["jetty"]}, gives={"items": ["key"]}),
            puzzle("b", needs={"places": ["jetty"]}, gives={"items": ["oil"]}),
            puzzle("c", needs={"items": ["key", "oil"]}, takes={"items": ["key", "oil"]}),
            puzzle("optional", needs={"places": ["jetty"]})]}
        self.assertEqual(check({"c": chart}), {})

    def test_nothing_is_so_that_nothing_made_so(self):
        chart = {"goal": "a", "puzzles": [puzzle("a", needs={"places": ["jetty"]})]}
        self.assertEqual(check({"c": chart}), {"c": "puzzles/c.json: its goal, 'a', can never be solved: "
                                                    "nothing makes the place 'jetty' so in time"})

    def test_a_puzzle_that_can_never_be_solved(self):
        chart = {"start": {"gives": {"items": ["key"]}}, "goal": "a", "puzzles": [
            puzzle("a", needs={"items": ["key"]}), puzzle("b", needs={"items": ["oil"]}),
            puzzle("c", needs={"items": ["key"]}, gives={"items": ["oil"]}, takes={"items": ["key"]})]}
        self.assertEqual(check({"c": chart}), {"c": "puzzles/c.json: solving 'c' leaves its goal out of reach"})
        chart["puzzles"][2] = puzzle("c", needs={"items": ["key"], "places": ["tower"]})
        self.assertEqual(check({"c": chart}), {"c": "puzzles/c.json: puzzle 'b' can never be solved: "
                                                    "nothing makes the item 'oil' so in time"})

    def test_what_is_needed_together_must_be_so_together(self):
        chart = {"start": {"gives": {"items": ["key"]}}, "goal": "b", "puzzles": [
            puzzle("a", needs={"items": ["key"]}, gives={"items": ["oil"]}, takes={"items": ["key"]}),
            puzzle("b", needs={"items": ["key", "oil"]})]}
        self.assertEqual(check({"c": chart}), {"c": "puzzles/c.json: its goal, 'b', can never be solved: "
                                                    "what it needs is never all so at once"})

    def test_a_dead_end_named_by_the_fewest_puzzles(self):
        chart = {"start": {"gives": {"items": ["key"], "places": ["jetty"]}}, "goal": "d", "puzzles": [
            puzzle("a", needs={"places": ["jetty"]}, gives={"items": ["oil"]}),
            puzzle("b", needs={"items": ["oil"]}, takes={"places": ["jetty"]}),
            puzzle("d", needs={"items": ["oil"], "places": ["jetty"]})]}
        self.assertEqual(check({"c": chart}),
                         {"c": "puzzles/c.json: solving 'a', then 'b' leaves its goal out of reach"})

    def test_a_chapter_begins_where_the_one_before_can_end(self):
        one = {"start": {"gives": {"places": ["jetty"]}}, "goal": "leave",
               "puzzles": [puzzle("leave", needs={"places": ["jetty"]}, takes={"places": ["jetty"]}),
                           puzzle("find", needs={"places": ["jetty"]}, gives={"items": ["key"]})]}
        two = {"start": {"gives": {"places": ["tower"]}}, "goal": "open",
               "puzzles": [puzzle("open", needs={"places": ["tower"], "items": ["key"]})]}
        self.assertEqual(check({"one": one, "two": two}),
                         {"two": "puzzles/two.json: from one of the ways the chapters before it can end, "
                                 "its goal is out of reach"})
        one["puzzles"][0]["needs"]["items"] = ["key"]
        self.assertEqual(check({"one": one, "two": two}), {})
        self.assertEqual(check({"one": one, "two": two}, chapters=["one", "between", "two"]), {})

    def test_after_a_chapter_without_a_goal_the_later_ones_arent_played(self):
        one = {"start": {"gives": {"places": ["jetty"]}}, "puzzles": [puzzle("a", needs={"places": ["jetty"]})]}
        two = {"goal": "a", "puzzles": [puzzle("a", needs={"items": ["key"]})]}
        self.assertEqual(check({"one": one, "two": two}), {})
        self.assertEqual(check({"one": None, "two": two}), {})

    def test_too_many_orders_are_said_so(self):
        chart = {"puzzles": [puzzle(f"p{i}", gives={"facts": [f"f{i}"]}) for i in range(16)]}
        self.assertEqual(check({"c": chart}), {"c": "puzzles/c.json: its puzzles can be solved in too many orders "
                                                    f"to check them all (more than {puzzles.LIMIT} situations)"})


class MapTest(unittest.TestCase):
    CHART = {"start": {"gives": {"places": ["jetty"]}}, "goal": "c", "puzzles": [
        puzzle("a", needs={"places": ["jetty"]}, gives={"items": ["key"]}),
        puzzle("b", needs={"places": ["jetty"]}, gives={"items": ["oil"]}),
        puzzle("c", needs={"items": ["key"]}, takes={"places": ["jetty"]})]}

    def test_each_puzzle_with_what_it_comes_after_and_how_it_is_solved(self):
        mapped = analyse({"one": self.CHART})[1]["chapters"][0]
        self.assertEqual((mapped["chapter"], mapped["played"]), ("one", True))
        self.assertEqual(mapped["puzzles"], [
            {"id": "a", "after": [], "start": True, "goal": False, "solved": "always"},
            {"id": "b", "after": [], "start": True, "goal": False, "solved": "some"},
            {"id": "c", "after": ["a"], "start": False, "goal": True, "solved": "always"}])

    def test_each_condition_when_it_is_so_and_what_makes_it_so_needs_it_and_takes_it(self):
        conditions = {(c["kind"], c["id"]): c for c in analyse({"one": self.CHART})[1]["chapters"][0]["conditions"]}
        self.assertEqual(conditions["places", "jetty"], {
            "kind": "places", "id": "jetty", "at_start": "always", "at_end": "never", "start_gives": True,
            "start_takes": False, "made_so_by": [], "needed_by": ["a", "b"], "taken_by": ["c"]})
        self.assertEqual({k: conditions["items", "oil"][k] for k in ("at_start", "at_end", "made_so_by")},
                         {"at_start": "never", "at_end": "some", "made_so_by": ["b"]})
        self.assertEqual(conditions["items", "key"]["at_end"], "always")

    def test_a_chapter_without_puzzles_goes_on_as_it_begins_and_later_ones_follow(self):
        two = {"goal": "d", "puzzles": [puzzle("d", needs={"items": ["key"]})]}
        chapters = analyse({"one": self.CHART, "three": two}, chapters=["one", "two", "three"])[1]["chapters"]
        self.assertEqual([c["chapter"] for c in chapters], ["one", "two", "three"])
        between = {(c["kind"], c["id"]): c for c in chapters[1]["conditions"]}
        self.assertEqual((between["items", "key"]["at_start"], between["items", "key"]["at_end"]),
                         ("always", "always"))
        self.assertEqual(chapters[2]["puzzles"][0]["solved"], "always")

    def test_after_a_problem_chapters_are_mapped_but_not_played(self):
        broken = {**self.CHART, "goal": "nope"}
        later = {"goal": "d", "puzzles": [puzzle("d", needs={"items": ["key"]})]}
        chapters = analyse({"one": broken, "two": later})[1]["chapters"]
        self.assertEqual([c["played"] for c in chapters], [False, False])
        self.assertEqual(chapters[1]["puzzles"], [{"id": "d", "after": [], "start": False, "goal": True,
                                                   "solved": None}])
        self.assertIsNone(chapters[1]["conditions"][0]["at_start"])


class GeographyTest(unittest.TestCase):
    """A rock with a pier and a tower whose top is within it: the pier leads to the stairs, the stairs to the lamp."""
    GEOGRAPHY = puzzles.Geography(
        {"pier": {"place": "jetty", "exits": ["stairs"]}, "stairs": {"place": "tower", "exits": ["pier", "lamp"]},
         "lamp": {"place": "top", "exits": ["stairs"]}, "boat": {"place": "sea", "exits": []}},
        {"jetty": None, "tower": None, "top": "tower", "sea": None})
    THINGS = {**THINGS, "places": {"jetty", "tower", "top", "sea"}, "rooms": {"pier", "stairs", "lamp", "boat"}}

    def analyse(self, chart):
        return puzzles.analyse({"c": chart}, ["c"], self.THINGS, KINDS, self.GEOGRAPHY)

    def test_a_place_needed_is_reached_through_open_places(self):
        chart = {"start": {"room": "pier", "gives": {"places": ["jetty", "tower", "top"]}}, "goal": "a",
                 "puzzles": [puzzle("a", needs={"places": ["top"]})]}
        self.assertEqual(self.analyse(chart)[0], {})
        chart["start"]["gives"]["places"] = ["jetty", "top"]
        self.assertEqual(self.analyse(chart)[0], {"c": "puzzles/c.json: its goal, 'a', can never be solved: the place "
                                                       "'top' is open, but no exit leads to any of its rooms from the "
                                                       "room 'pier' through open places"})

    def test_a_place_within_is_reached_through_its_rooms(self):
        chart = {"start": {"room": "pier", "gives": {"places": ["jetty", "top", "tower"]}}, "goal": "a",
                 "puzzles": [puzzle("a", needs={"places": ["tower"]})]}
        self.assertEqual(self.analyse(chart)[0], {})

    def test_a_chapter_begins_in_an_open_room_there_is(self):
        self.assertEqual(self.analyse({"start": {"room": "pier"}})[0],
                         {"c": "puzzles/c.json: it begins in the room 'pier', but its place, 'jetty', isn't open then"})
        self.assertEqual(self.analyse({"start": {"room": "nope"}})[0],
                         {"c": "puzzles/c.json: it begins in 'nope', which isn't one of the rooms (rooms/nope.json)"})

    def test_the_map_says_which_rooms_can_be_reached(self):
        chart = {"start": {"room": "pier", "gives": {"places": ["jetty", "tower"]}}, "goal": "a",
                 "puzzles": [puzzle("a", needs={"places": ["tower"]}, gives={"places": ["top"]})]}
        mapped = self.analyse(chart)[1]["chapters"][0]
        self.assertEqual(mapped["room"], "pier")
        self.assertEqual({r["id"]: (r["at_start"], r["during"], r["at_end"]) for r in mapped["rooms"]},
                         {"pier": ("always", "always", "always"), "stairs": ("always", "always", "always"),
                          "lamp": ("never", "always", "always"), "boat": ("never", "never", "never")})

    def test_a_room_reached_only_on_the_way_is_reached_during(self):
        chart = {"start": {"room": "pier", "gives": {"places": ["jetty", "tower"]}}, "goal": "b", "puzzles": [
            puzzle("a", needs={"places": ["tower"]}, gives={"places": ["top"]}),
            puzzle("b", needs={"places": ["top"]}, takes={"places": ["top"]})]}
        lamp = next(r for r in self.analyse(chart)[1]["chapters"][0]["rooms"] if r["id"] == "lamp")
        self.assertEqual((lamp["at_start"], lamp["during"], lamp["at_end"]), ("never", "always", "never"))
        chart["puzzles"] = [puzzle("a", needs={"places": ["tower"]}, gives={"places": ["top"]}),
                            puzzle("b", needs={"places": ["tower"]}, takes={"places": ["top"]})]
        chart["goal"] = "b"
        lamp = next(r for r in self.analyse(chart)[1]["chapters"][0]["rooms"] if r["id"] == "lamp")
        self.assertEqual(lamp["during"], "some")

    def test_a_chapter_not_played_to_its_goal_knows_only_where_it_was_seen_to_go(self):
        chart = {"start": {"room": "pier", "gives": {"places": ["jetty", "tower"]}}, "goal": "b", "puzzles": [
            puzzle("a", needs={"places": ["tower"]}, gives={"places": ["top"]}),
            puzzle("b", needs={"items": ["key"]})]}
        rooms = {r["id"]: r["during"] for r in self.analyse(chart)[1]["chapters"][0]["rooms"]}
        self.assertEqual((rooms["pier"], rooms["lamp"], rooms["boat"]), ("always", "some", None))

    def test_without_a_room_to_begin_in_places_are_enough(self):
        chart = {"start": {"gives": {"places": ["top"]}}, "goal": "a",
                 "puzzles": [puzzle("a", needs={"places": ["top"]})]}
        result = self.analyse(chart)
        self.assertEqual(result[0], {})
        self.assertEqual({r["id"]: r["at_start"] for r in result[1]["chapters"][0]["rooms"]}["lamp"], "always")
