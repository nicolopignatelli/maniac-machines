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


def begun(chart, verbs=(), **gives):
    """`chart` whose start gives the game's verbs (and whatever else `gives` says) as the first chapter's does."""
    chart = {**chart, "start": {**chart.get("start", {})}}
    start = chart["start"]
    start["gives"] = {**start.get("gives", {})}
    if verbs:
        start["gives"]["verbs"] = sorted(verbs) + list(start["gives"].get("verbs", []))
    for kind, ids in gives.items():
        start["gives"][kind] = list(ids) + list(start["gives"].get(kind, []))
    return chart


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
            {"id": "a", "after": [], "start": True, "goal": False, "event": False, "solved": "always"},
            {"id": "b", "after": [], "start": True, "goal": False, "event": False, "solved": "some"},
            {"id": "c", "after": ["a"], "start": False, "goal": True, "event": False, "solved": "always"}])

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
                                                   "event": False, "solved": None}])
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


class WhereTest(unittest.TestCase):
    """Where a puzzle is solved (its at): a spot of a room's layout, a verb, and an item used or given."""
    GEOGRAPHY = GeographyTest.GEOGRAPHY
    THINGS = GeographyTest.THINGS
    SPOTS = {"pier": {"bollard": {"id": "bollard"}, "gulls": {"id": "gulls", "scenery": True}},
             "stairs": {"door": {"id": "door"}}, "lamp": {"lens": {"id": "lens"}}, "boat": None}
    VERBS = {"use": {"id": "use", "name": "Use", "preposition": "with"},
             "give": {"id": "give", "name": "Give", "preposition": "to"}, "push": {"id": "push", "name": "Push"}}

    def analyse(self, chart):
        return puzzles.analyse({"c": begun(chart, self.VERBS)}, ["c"], self.THINGS, KINDS, self.GEOGRAPHY, self.SPOTS,
                               self.VERBS)

    def at(self, room, spot, verb="push", with_=None, needs=None, chart=None):
        p = {**puzzle("a", needs=needs), "solved_by": {"verb": verb, "on": {"room": room, "spot": spot},
                                                        **({"item": with_} if with_ else {})}}
        return self.analyse({**(chart or {}), "goal": "a", "puzzles": [p]})[0]

    def test_a_spot_the_player_can_click_in_one_of_the_rooms(self):
        open_ = {"start": {"gives": {"places": ["jetty"]}}}
        self.assertEqual(self.at("pier", "bollard", chart=open_), {})
        self.assertEqual(self.at("nope", "bollard", chart=open_),
                         {"c": "puzzles/c.json: puzzle 'a' is solved in 'nope', which isn't one of the rooms "
                               "(rooms/nope.json)"})
        self.assertEqual(self.at("pier", "door", chart=open_),
                         {"c": "puzzles/c.json: puzzle 'a' is solved at the spot 'door', which isn't one of the room "
                               "'pier''s (its layout's spots)"})
        self.assertEqual(self.at("pier", "gulls", chart=open_),
                         {"c": "puzzles/c.json: puzzle 'a' is solved at the spot 'gulls', which is scenery: the player "
                               "can't click it"})

    def test_a_room_whose_spots_cant_be_told_takes_any(self):
        self.assertEqual(self.at("boat", "oar", chart={"start": {"gives": {"places": ["sea"]}}}), {})

    def test_an_item_used_or_given_is_one_it_needs(self):
        chart = {"start": {"gives": {"places": ["jetty"], "items": ["key"]}}}
        self.assertEqual(self.at("pier", "bollard", "use", "key", {"items": ["key"]}, chart), {})
        self.assertEqual(self.at("pier", "bollard", "give", "key", {"items": ["key"]}, chart), {})
        self.assertEqual(self.at("pier", "bollard", "use", "oil", {"items": ["key"]}, chart),
                         {"c": "puzzles/c.json: puzzle 'a' is solved with the item 'oil', which isn't one of the "
                               "items it needs"})
        self.assertEqual(self.at("pier", "bollard", "push", "key", {"items": ["key"]}, chart),
                         {"c": "puzzles/c.json: puzzle 'a' is solved with the verb 'push' and an item, but the verb "
                               "takes no item (it has no preposition)"})
        self.assertEqual(self.at("pier", "bollard", "give", needs={"items": ["key"]}, chart=chart),
                         {"c": "puzzles/c.json: puzzle 'a' is solved with the verb 'give', which takes an item "
                               "(give it to the spot), but says nothing of which: give it, with `item`"})
        self.assertEqual(self.at("pier", "bollard", "kick", chart=chart),
                         {"c": "puzzles/c.json: puzzle 'a' is solved with the verb 'kick', which isn't one of the "
                               "game's verbs (verbs.json)"})

    def test_its_room_must_be_reachable_from_where_the_chapter_begins(self):
        chart = {"start": {"room": "pier", "gives": {"places": ["jetty", "tower", "top"]}}}
        self.assertEqual(self.at("lamp", "lens", chart=chart), {})
        chart["start"]["gives"]["places"] = ["jetty", "top"]
        self.assertEqual(self.at("lamp", "lens", chart=chart),
                         {"c": "puzzles/c.json: its goal, 'a', can never be solved: it is solved in the room 'lamp', "
                               "but no exit leads there from the room 'pier' through open places while what it needs "
                               "is so"})

    def test_without_a_room_to_begin_in_its_place_must_be_open(self):
        self.assertEqual(self.at("lamp", "lens", chart={"start": {"gives": {"places": ["top"]}}}), {})
        self.assertEqual(self.at("lamp", "lens", chart={"start": {"gives": {"places": ["jetty"]}}}),
                         {"c": "puzzles/c.json: its goal, 'a', can never be solved: it is solved in the room 'lamp', "
                               "whose place isn't open while what it needs is so"})

    def test_a_room_out_of_reach_until_another_puzzle_opens_the_way(self):
        chart = {"start": {"room": "pier", "gives": {"places": ["jetty", "top"]}}, "goal": "b", "puzzles": [
            puzzle("a", gives={"places": ["tower"]}),
            {**puzzle("b"), "solved_by": {"verb": "push", "on": {"room": "lamp", "spot": "lens"}}}]}
        self.assertEqual(self.analyse(chart)[0], {})


class VerbsTest(unittest.TestCase):
    """The game's verbs: the player's from the start, or once something gives them; a puzzle needs the verb it is
    solved with."""
    THINGS = {**THINGS, "rooms": {"pier"}}
    GEOGRAPHY = puzzles.Geography({"pier": {"place": "jetty", "exits": []}}, {"jetty": None})
    SPOTS = {"pier": {"rope": {"id": "rope"}}}

    def analyse(self, charts, verbs):
        return puzzles.analyse(charts, list(charts), self.THINGS, KINDS, self.GEOGRAPHY, self.SPOTS, verbs)

    def pull(self, **more):
        return {**puzzle("a", **more), "solved_by": {"verb": "pull", "on": {"room": "pier", "spot": "rope"}}}

    def test_the_first_chapters_start_gives_the_verbs_the_game_begins_with(self):
        verbs = {"pull": {"id": "pull", "name": "Pull"}}
        chart = {"start": {"gives": {"places": ["jetty"]}}, "goal": "a", "puzzles": [self.pull()]}
        self.assertEqual(self.analyse({"c": chart}, verbs)[0],
                         {"c": "puzzles/c.json: its goal, 'a', can never be solved: nothing makes the verb 'pull' so "
                               "in time"})
        found, mapped = self.analyse({"c": begun(chart, ["pull"])}, verbs)
        self.assertEqual(found, {})
        pull = next(c for c in mapped["chapters"][0]["conditions"] if c["kind"] == "verbs")
        self.assertEqual((pull["id"], pull["at_start"], pull["needed_by"]), ("pull", "always", ["a"]))

    def test_a_verb_given_later_is_had_once_given(self):
        verbs = {"pull": {"id": "pull", "name": "Pull"}}
        chart = {"start": {"gives": {"places": ["jetty"]}}, "goal": "a",
                 "puzzles": [self.pull(), puzzle("b", gives={"verbs": ["pull"]})]}
        found, mapped = self.analyse({"c": chart}, verbs)
        self.assertEqual(found, {})
        self.assertEqual(mapped["chapters"][0]["puzzles"][0]["after"], ["b"])
        later = {"c": {"start": {"gives": {"places": ["jetty"]}}, "goal": "b", "puzzles": [puzzle("b")]},
                 "d": {"start": {"gives": {"verbs": ["pull"]}}, "goal": "a", "puzzles": [self.pull()]}}
        self.assertEqual(self.analyse(later, verbs)[0], {})

    def test_a_verb_taken_is_no_longer_had(self):
        verbs = {"pull": {"id": "pull", "name": "Pull"}}
        charts = {"c": begun({"start": {"gives": {"places": ["jetty"]}}, "goal": "b", "puzzles": [puzzle("b")]},
                             ["pull"]),
                  "d": {"start": {"takes": {"verbs": ["pull"]}}, "goal": "a", "puzzles": [self.pull()]}}
        self.assertEqual(self.analyse(charts, verbs)[0],
                         {"d": "puzzles/d.json: its goal, 'a', can never be solved: nothing makes the verb 'pull' so "
                               "in time"})

    def test_verbs_given_or_needed_are_the_games(self):
        charts = {"c": {"puzzles": [puzzle("a", gives={"verbs": ["fly"]})]}}
        self.assertEqual(self.analyse(charts, {})[0],
                         {"c": "puzzles/c.json: puzzle 'a' gives the verb 'fly', which isn't one of the verbs "
                               "(verbs.json)"})

    def test_while_the_verbs_cant_be_told_nothing_is_played(self):
        charts = {"c": {"start": {"gives": {"places": ["jetty"]}}, "goal": "a", "puzzles": [self.pull()]}}
        found, mapped = self.analyse(charts, None)
        self.assertEqual(found, {})
        self.assertFalse(mapped["chapters"][0]["played"])


class OnAnItemTest(unittest.TestCase):
    """A puzzle solved on an item the player carries: two items combined, or a verb done to one."""
    VERBS = WhereTest.VERBS

    def check(self, solved_by, needs=None):
        chart = {"start": {"gives": {"items": ["key", "oil"]}}, "goal": "a",
                 "puzzles": [{**puzzle("a", needs=needs or {"items": ["key", "oil"]}), "solved_by": solved_by}]}
        return puzzles.analyse({"c": begun(chart, self.VERBS)}, ["c"], THINGS, KINDS, verbs=self.VERBS)[0]

    def test_an_item_used_on_another_it_needs(self):
        self.assertEqual(self.check({"verb": "use", "item": "oil", "on": {"item": "key"}}), {})
        self.assertEqual(self.check({"verb": "push", "on": {"item": "key"}}), {})

    def test_the_item_it_is_done_to_is_one_it_needs_and_not_the_one_used(self):
        self.assertEqual(self.check({"verb": "push", "on": {"item": "key"}}, needs={"items": ["oil"]}),
                         {"c": "puzzles/c.json: puzzle 'a' is solved on the item 'key', which isn't one of the items "
                               "it needs"})
        self.assertEqual(self.check({"verb": "use", "item": "key", "on": {"item": "key"}}),
                         {"c": "puzzles/c.json: puzzle 'a' is solved using the item 'key' on itself"})
        self.assertEqual(self.check({"verb": "use", "on": {"item": "key"}}),
                         {"c": "puzzles/c.json: puzzle 'a' is solved with the verb 'use', which takes an item (use it "
                               "with the item), but says nothing of which: give it, with `item`"})

    def test_no_room_is_needed(self):
        chart = {"start": {"room": "pier", "gives": {"items": ["key", "oil"], "places": ["jetty"]}}, "goal": "a",
                 "puzzles": [{**puzzle("a", needs={"items": ["key", "oil"]}),
                              "solved_by": {"verb": "use", "item": "oil", "on": {"item": "key"}}}]}
        self.assertEqual(puzzles.analyse({"c": begun(chart, self.VERBS)}, ["c"], GeographyTest.THINGS, KINDS,
                                         GeographyTest.GEOGRAPHY, verbs=self.VERBS)[0], {})


class LyingTest(unittest.TestCase):
    """Items lying at spots: from the start or once put there, picked up where the player can reach them, or taken
    only by the puzzle solved at their spot."""
    GEOGRAPHY = GeographyTest.GEOGRAPHY
    THINGS = GeographyTest.THINGS
    VERBS = {"push": {"id": "push", "name": "Push"}}

    def spots(self, **more):
        return {"pier": {"crate": {"id": "crate", "item": "key", **more}}, "lamp": {"shelf": {"id": "shelf",
                                                                                          "item": "oil"}}}

    def analyse(self, chart, spots=None, countable=frozenset()):
        return puzzles.analyse({"c": begun(chart, self.VERBS)}, ["c"], self.THINGS, KINDS, self.GEOGRAPHY,
                               spots or self.spots(),
                               self.VERBS, countable)

    def test_an_item_lying_where_the_player_can_reach_is_picked_up(self):
        chart = {"start": {"room": "pier", "gives": {"places": ["jetty"]}}, "goal": "a",
                 "puzzles": [puzzle("a", needs={"items": ["key"]})]}
        found, mapped = self.analyse(chart)
        self.assertEqual(found, {})
        lying = {c["id"]: (c["at_start"], c["at_end"])
                 for c in mapped["chapters"][0]["conditions"] if c["kind"] == "lying"}
        self.assertEqual(lying, {"pier/crate": ("always", "never"), "lamp/shelf": ("always", "always")})

    def test_out_of_reach_it_stays_where_it_lies(self):
        chart = {"start": {"room": "pier", "gives": {"places": ["jetty"]}}, "goal": "a",
                 "puzzles": [puzzle("a", needs={"items": ["oil"]})]}
        self.assertEqual(self.analyse(chart)[0],
                         {"c": "puzzles/c.json: its goal, 'a', can never be solved: nothing makes the item 'oil' so "
                               "in time"})

    def test_an_item_that_lies_there_later_is_put_there_by_a_puzzle(self):
        chart = {"start": {"room": "pier", "gives": {"places": ["jetty"]}}, "goal": "b", "puzzles": [
            puzzle("a", gives={"lying": ["pier/crate"]}), puzzle("b", needs={"items": ["key"]})]}
        self.assertEqual(self.analyse(chart, self.spots(later=True))[0], {})
        chart["puzzles"] = [puzzle("b", needs={"items": ["key"]})]
        self.assertIn("nothing makes the item 'key' so", self.analyse(chart, self.spots(later=True))[0]["c"])

    def test_a_puzzle_at_its_spot_is_how_it_is_taken(self):
        take = {**puzzle("a", gives={"items": ["key"]}), "solved_by": {"verb": "push", "on": {"room": "pier",
                                                                                         "spot": "crate"}}}
        chart = {"start": {"room": "pier", "gives": {"places": ["jetty"]}}, "goal": "b", "puzzles": [
            take, puzzle("b", needs={"items": ["key"]})]}
        found, mapped = self.analyse(chart)
        self.assertEqual(found, {})
        self.assertEqual([p["solved"] for p in mapped["chapters"][0]["puzzles"]], ["always", "always"])
        crate = next(c for c in mapped["chapters"][0]["conditions"] if c["id"] == "pier/crate")
        self.assertEqual((crate["at_end"], crate["needed_by"], crate["taken_by"]), ("never", [], []))

    def test_what_lies_at_a_spot_there_isnt_is_said(self):
        chart = {"puzzles": [puzzle("a", gives={"lying": ["pier/nowhere"]})]}
        self.assertEqual(self.analyse(chart)[0],
                         {"c": "puzzles/c.json: puzzle 'a' gives the item lying at 'pier/nowhere', which isn't a "
                               "spot an item lies at (ROOM/SPOT: a spot of a room's layout with its item)"})

    def test_a_dead_end_may_come_from_taking_something(self):
        chart = {"start": {"room": "pier", "gives": {"places": ["jetty"]}}, "goal": "b", "puzzles": [
            puzzle("a", needs={"lying": ["pier/crate"]}, gives={"facts": ["read"]}),
            puzzle("b", needs={"facts": ["read"]})]}
        self.assertEqual(self.analyse(chart)[0],
                         {"c": "puzzles/c.json: taking the item 'key' leaves its goal out of reach"})


class CountableTest(unittest.TestCase):
    """Countable items, held by number, and puzzles the player can solve again."""

    def analyse(self, chart):
        return puzzles.analyse({"c": chart}, ["c"], THINGS, KINDS, countable=frozenset({"oil"}))

    def test_puzzles_need_at_least_as_many_as_they_say(self):
        chart = {"start": {"gives": {"items": [{"id": "oil", "count": 2}]}}, "goal": "a",
                 "puzzles": [puzzle("a", needs={"items": [{"id": "oil", "count": 3}]})]}
        self.assertEqual(self.analyse(chart)[0],
                         {"c": "puzzles/c.json: its goal, 'a', can never be solved: there are never 3 of the item "
                               "'oil' in time"})
        chart["puzzles"].append({**puzzle("more", gives={"items": ["oil"]})})
        self.assertEqual(self.analyse(chart)[0], {})

    def test_a_repeatable_puzzle_gives_as_often_as_it_is_solved(self):
        chart = {"goal": "a", "puzzles": [
            {**puzzle("fill", gives={"items": ["oil"]}), "repeatable": True},
            puzzle("a", needs={"items": [{"id": "oil", "count": 3}]}, takes={"items": [{"id": "oil", "count": 3}]})]}
        self.assertEqual(self.analyse(chart)[0], {})

    def test_taking_some_leaves_the_rest(self):
        chart = {"start": {"gives": {"items": [{"id": "oil", "count": 3}]}}, "goal": "b", "puzzles": [
            puzzle("a", takes={"items": [{"id": "oil", "count": 2}]}), puzzle("b", needs={"items": ["oil"]})]}
        self.assertEqual(self.analyse(chart)[0], {})
        chart["puzzles"][0]["takes"]["items"][0]["count"] = 3
        self.assertEqual(self.analyse(chart)[0], {"c": "puzzles/c.json: solving 'a' leaves its goal out of reach"})

    def test_only_a_countable_item_comes_by_number(self):
        chart = {"puzzles": [puzzle("a", gives={"items": [{"id": "key", "count": 2}]})]}
        self.assertEqual(self.analyse(chart)[0],
                         {"c": "puzzles/c.json: puzzle 'a' gives 2 of the item 'key', which isn't countable "
                               "(items/key.json)"})
        chart = {"puzzles": [puzzle("a", gives={"items": ["oil", {"id": "oil", "count": 2}]})]}
        self.assertEqual(self.analyse(chart)[0], {"c": "puzzles/c.json: puzzle 'a' gives the item 'oil' twice"})


class CharactersInRoomsTest(unittest.TestCase):
    """Characters at points of rooms: placed and moved by starts and puzzles, and what a puzzle can be done to."""
    GEOGRAPHY = GeographyTest.GEOGRAPHY
    THINGS = GeographyTest.THINGS
    POINTS = {"pier": frozenset({"end"}), "stairs": frozenset({"top"}), "lamp": frozenset({"lens"}),
              "boat": None}
    VERBS = {"talk-to": {"id": "talk-to", "name": "Talk to"}}

    def analyse(self, chart):
        return puzzles.analyse({"c": begun(chart, self.VERBS)}, ["c"], self.THINGS, KINDS, self.GEOGRAPHY, {},
                               self.VERBS,
                               points=self.POINTS)

    def talk(self, **more):
        return {**puzzle("a", **more), "solved_by": {"verb": "talk-to", "on": {"character": "bo"}}}

    def test_a_character_talked_to_must_be_there_and_somewhere(self):
        chart = {"start": {"room": "pier", "gives": {"places": ["jetty"]}}, "goal": "a", "puzzles": [self.talk()]}
        self.assertEqual(self.analyse(chart)[0],
                         {"c": "puzzles/c.json: its goal, 'a', can never be solved: nothing makes the character "
                               "'bo' so in time"})
        chart["start"]["gives"]["characters"] = ["bo"]
        self.assertEqual(self.analyse(chart)[0],
                         {"c": "puzzles/c.json: its goal, 'a', can never be solved: it is solved on the character "
                               "'bo', who stands nowhere: place them (at a point of a room, or with a protagonist)"})
        chart["start"]["gives"]["characters"] = [{"id": "bo", "room": "pier", "point": "end"}]
        self.assertEqual(self.analyse(chart)[0], {})

    def test_where_they_stand_must_be_reachable(self):
        chart = {"start": {"room": "pier", "gives": {"places": ["jetty", "top"],
                                                     "characters": [{"id": "bo", "room": "lamp", "point": "lens"}]}},
                 "goal": "a", "puzzles": [self.talk()]}
        self.assertEqual(self.analyse(chart)[0],
                         {"c": "puzzles/c.json: its goal, 'a', can never be solved: it is solved on the character "
                               "'bo', whose room can't be reached while what it needs is so"})
        chart["start"]["gives"]["characters"] = [{"id": "bo", "room": "pier", "point": "end"}]
        self.assertEqual(self.analyse(chart)[0], {})

    def test_a_character_moved_is_where_they_were_moved_to(self):
        chart = {"start": {"room": "pier", "gives": {"places": ["jetty", "top"],
                                                     "characters": [{"id": "bo", "room": "lamp", "point": "lens"}]}},
                 "goal": "a", "puzzles": [self.talk(), puzzle("call", gives={"characters": [
                     {"id": "bo", "room": "pier", "point": "end"}]})]}
        found, mapped = self.analyse(chart)
        self.assertEqual(found, {})
        where = {c["id"]: (c["at_start"], c["at_end"]) for c in mapped["chapters"][0]["conditions"]
                 if c["kind"] == "positions"}
        self.assertEqual(where, {"bo@lamp/lens": ("always", "never"), "bo@pier/end": ("never", "always")})

    def test_a_character_taken_is_nowhere(self):
        chart = {"start": {"gives": {"characters": [{"id": "bo", "room": "pier", "point": "end"}]}},
                 "puzzles": [puzzle("leave", takes={"characters": ["bo"]})], "goal": "leave"}
        mapped = self.analyse(chart)[1]["chapters"][0]
        self.assertEqual(next(c for c in mapped["conditions"] if c["kind"] == "positions")["at_end"], "never")

    def test_a_character_stands_at_a_point_of_a_room_there_is(self):
        def placed(room, point):
            return {"puzzles": [puzzle("a", gives={"characters": [{"id": "bo", "room": room, "point": point}]})]}
        self.assertEqual(self.analyse(placed("pier", "nowhere"))[0],
                         {"c": "puzzles/c.json: puzzle 'a' gives the character 'bo' at 'nowhere', which isn't one of "
                               "the room 'pier''s points (its layout's points)"})
        self.assertEqual(self.analyse(placed("moon", "end"))[0],
                         {"c": "puzzles/c.json: puzzle 'a' gives the character 'bo' in 'moon', which isn't one of "
                               "the rooms (rooms/moon.json)"})
        self.assertEqual(self.analyse(placed("boat", "anywhere"))[0], {})   # its points can't be told

    def test_it_is_solved_on_one_of_the_characters(self):
        chart = {"puzzles": [{**puzzle("a"), "solved_by": {"verb": "talk-to", "on": {"character": "zed"}}}]}
        self.assertEqual(self.analyse(chart)[0],
                         {"c": "puzzles/c.json: puzzle 'a' is solved on 'zed', which isn't one of the characters "
                               "(characters/zed.json)"})


class SeveralProtagonistsTest(unittest.TestCase):
    """Several protagonists: each holds their own items, has their own verbs and stands in their own room; only those
    the player can play act; those who can meet hand each other what they hold."""
    GEOGRAPHY = GeographyTest.GEOGRAPHY
    THINGS = {**GeographyTest.THINGS, "characters": {"bo", "ann"}}
    POINTS = {"pier": frozenset({"end"}), "stairs": frozenset({"top"}), "lamp": frozenset({"lens"}),
              "boat": frozenset({"bow"})}
    VERBS = {"push": {"id": "push", "name": "Push"}, "zap": {"id": "zap", "name": "Zap"}}

    def analyse(self, chart, shared=frozenset()):
        spots = {"pier": {"rope": {"id": "rope"}}}
        return puzzles.analyse({"c": chart}, ["c"], self.THINGS, KINDS, self.GEOGRAPHY, spots, self.VERBS,
                               points=self.POINTS, protagonists=("ann", "bo"), shared_items=shared)

    def start(self, playable=("ann", "bo"), **gives):
        return {"player": "ann", "gives": {"places": ["jetty", "tower", "top", "sea"], "playable": list(playable),
                                           "verbs": [{"id": "push", "to": ["ann", "bo"]}, {"id": "zap", "to": "ann"}],
                                           **gives}}

    def apart(self, **gives):
        start = self.start(**gives)
        start["gives"]["places"] = ["jetty", "sea"]
        start["gives"]["characters"] = [{"id": "ann", "room": "pier", "point": "end"},
                                        {"id": "bo", "room": "boat", "point": "bow"}]
        return start

    def test_what_those_who_can_meet_hold_they_hold_together(self):
        chart = {"start": self.start(items=[{"id": "key", "to": "ann"}, {"id": "oil", "to": "bo"}]), "goal": "a",
                 "puzzles": [puzzle("a", needs={"items": ["key", "oil"]})]}
        found, mapped = self.analyse(chart)
        self.assertEqual(found, {})
        held = {c["id"]: c["at_start"] for c in mapped["chapters"][0]["conditions"] if c["kind"] == "holds"}
        self.assertEqual(held, {"ann+bo:key": "always", "ann+bo:oil": "always"})

    def test_who_cant_meet_cant_hand_anything_over(self):
        chart = {"start": self.apart(items=[{"id": "key", "to": "ann"}, {"id": "oil", "to": "bo"}]), "goal": "a",
                 "puzzles": [puzzle("a", needs={"items": ["key", "oil"]})]}
        self.assertEqual(self.analyse(chart)[0],
                         {"c": "puzzles/c.json: its goal, 'a', can never be solved: what it needs is never all so at "
                               "once"})

    def test_what_they_hold_in_common_each_holds_wherever_they_are(self):
        chart = {"start": self.apart(items=[{"id": "key", "to": "ann"}, {"id": "oil", "to": "bo"}]), "goal": "a",
                 "puzzles": [puzzle("a", needs={"items": ["key", "oil"]})]}
        self.assertEqual(self.analyse(chart, shared=frozenset({"key"}))[0], {})

    def test_what_they_hold_in_common_is_given_to_nobody_in_particular(self):
        chart = {"start": {"gives": {"playable": ["ann", "bo"], "items": ["key"]}}}
        self.assertEqual(self.analyse(chart, shared=frozenset({"key"}))[0], {})

    def test_only_those_the_player_can_play_act(self):
        chart = {"start": self.apart(playable=("ann",), items=[{"id": "oil", "to": "bo"}]), "goal": "a",
                 "puzzles": [puzzle("a", needs={"items": ["oil"]})]}
        self.assertEqual(self.analyse(chart)[0],
                         {"c": "puzzles/c.json: its goal, 'a', can never be solved: what it needs is never all so at "
                               "once"})
        chart["puzzles"].append(puzzle("switch", gives={"playable": ["bo"]}))
        self.assertEqual(self.analyse(chart)[0], {})

    def test_the_player_can_play_someone_as_a_chapter_begins(self):
        chart = {"start": {"gives": {"places": ["jetty"]}}, "goal": "a", "puzzles": [puzzle("a")]}
        self.assertEqual(self.analyse(chart)[0],
                         {"c": "puzzles/c.json: as it begins, the player can play none of the protagonists: its "
                               "start, or an earlier chapter's, makes them playable (playable)"})

    def test_a_verb_only_some_have(self):
        zap = {**puzzle("a"), "solved_by": {"verb": "zap", "on": {"room": "pier", "spot": "rope"}}}
        chart = {"start": self.start(), "goal": "a", "puzzles": [zap]}
        self.assertEqual(self.analyse(chart)[0], {})
        zap["solved_by"]["by"] = "bo"
        self.assertEqual(self.analyse(chart)[0],
                         {"c": "puzzles/c.json: its goal, 'a', can never be solved: what it needs is never all so at "
                               "once"})

    def test_what_a_puzzle_gives_goes_to_who_solves_it_or_to_whom_it_says(self):
        chart = {"start": self.apart(), "goal": "b", "puzzles": [
            {**puzzle("a", gives={"items": ["key", {"id": "oil", "to": "bo"}]}),
             "solved_by": {"verb": "push", "by": "ann", "on": {"room": "pier", "spot": "rope"}}},
            puzzle("b", needs={"items": ["key"]})]}
        mapped = self.analyse(chart)[1]["chapters"][0]
        held = {c["id"]: c["at_end"] for c in mapped["conditions"] if c["kind"] == "holds"}
        self.assertEqual(held, {"ann:key": "always", "bo:oil": "always"})

    def test_what_they_held_together_is_shared_out_when_they_part(self):
        together = self.start(items=[{"id": "key", "to": "ann"}])
        together["gives"]["characters"] = [{"id": "ann", "room": "pier", "point": "end"},
                                           {"id": "bo", "room": "pier", "point": "end"}]
        together["gives"]["places"] = ["jetty", "sea"]
        chart = {"start": together, "goal": "part", "puzzles": [
            puzzle("part", gives={"characters": [{"id": "bo", "room": "boat", "point": "bow"}]})]}
        mapped = self.analyse(chart)[1]["chapters"][0]
        held = {c["id"]: (c["at_start"], c["at_end"]) for c in mapped["conditions"] if c["kind"] == "holds"}
        self.assertEqual(held, {"ann+bo:key": ("always", "never"), "ann:key": ("never", "some"),
                                "bo:key": ("never", "some")})

    def test_a_follower_is_wherever_the_one_they_follow_is(self):
        start = self.apart(items=[{"id": "key", "to": "ann"}, {"id": "oil", "to": "bo"}])
        start["gives"]["characters"][1] = {"id": "bo", "with": "ann"}
        chart = {"start": start, "goal": "a", "puzzles": [puzzle("a", needs={"items": ["key", "oil"]})]}
        self.assertEqual(self.analyse(chart)[0], {})

    def test_whom_a_start_or_an_event_gives_to_is_said(self):
        chart = {"start": {"gives": {"items": ["key"]}}}
        self.assertEqual(self.analyse(chart)[0],
                         {"c": "puzzles/c.json: its start gives the item 'key', but not to whom: the game has several "
                               "protagonists, so say which of them gets it (to)"})
        chart = {"events": [{"id": "e", "name": "E", "gives": {"verbs": [{"id": "zap", "to": "zed"}]}}]}
        self.assertEqual(self.analyse(chart)[0],
                         {"c": "puzzles/c.json: event 'e' gives the verb 'zap' to 'zed', who isn't one of the "
                               "protagonists (characters/ID.json, role protagonist)"})
        chart = {"puzzles": [puzzle("a", gives={"items": [{"id": "key", "to": "zed"}]})]}
        self.assertEqual(self.analyse(chart)[0],
                         {"c": "puzzles/c.json: puzzle 'a' gives something to 'zed', who isn't one of the "
                               "protagonists (characters/ID.json, role protagonist)"})


class EventsTest(unittest.TestCase):
    """What the game makes happen by itself, once what it needs is so: played in every order with the player's moves."""

    def test_an_event_happens_once_what_it_needs_is_so(self):
        chart = {"goal": "b", "puzzles": [puzzle("a", gives={"facts": ["read"]}), puzzle("b", needs={"facts": ["f1"]})],
                 "events": [{"id": "dawn", "name": "Dawn", "needs": {"facts": ["read"]}, "gives": {"facts": ["f1"]}}]}
        found, mapped = analyse({"c": chart})
        self.assertEqual(found, {})
        steps = {p["id"]: (p["after"], p["event"], p["solved"]) for p in mapped["chapters"][0]["puzzles"]}
        self.assertEqual(steps, {"a": ([], False, "always"), "b": (["dawn"], False, "always"),
                                 "dawn": (["a"], True, "always")})

    def test_something_that_wears_off_can_leave_the_goal_out_of_reach(self):
        chart = {"start": {"gives": {"facts": ["f1"]}}, "goal": "b",
                 "puzzles": [puzzle("a", gives={"facts": ["read"]}), puzzle("b", needs={"facts": ["f1", "read"]})],
                 "events": [{"id": "wear-off", "name": "It wears off", "needs": {"facts": ["f1"]},
                             "takes": {"facts": ["f1"]}, "delay": 30}]}
        self.assertEqual(check({"c": chart}),
                         {"c": "puzzles/c.json: 'wear-off' happening leaves its goal out of reach"})
        chart["events"].append({"id": "renew", "name": "It comes back", "needs": {"facts": ["read"]},
                                "gives": {"facts": ["f1"]}, "repeat": True})
        chart["events"][0]["repeat"] = True
        self.assertEqual(check({"c": chart}), {})

    def test_an_event_is_named_apart_from_the_puzzles(self):
        chart = {"puzzles": [puzzle("a")], "events": [{"id": "a", "name": "A"}]}
        self.assertEqual(check({"c": chart}),
                         {"c": "puzzles/c.json: the event 'a' is called as a puzzle or another event is"})
        chart = {"goal": "e", "events": [{"id": "e", "name": "E"}]}
        self.assertEqual(check({"c": chart}), {"c": "puzzles/c.json: its goal is 'e', which isn't one of its puzzles"})
        chart = {"events": [{"id": "e", "name": "E", "gives": {"items": ["nope"]}}]}
        self.assertEqual(check({"c": chart}),
                         {"c": "puzzles/c.json: event 'e' gives the item 'nope', which isn't one of the items "
                               "(items/nope.json)"})


class ConversationTest(unittest.TestCase):
    """A puzzle solved by saying a choice of a conversation: it needs what the conversation needs to be held, what the
    choice needs to be offered, and its characters there."""
    CONVERSATIONS = {"chat": {"name": "Chat", "characters": ["bo"], "held": {"facts": ["f1"], "characters": ["bo"]},
                              "opening": "hi",
                              "nodes": [{"id": "hi", "choices": [
                                  {"id": "ask", "say": "Well?", "offered": {"needs": {"facts": ["learned"]}}}]}]},
                     "broken": None}

    def check(self, chart):
        return puzzles.analyse({"c": chart}, ["c"], THINGS, KINDS, conversations=self.CONVERSATIONS)[0]

    def test_it_needs_what_the_conversation_and_the_choice_need(self):
        said = {**puzzle("a"), "solved_by": {"say": "chat/ask"}}
        chart = {"start": {"gives": {"characters": ["bo"], "facts": ["f1"]}}, "goal": "a", "puzzles": [said]}
        self.assertEqual(self.check(chart),
                         {"c": "puzzles/c.json: its goal, 'a', can never be solved: nothing makes the fact 'learned' "
                               "so in time"})
        chart["start"]["gives"]["facts"].append("learned")
        self.assertEqual(self.check(chart), {})
        chart["start"]["gives"]["characters"] = []
        self.assertIn("nothing makes the character 'bo' so", self.check(chart)["c"])

    def test_a_character_has_one_conversation_held_at_a_time(self):
        conversations = {**self.CONVERSATIONS, "other": {"name": "Other", "characters": ["bo"],
                                                         "held": {"characters": ["bo"]}, "opening": "hi",
                                                         "nodes": [{"id": "hi"}]}}
        chart = {"start": {"gives": {"characters": ["bo"], "facts": ["f1"]}}, "goal": "a", "puzzles": [puzzle("a")]}
        self.assertEqual(puzzles.analyse({"c": chart}, ["c"], THINGS, KINDS, conversations=conversations)[0],
                         {"c": "puzzles/c.json: the conversations 'chat' and 'other' are both held with the character "
                               "'bo' at once: make what each needs to be held exclude the other's"})
        chart["start"]["gives"]["facts"] = []
        self.assertEqual(puzzles.analyse({"c": chart}, ["c"], THINGS, KINDS, conversations=conversations)[0], {})

    def test_it_says_a_choice_there_is(self):
        def said(say):
            return self.check({"puzzles": [{**puzzle("a"), "solved_by": {"say": say}}]})
        self.assertEqual(said("talk/ask"), {"c": "puzzles/c.json: puzzle 'a' is solved by saying 'talk/ask', but there "
                                                 "is no conversation 'talk' (conversations/talk.json)"})
        self.assertEqual(said("chat/bye"), {"c": "puzzles/c.json: puzzle 'a' is solved by saying 'chat/bye', but the "
                                                 "conversation 'chat' has no choice 'bye'"})
        self.assertEqual(said("broken/any"), {})   # a conversation whose file is broken can't be told
