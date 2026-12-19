# SPDX-License-Identifier: GPL-3.0-or-later
"""Projects: codenames, their files and parts, listing, opening and
checking them, and how their changes are told."""

import json
import tempfile
import unittest
from pathlib import Path

from maniac.projects import events, schemas, services
from maniac.projects.events import ProjectScope, ProjectsScope
from maniac.projects.files import ProjectFiles
from maniac.projects.model import (
    CHAPTERS,
    CHARACTERS,
    CONVERSATIONS,
    CORE,
    FACTS,
    ITEMS,
    PARTS,
    PLACES,
    PUZZLES,
    ROOMS,
    STORY,
    VERBS,
    VISUALS,
    BrokenDocument,
    Details,
    Document,
    Entry,
    Project,
    assets_problem,
    changes,
    chapters_problem,
    characters_problem,
    codename_problem,
    conversations_problem,
    facts_problem,
    items_problem,
    places_problem,
    rooms_problem,
    stray_assets,
    verbs_problem,
)


class CodenamesTest(unittest.TestCase):
    def test_a_codename_is_lowercase_ascii_words_joined_by_hyphens(self):
        for codename in ("night-shift", "bari", "x", "project-2", "2049"):
            self.assertIsNone(codename_problem(codename), codename)

    def test_anything_else_wont_do(self):
        for codename in ("", "Night-Shift", "night shift", "night--shift", "-night", "night-", "café",
                         "night_shift", ".night", "night/shift", ".."):
            self.assertIn("won't do as a codename", codename_problem(codename), codename)


class FilesTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name) / "home"
        self.files = ProjectFiles(self.home)

    def tearDown(self):
        self.tmp.cleanup()

    def project(self, folder: str, core: object = None) -> Path:
        path = self.home / folder
        path.mkdir(parents=True)
        if core is not None:
            (path / CORE.pattern).write_text(json.dumps(core))
        return path

    def test_no_home_no_projects(self):
        self.assertEqual(self.files.all(), [])

    def test_every_visible_folder_is_a_project(self):
        self.project("b")
        self.project("a")
        self.project(".git")
        (self.home / "notes.txt").write_text("not a project")
        self.assertEqual(self.files.all(), [Project("a"), Project("b")])

    def test_projects_are_listed_by_title_or_by_codename_until_they_have_one(self):
        self.project("zulu", {"title": "Alpha Centauri"})
        self.project("bravo")
        self.project("charlie", {"premise": "No title yet."})
        self.project("delta", {"title": 3})   # a core that isn't as its schema has it: no title
        self.assertEqual(self.files.all(), [Project("zulu", "Alpha Centauri"), Project("bravo"),
                                            Project("charlie"), Project("delta")])

    def test_an_id_finds_only_a_project_folder(self):
        folder = self.project("night-shift")
        self.project(".git")
        (self.home / "notes").write_text("")
        self.assertEqual(self.files.folder("night-shift"), folder)
        for id in ("Night-Shift", ".git", "notes", "", ".", "..", "night-shift/..", "missing"):
            self.assertIsNone(self.files.folder(id), id)

    def test_a_project_opens_with_the_files_of_its_parts(self):
        folder = self.project("p")
        self.assertEqual(self.files.details("p"), Details(Project("p"), {}, {}))
        (folder / CORE.pattern).write_text(json.dumps({"title": "P", "premise": "A lighthouse keeper *who forgot*."}))
        (folder / STORY.pattern).write_text(json.dumps({"goal": "Leave the rock."}))
        (folder / CHAPTERS.pattern).write_text(json.dumps([{"id": "the-wreck", "character_arc": "ada"}]))
        (folder / "characters").mkdir()
        (folder / "characters" / "ada.json").write_text(json.dumps({"name": "Ada", "description": "The cook."}))
        (folder / "places").mkdir()
        (folder / "places" / "the-rock.json").write_text(json.dumps({"name": "The Rock"}))
        (folder / VISUALS.pattern).write_text(json.dumps({"direction": "Fog in grey washes."}))
        self.assertEqual(self.files.details("p"), Details(Project("p", "P"), {
            "core.json": Entry("core", Document({"title": "P", "premise": "A lighthouse keeper *who forgot*."})),
            "story.json": Entry("story", Document({"goal": "Leave the rock."})),
            "chapters.json": Entry("chapters", Document([{"id": "the-wreck", "character_arc": "ada"}])),
            "characters/ada.json": Entry("character", Document({"name": "Ada", "description": "The cook."})),
            "places/the-rock.json": Entry("place", Document({"name": "The Rock"})),
            "visuals.json": Entry("visuals", Document({"direction": "Fog in grey washes."})),
        }, {}, {"chapters": [{"chapter": "the-wreck", "played": True, "room": None, "puzzles": [], "conditions": [],
                               "rooms": []}]}))
        self.assertEqual(self.files.details("p").to_json()["files"]["chapters.json"],
                         {"part": "chapters", "data": [{"id": "the-wreck", "character_arc": "ada"}]})
        self.assertIsNone(self.files.details("q"))

    def test_a_project_opens_with_its_assets_and_their_versions(self):
        folder = self.project("p")
        (folder / "assets" / "walk").mkdir(parents=True)
        (folder / "assets" / "walk" / "1.png").write_bytes(b"one")
        (folder / "assets" / "walk" / ".DS_Store").write_bytes(b"")
        (folder / "assets" / "elsewhere.png").symlink_to(folder.parent)
        (folder / "cover.png").write_bytes(b"")
        assets = self.files.details("p").assets
        self.assertEqual(list(assets), ["assets/walk/1.png"])
        version = assets["assets/walk/1.png"]
        (folder / "assets" / "walk" / "1.png").write_bytes(b"one, again")
        self.assertNotEqual(self.files.details("p").assets["assets/walk/1.png"], version)

    def test_an_asset_is_found_only_in_assets(self):
        folder = self.project("p")
        (folder / "assets").mkdir()
        (folder / "assets" / "cover.png").write_bytes(b"")
        (folder / "core.json").write_text("{}")
        self.assertEqual(self.files.asset("p", "assets/cover.png"), folder / "assets" / "cover.png")
        for path in ("core.json", "assets", "assets/../core.json", "assets/none.png", "/etc/passwd"):
            self.assertIsNone(self.files.asset("p", path), path)
        self.assertIsNone(self.files.asset("q", "assets/cover.png"))

    def test_a_file_that_cant_be_read_is_broken(self):
        folder = self.project("p")
        for content in (b"\xff\xfe not UTF-8", b"{not json"):
            (folder / CORE.pattern).write_bytes(content)
            details = self.files.details("p")
            self.assertEqual(details.project, Project("p"))
            self.assertIsInstance(details.files["core.json"].document, BrokenDocument)
            self.assertTrue(details.files["core.json"].document.problem.startswith("core.json can't be read"), content)
        (folder / CORE.pattern).unlink()
        (folder / CORE.pattern).mkdir()
        self.assertIsInstance(self.files.details("p").files["core.json"].document, BrokenDocument)

    def test_every_part_has_its_schema(self):
        self.assertEqual(PARTS, (CORE, STORY, CHAPTERS, CHARACTERS, PLACES, ROOMS, ITEMS, FACTS, PUZZLES, VERBS,
                                 CONVERSATIONS, VISUALS))
        for part in PARTS:
            self.assertTrue((schemas.SCHEMAS / f"{part.name}.schema.json").is_file(), part)

    def test_a_parts_files_are_found_by_its_pattern_hidden_ones_aside(self):
        folder = self.project("p")
        (folder / "characters").mkdir()
        (folder / "characters" / "ada.json").write_text(json.dumps({"name": "Ada"}))
        (folder / "characters" / ".ada.json.swp").write_text("an editor's")
        (folder / "characters" / "notes.txt").write_text("not a character")
        self.assertEqual(self.files.documents(folder, CHARACTERS),
                         {"characters/ada.json": Document({"name": "Ada"})})
        self.assertEqual(self.files.part_folders(folder), [folder / "characters"])

    def test_a_file_not_as_its_schema_has_it_is_broken_with_where(self):
        folder = self.project("p")
        (folder / "characters").mkdir()
        for path, content, problem in [
            ("core.json", {"premise": 3}, "core.json: premise must be string"),
            ("core.json", ["premise"], "core.json must be object"),
            ("story.json", {"world": {"map": "x"}}, "story.json: world must not contain {'map'} properties"),
            ("characters/ada.json", {"description": "No name."},
             "characters/ada.json must contain ['name'] properties"),
        ]:
            (folder / path).write_text(json.dumps(content))
            self.assertEqual(self.files.details("p").files[path].document, BrokenDocument(problem))

    def test_chapters_are_broken_by_what_isnt_there(self):
        folder = self.project("p")
        (folder / CHAPTERS.pattern).write_text(json.dumps([{"id": "the-wreck", "character_arc": "ada"}]))
        self.assertEqual(self.files.details("p").files["chapters.json"].document, BrokenDocument(
            "chapters.json: chapter 'the-wreck' advances the arc of 'ada', who isn't one of the characters "
            "(characters/ada.json)", [{"id": "the-wreck", "character_arc": "ada"}]))
        (folder / "characters").mkdir()
        (folder / "characters" / "ada.json").write_text(json.dumps({"description": "No name yet."}))
        self.assertIsInstance(self.files.details("p").files["chapters.json"].document, Document)

    def test_places_are_broken_by_what_isnt_there(self):
        folder = self.project("p")
        (folder / "places").mkdir()
        (folder / "places" / "the-lamp-room.json").write_text(json.dumps({"name": "The Lamp Room",
                                                                           "within": "the-tower"}))
        self.assertEqual(self.files.details("p").files["places/the-lamp-room.json"].document, BrokenDocument(
            "places/the-lamp-room.json: it is within 'the-tower', which isn't one of the places "
            "(places/the-tower.json)", {"name": "The Lamp Room", "within": "the-tower"}))
        (folder / "places" / "the-tower.json").write_text(json.dumps({"description": "No name yet."}))
        self.assertIsInstance(self.files.details("p").files["places/the-lamp-room.json"].document, Document)


    def test_a_chapters_puzzles_are_broken_by_what_isnt_there_and_by_dead_ends(self):
        folder = self.project("p")
        (folder / "puzzles").mkdir()
        chart = {"start": {"gives": {"places": ["jetty"], "items": ["key"]}}, "goal": "b",
                 "puzzles": [{"id": "a", "name": "A", "needs": {"items": ["key"]}, "takes": {"items": ["key"]}},
                             {"id": "b", "name": "B", "needs": {"items": ["key"], "places": ["jetty"]}}]}
        (folder / "puzzles" / "the-dark.json").write_text(json.dumps(chart))

        def problem():
            document = self.files.details("p").files["puzzles/the-dark.json"].document
            if isinstance(document, BrokenDocument):   # its content is kept, for it can still be shown
                self.assertEqual(document.data, json.loads((folder / "puzzles" / "the-dark.json").read_text()))
                return BrokenDocument(document.problem)
            return document

        self.assertEqual(problem(), BrokenDocument(
            "puzzles/the-dark.json: there is no chapter 'the-dark' (chapters.json) for it to be the puzzles of"))
        (folder / CHAPTERS.pattern).write_text(json.dumps([{"id": "the-dark"}]))
        self.assertEqual(problem(), BrokenDocument(
            "puzzles/the-dark.json: its start gives the item 'key', which isn't one of the items (items/key.json)"))
        for kind, id in (("items", "key"), ("places", "jetty")):
            (folder / kind).mkdir()
            (folder / kind / f"{id}.json").write_text(json.dumps({"name": id}))
        self.assertEqual(problem(), BrokenDocument(
            "puzzles/the-dark.json: solving 'a' leaves its goal out of reach"))
        del chart["puzzles"][0]["takes"]
        (folder / "puzzles" / "the-dark.json").write_text(json.dumps(chart))
        self.assertIsInstance(problem(), Document)

    def test_an_event_that_happens_after_a_while_says_whether_its_delay_runs_during_scenes(self):
        folder = self.project("p")
        (folder / "characters").mkdir()
        for id in ("ann", "bo"):
            (folder / "characters" / f"{id}.json").write_text(json.dumps({"name": id, "role": "protagonist"}))
        (folder / CHAPTERS.pattern).write_text(json.dumps([{"id": "one"}]))
        (folder / "puzzles").mkdir()
        chart = {"start": {"gives": {"playable": ["ann", "bo"]}}, "goal": "a", "puzzles": [{"id": "a", "name": "A"}],
                 "events": [{"id": "dawn", "name": "Dawn"}, {"id": "dusk", "name": "Dusk", "delay": 60}]}
        (folder / "puzzles" / "one.json").write_text(json.dumps(chart))
        files = self.files.details("p").files
        self.assertEqual(files["puzzles/one.json"].document.problem,
                         "puzzles/one.json: event 'dusk' happens after a while: say whether its delay runs during "
                         "conversations and cutscenes (clock)")
        self.assertIsInstance(files["characters/bo.json"].document, Document, "several protagonists ask for nothing")
        chart["events"][1]["clock"] = "stops"
        (folder / "puzzles" / "one.json").write_text(json.dumps(chart))
        self.assertIsInstance(self.files.details("p").files["puzzles/one.json"].document, Document)

    def test_an_item_held_in_common_is_given_to_nobody_in_particular(self):
        folder = self.project("p")
        (folder / "characters").mkdir()
        for id in ("ann", "bo"):
            (folder / "characters" / f"{id}.json").write_text(json.dumps({"name": id, "role": "protagonist"}))
        (folder / "items").mkdir()
        (folder / "items" / "map.json").write_text(json.dumps({"name": "Map"}))
        (folder / CHAPTERS.pattern).write_text(json.dumps([{"id": "one"}]))
        (folder / "puzzles").mkdir()
        chart = {"start": {"gives": {"playable": ["ann", "bo"], "items": ["map"]}}, "goal": "a",
                 "puzzles": [{"id": "a", "name": "A", "needs": {"items": ["map"]}}]}
        (folder / "puzzles" / "one.json").write_text(json.dumps(chart))
        self.assertIn("but not to whom", self.files.details("p").files["puzzles/one.json"].document.problem)
        (folder / "items" / "map.json").write_text(json.dumps({"name": "Map", "shared": True}))
        self.assertIsInstance(self.files.details("p").files["puzzles/one.json"].document, Document)

    def test_a_puzzle_is_solved_at_a_spot_of_a_rooms_layout(self):
        folder = self.project("p")
        for part, id, data in (("places", "jetty", {"name": "Jetty"}),
                               ("rooms", "pier", {"name": "Pier", "place": "jetty", "layout": {"screens": 1, "spots": [
                                   {"id": "bollard", "name": "Bollard", "area": [0.1, 0.1, 0.1, 0.1]}]}})):
            (folder / part).mkdir()
            (folder / part / f"{id}.json").write_text(json.dumps(data))
        (folder / CHAPTERS.pattern).write_text(json.dumps([{"id": "the-dark"}]))
        (folder / VERBS.pattern).write_text(json.dumps([{"id": "pull", "name": "Pull"}]))
        (folder / "puzzles").mkdir()
        chart = {"start": {"room": "pier", "gives": {"places": ["jetty"], "verbs": ["pull"]}}, "goal": "a",
                 "puzzles": [{"id": "a", "name": "A",
                              "solved_by": {"verb": "pull", "on": {"room": "pier", "spot": "rope"}}}]}
        (folder / "puzzles" / "the-dark.json").write_text(json.dumps(chart))
        document = self.files.details("p").files["puzzles/the-dark.json"].document
        self.assertEqual(document.problem, "puzzles/the-dark.json: puzzle 'a' is solved at the spot 'rope', which "
                                           "isn't one of the room 'pier''s (its layout's spots)")
        chart["puzzles"][0]["solved_by"]["on"]["spot"] = "bollard"
        (folder / "puzzles" / "the-dark.json").write_text(json.dumps(chart))
        self.assertIsInstance(self.files.details("p").files["puzzles/the-dark.json"].document, Document)


class RoomsTest(unittest.TestCase):
    def test_a_room_is_part_of_a_place_with_exits_to_other_rooms(self):
        room = {"name": "Kitchen", "place": "house", "exits": [{"to": "hall", "through": "the door"}]}
        rooms = {"kitchen": room, "hall": {"name": "Hall", "place": "house"}}
        self.assertIsNone(rooms_problem("rooms/kitchen.json", room, {"house"}, rooms))
        self.assertEqual(rooms_problem("rooms/kitchen.json", room, {"garden"}, rooms),
                         "rooms/kitchen.json: it is part of 'house', which isn't one of the places (places/house.json)")
        self.assertEqual(rooms_problem("rooms/kitchen.json", room, {"house"}, {"kitchen": room}),
                         "rooms/kitchen.json: an exit leads to 'hall', which isn't one of the rooms (rooms/hall.json)")
        self.assertEqual(rooms_problem("rooms/kitchen.json", {**room, "exits": [{"to": "kitchen"}]}, {"house"},
                                       {"kitchen": room}), "rooms/kitchen.json: an exit leads to the room itself")

    def test_ways_agree_on_opposite_sides(self):
        def check(side, back=None, one_way=False):
            kitchen = {"name": "K", "place": "house", "exits": [{"to": "hall", "side": side, "one_way": one_way}]}
            hall = {"name": "H", "place": "house", "exits": [] if back is None else [{"to": "kitchen", **back}]}
            return rooms_problem("rooms/kitchen.json", kitchen, {"house"}, {"kitchen": kitchen, "hall": hall})

        for side, opposite in (("left", "right"), ("back", "front"), ("up", "down"), ("travel", "travel")):
            self.assertIsNone(check(side, {"side": opposite}), side)
        self.assertIsNone(check("left", {}))                      # a way back on no side yet
        self.assertIsNone(check("left", None, one_way=True))
        self.assertEqual(check("left"), "rooms/kitchen.json: the way left to 'hall' has no way back from there: "
                                        "give it one, or say it goes one way only (one_way)")
        self.assertEqual(check("left", {"side": "left"}), "rooms/kitchen.json: the way left to 'hall' comes back "
                                                          "left, not right: ways agree on opposite sides")


class FactsTest(unittest.TestCase):
    THINGS = {"characters": {"bo"}, "places": {"jetty"}, "items": {"key"}}

    def problem(self, fact):
        return facts_problem("facts/f.json", fact, self.THINGS)

    def test_a_fact_is_about_what_there_is(self):
        self.assertIsNone(self.problem({"name": "N"}))
        for kind, folder in (("character", "characters"), ("place", "places"), ("item", "items")):
            self.assertIsNone(self.problem({"name": "N", "about": {kind: next(iter(self.THINGS[folder]))}}))
            self.assertEqual(self.problem({"name": "N", "about": {kind: "nope"}}),
                             f"facts/f.json: it is about 'nope', which isn't one of the {folder} ({folder}/nope.json)")

    def test_a_mind_is_a_characters_and_a_state_a_places_an_items_or_a_characters(self):
        self.assertIsNone(self.problem({"name": "N", "kind": "mind", "about": {"character": "bo"}}))
        self.assertEqual(self.problem({"name": "N", "kind": "mind", "about": {"place": "jetty"}}),
                         "facts/f.json: it is a mind, so it is about a character: say which (about.character)")
        for about in ({"place": "jetty"}, {"item": "key"}, {"character": "bo"}):
            self.assertIsNone(self.problem({"name": "N", "kind": "state", "about": about}))
        self.assertEqual(self.problem({"name": "N", "kind": "state"}),
                         "facts/f.json: it is a state, so it is about a place, an item or a character: say which "
                         "(about.place, about.item, about.character)")
        for kind in ("knowledge", "event"):
            self.assertIsNone(self.problem({"name": "N", "kind": kind}))


class CharactersTest(unittest.TestCase):
    def test_relationships_are_with_the_other_characters(self):
        self.assertIsNone(characters_problem("characters/ada.json", {}, {"ada"}))
        self.assertIsNone(characters_problem("characters/ada.json", {"relationships": [
            {"character": "bo", "relation": "Her brother."}, {"character": "cy", "relation": "Her rival."}]},
            {"ada", "bo", "cy"}))

    def test_a_relationship_with_a_character_there_is(self):
        self.assertEqual(characters_problem("characters/ada.json", {"relationships": [
            {"character": "bo", "relation": "Her brother."}]}, {"ada"}),
            "characters/ada.json: it has a relationship with 'bo', who isn't one of the characters "
            "(characters/bo.json)")

    def test_never_with_itself_nor_twice_with_one(self):
        self.assertEqual(characters_problem("characters/ada.json", {"relationships": [
            {"character": "ada", "relation": "Herself."}]}, {"ada"}),
            "characters/ada.json: it has a relationship with itself")
        self.assertEqual(characters_problem("characters/ada.json", {"relationships": [
            {"character": "bo", "relation": "Her brother."}, {"character": "bo", "relation": "Her rival."}]},
            {"ada", "bo"}), "characters/ada.json: it has two relationships with 'bo'")


class PlacesTest(unittest.TestCase):
    def test_a_place_may_be_within_another(self):
        places = {"the-rock": {}, "the-tower": {"within": "the-rock"}, "the-lamp-room": {"within": "the-tower"}}
        for id, place in places.items():
            self.assertIsNone(places_problem(f"places/{id}.json", place, places), id)

    def test_within_a_place_there_is(self):
        self.assertEqual(places_problem("places/a.json", {"within": "b"}, {"a": {"within": "b"}}),
                         "places/a.json: it is within 'b', which isn't one of the places (places/b.json)")
        self.assertEqual(places_problem("places/a.json", {"within": "b"}, {"a": {}, "b": {"within": "c"}}),
                         "places/a.json: it is within 'c', which isn't one of the places (places/c.json)")

    def test_never_within_itself(self):
        self.assertEqual(places_problem("places/a.json", {"within": "a"}, {"a": {"within": "a"}}),
                         "places/a.json: it is within itself")
        places = {"a": {"within": "b"}, "b": {"within": "c"}, "c": {"within": "a"}}
        self.assertEqual(places_problem("places/a.json", places["a"], places),
                         "places/a.json: it is within itself, through 'b' in 'c'")
        self.assertIsNone(places_problem("places/d.json", {"within": "a"}, {**places, "d": {"within": "a"}}))


class ItemsTest(unittest.TestCase):
    def test_an_item_may_be_another_form_of_one(self):
        items = {"ice": {"name": "Ice"}, "water": {"name": "Water", "form_of": "ice"},
                 "steam": {"name": "Steam", "form_of": "water"}}
        self.assertIsNone(items_problem("items/steam.json", "steam", items))
        self.assertEqual(items_problem("items/fog.json", "fog", {**items, "fog": {"form_of": "mist"}}),
                         "items/fog.json: it is a form of 'mist', which isn't one of the items (items/mist.json)")

    def test_never_a_form_of_itself(self):
        self.assertEqual(items_problem("items/ice.json", "ice", {"ice": {"form_of": "ice"}}),
                         "items/ice.json: it is a form of itself")
        cycle = {"ice": {"form_of": "water"}, "water": {"form_of": "ice"}}
        self.assertEqual(items_problem("items/ice.json", "ice", cycle),
                         "items/ice.json: it is a form of itself, through 'water'")


class ConversationsTest(unittest.TestCase):
    THINGS = {"characters": {"bo"}, "items": {"key"}, "places": set(), "facts": {"met"}, "verbs": set()}

    def problem(self, **changes):
        conversation = {"name": "Chat", "characters": ["bo"], "held": {"characters": ["bo"]}, "opening": "hi",
                        "nodes": [
            {"id": "hi", "lines": [{"by": "bo", "text": "Hi."}], "choices": [
                {"id": "ask", "say": "Well?", "reply": [{"by": "bo", "text": "Well."}], "then": "more"},
                {"id": "bye", "say": "Bye.", "then": "end",
                 "offered": {"after": ["ask"], "needs": {"facts": ["met"]}}}]},
            {"id": "more", "choices": [{"id": "back", "say": "Back.", "then": "back"}],
             "exhausted": [{"by": "player", "text": "That's all."}]}], **changes}
        return conversations_problem("conversations/chat.json", conversation, self.THINGS)

    def test_a_sound_conversation_has_no_problem(self):
        self.assertIsNone(self.problem())

    def test_what_it_refers_to_is_there(self):
        self.assertEqual(self.problem(characters=["zed"]), "conversations/chat.json: it is with 'zed', who isn't one "
                                                           "of the characters (characters/zed.json)")
        self.assertEqual(self.problem(opening="nowhere"),
                         "conversations/chat.json: it opens at 'nowhere', which isn't one of its nodes")
        self.assertEqual(self.problem(held={"items": ["gold"]}),
                         "conversations/chat.json: it is held when there is the item 'gold', which isn't one of the "
                         "items")

    def test_it_says_who_must_be_there_for_it_to_be_held(self):
        self.assertEqual(self.problem(held={"facts": ["met"]}),
                         "conversations/chat.json: it doesn't say which of its characters must be there for it to be "
                         "held: name them in what it needs (held, characters)")

    def test_its_nodes_and_choices_hold_together(self):
        def broken(change):
            nodes = [{"id": "hi", "choices": [{"id": "ask", "say": "Well?", **change}]}]
            return self.problem(nodes=nodes)
        self.assertEqual(broken({"then": "gone"}),
                         "conversations/chat.json: the choice 'ask' leads to 'gone', which isn't one of its nodes")
        self.assertEqual(broken({"offered": {"after": ["nope"]}}),
                         "conversations/chat.json: the choice 'ask' is offered after 'nope', which isn't one of its "
                         "choices")
        self.assertEqual(broken({"reply": [{"by": "zed", "text": "?"}]}),
                         "conversations/chat.json: a line in 'hi' is said by 'zed', who isn't in it: one of its "
                         "characters, or the player")
        self.assertEqual(self.problem(nodes=[{"id": "hi"}, {"id": "hi"}]),
                         "conversations/chat.json: two nodes are called 'hi'")


class VerbsTest(unittest.TestCase):
    def test_a_verb_that_takes_an_item_says_in_which_order(self):
        self.assertEqual(verbs_problem("verbs.json", [{"id": "use", "name": "Use", "preposition": "with"}]),
                         "verbs.json: the verb 'use' takes an item: say whether using one thing with another works in "
                         "either order or only as said (order)")
        self.assertIsNone(verbs_problem("verbs.json", [{"id": "use", "name": "Use", "preposition": "with",
                                                        "order": "either"}]))

    def test_one_id_one_verb(self):
        self.assertIsNone(verbs_problem("verbs.json", [{"id": "use", "name": "Use"}, {"id": "give", "name": "Give"}]))
        self.assertEqual(verbs_problem("verbs.json", [{"id": "use", "name": "Use"}, {"id": "use", "name": "Use"}]),
                         "verbs.json: two verbs are called 'use'")


class ChaptersTest(unittest.TestCase):
    def test_chapters_are_fine_by_default(self):
        self.assertIsNone(chapters_problem("chapters.json", [], set()))
        self.assertIsNone(chapters_problem("chapters.json", [
            {"id": "the-wreck", "stage": "inciting_event"},
            {"id": "ada-alone", "character_arc": "ada"},
            {"id": "the-end"},
        ], {"ada"}))

    def test_one_id_one_chapter(self):
        self.assertEqual(chapters_problem("chapters.json", [{"id": "a"}, {"id": "b"}, {"id": "a"}], set()),
                         "chapters.json: two chapters are called 'a'")

    def test_an_arc_is_a_characters(self):
        self.assertEqual(chapters_problem("chapters.json", [{"id": "a", "character_arc": "bo"}], {"ada"}),
                         "chapters.json: chapter 'a' advances the arc of 'bo', who isn't one of the characters "
                         "(characters/bo.json)")


class AssetsTest(unittest.TestCase):
    def test_an_asset_is_a_file_or_a_folder_with_files_that_is_there(self):
        present = {"assets/core/cover.png", "assets/walk/1.png", "assets/walk/2.png"}
        for asset in ("assets/core/cover.png", "assets/walk", "assets/core"):
            self.assertIsNone(assets_problem("core.json", [(("cover",), asset)], present), asset)
        for asset in ("assets/core/cover.jpg", "assets/wal", "assets/walk/3.png"):
            self.assertEqual(assets_problem("core.json", [(("cover",), asset)], present),
                             f"core.json: cover is {asset!r}, which isn't there")
        self.assertEqual(assets_problem("chapters.json", [(("the-wreck", "picture"), "assets/x.png")], present),
                         "chapters.json: the-wreck.picture is 'assets/x.png', which isn't there")

    def test_only_what_a_field_holds_is_in_assets(self):
        present = {"assets/core/cover.png", "assets/core/cover-2.png", "assets/walk/1.png", "assets/walker.png"}
        self.assertEqual(stray_assets(present, {"assets/core/cover.png", "assets/walk"}),
                         ["assets/core/cover-2.png: no field holds it", "assets/walker.png: no field holds it"])


class ServicesTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.files = ProjectFiles(Path(self.tmp.name) / "home")

    def tearDown(self):
        self.tmp.cleanup()

    def test_a_project_is_listed_once_its_folder_is_made(self):
        (self.files.home / "the-lost-lighthouse").mkdir(parents=True)
        self.assertEqual(services.list_projects(self.files), [Project("the-lost-lighthouse")])

    def test_a_new_project_opens_empty(self):
        (self.files.home / "night-shift").mkdir(parents=True)
        self.assertEqual(services.open_project(self.files, "night-shift").to_json(),
                         {"project": {"id": "night-shift", "title": None}, "files": {}, "assets": {},
                          "puzzles": {"chapters": []}, "benches": {}})
        self.assertIsNone(services.open_project(self.files, "day-shift"))

    def test_checking_a_project_tells_whats_wrong_with_it(self):
        (self.files.home / "night-shift").mkdir(parents=True)
        self.assertEqual(services.check_project(self.files, "night-shift"), [])
        folder = self.files.folder("night-shift")
        (folder / CORE.pattern).write_text(json.dumps({"premise": ["a list"]}))
        self.assertEqual(services.check_project(self.files, "night-shift"), ["core.json: premise must be string"])
        (folder / CHAPTERS.pattern).write_text(json.dumps([{"id": "a"}, {"id": "a"}]))
        self.assertEqual(services.check_project(self.files, "night-shift"),
                         ["core.json: premise must be string", "chapters.json: two chapters are called 'a'"])
        (folder / CHAPTERS.pattern).unlink()
        (folder / CORE.pattern).write_text(json.dumps({"cover": "assets/core/cover.png"}))
        self.assertEqual(services.check_project(self.files, "night-shift"),
                         ["core.json: cover is 'assets/core/cover.png', which isn't there"])
        (folder / "assets" / "core").mkdir(parents=True)
        (folder / "assets" / "core" / "cover.png").write_bytes(b"")
        (folder / "assets" / "core" / ".DS_Store").write_bytes(b"")
        self.assertEqual(services.check_project(self.files, "night-shift"), [])
        (folder / "assets" / "core" / "cover-old.png").write_bytes(b"")
        self.assertEqual(services.check_project(self.files, "night-shift"),
                         ["assets/core/cover-old.png: no field holds it"])
        (self.files.home / "Night Shift").mkdir()
        self.assertEqual(services.check_project(self.files, "Night Shift"), [codename_problem("Night Shift")])
        self.assertIsNone(services.check_project(self.files, "day-shift"))


class ChangesTest(unittest.TestCase):
    def test_projects_added_changed_and_removed(self):
        before = {"a": Project("a", "A"), "b": Project("b"), "c": Project("c")}
        after = {"a": Project("a", "A"), "b": Project("b", "Bee"), "d": Project("d")}
        self.assertEqual([(c.event, c.to_json()) for c in changes(before, after)], [
            ("project.changed", {"project": {"id": "b", "title": "Bee"}}),
            ("project.removed", {"id": "c"}),
            ("project.added", {"project": {"id": "d", "title": None}}),
        ])

    def test_no_change_no_events(self):
        state = {"a": Project("a", "A")}
        self.assertEqual(changes(state, dict(state)), [])

    def test_the_scope_starts_with_the_whole_list_by_title(self):
        with tempfile.TemporaryDirectory() as tmp:
            files = ProjectFiles(Path(tmp))
            (Path(tmp) / "zebra").mkdir()
            (Path(tmp) / "aardvark").mkdir()
            (Path(tmp) / "zebra" / CORE.pattern).write_text(json.dumps({"title": "Aaa!"}))
            scope = ProjectsScope(files)
            self.assertEqual(scope.snapshot(scope.state()), ("projects", {"projects": [
                {"id": "zebra", "title": "Aaa!"}, {"id": "aardvark", "title": None}]}))
            self.assertEqual(scope.watched(), [Path(tmp), Path(tmp) / "aardvark", Path(tmp) / "zebra"])


class ProjectScopeTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name)
        self.files = ProjectFiles(self.home)
        (self.home / "night-shift").mkdir()
        self.scope = ProjectScope(self.files, "night-shift")
        self.project = Project("night-shift")

    def tearDown(self):
        self.tmp.cleanup()

    def test_scopes_are_found_by_name(self):
        self.assertIsInstance(events.scope(self.files, "projects"), ProjectsScope)
        found = events.scope(self.files, "projects/night-shift")
        self.assertIsInstance(found, ProjectScope)
        self.assertEqual(found.id, "night-shift")
        for name in ("projects/day-shift", "projects/", "projects/..", "projects/night-shift/x", "nothing"):
            self.assertIsNone(events.scope(self.files, name), name)

    def test_it_starts_with_the_whole_project(self):
        self.assertEqual(self.scope.snapshot(self.scope.state()), ("project", {
            "project": {"id": "night-shift", "title": None}, "files": {}, "assets": {},
            "puzzles": {"chapters": []}, "benches": {}}))
        self.assertEqual(self.scope.watched(), [self.home, self.home / "night-shift"])
        (self.home / "night-shift" / "characters").mkdir()
        self.assertEqual(self.scope.watched(),
                         [self.home, self.home / "night-shift", self.home / "night-shift" / "characters"])
        assets = self.home / "night-shift" / "assets"
        (assets / "chapters" / "the-wreck").mkdir(parents=True)
        (assets / ".cache").mkdir()
        self.assertEqual(self.scope.watched()[3:], [assets, assets / "chapters", assets / "chapters" / "the-wreck"])

    def test_each_part_that_changes_has_its_event(self):
        before = Details(self.project, {}, {})
        core = Entry("core", Document({"premise": "A night guard."}))
        ada = Entry("character", Document({"name": "Ada"}))
        started = Details(self.project, {"core.json": core, "characters/ada.json": ada}, {"assets/a.png": "1"})
        titled_core = Entry("core", Document({"title": "Graveyard Shift", "premise": "A night guard."}))
        titled = Details(Project("night-shift", "Graveyard Shift"), {"core.json": titled_core},
                         {"assets/a.png": "2", "assets/b/c.png": "1"})
        self.assertEqual(self.scope.changes(before, before), [])
        self.assertEqual(self.scope.changes(before, started), [
            ("file.changed", {"path": "characters/ada.json", "file": {"part": "character", "data": {"name": "Ada"}}}),
            ("file.changed", {"path": "core.json", "file": {"part": "core", "data": {"premise": "A night guard."}}}),
            ("asset.changed", {"path": "assets/a.png", "version": "1"}),
        ])
        self.assertEqual(self.scope.changes(started, titled), [
            ("project.changed", {"project": {"id": "night-shift", "title": "Graveyard Shift"}}),
            ("file.changed", {"path": "characters/ada.json", "file": None}),
            ("file.changed", {"path": "core.json", "file": {"part": "core", "data": {
                "title": "Graveyard Shift", "premise": "A night guard."}}}),
            ("asset.changed", {"path": "assets/a.png", "version": "2"}),
            ("asset.changed", {"path": "assets/b/c.png", "version": "1"}),
        ])
        self.assertEqual(self.scope.changes(titled, Details(titled.project, titled.files, {})), [
            ("asset.changed", {"path": "assets/a.png", "version": None}),
            ("asset.changed", {"path": "assets/b/c.png", "version": None}),
        ])

    def test_a_project_removed_and_back(self):
        state = self.scope.state()
        (self.home / "night-shift").rename(self.home / ".night-shift.away")
        self.assertIsNone(self.scope.state())
        self.assertEqual(self.scope.watched(), [self.home])
        self.assertEqual(self.scope.changes(state, None), [("project.removed", {"id": "night-shift"})])
        self.assertEqual(self.scope.snapshot(None), ("project.removed", {"id": "night-shift"}))
        self.assertEqual(self.scope.changes(None, None), [])
        self.assertEqual(self.scope.changes(None, state), [("project", state.to_json())])

    def test_the_puzzles_map_is_told_when_it_changes(self):
        folder = self.home / "night-shift"
        before = self.scope.state()
        (folder / CHAPTERS.pattern).write_text(json.dumps([{"id": "a"}]))
        after = self.scope.state()
        self.assertIn(("puzzles.changed", {"puzzles": after.puzzles}), self.scope.changes(before, after))
        self.assertEqual(after.puzzles["chapters"][0]["chapter"], "a")

    def test_chapters_change_with_the_characters_they_name(self):
        folder = self.home / "night-shift"
        (folder / CHAPTERS.pattern).write_text(json.dumps([{"id": "a", "character_arc": "ada"}]))
        (folder / "characters").mkdir()
        (folder / "characters" / "ada.json").write_text(json.dumps({"name": "Ada"}))
        before = self.scope.state()
        (folder / "characters" / "ada.json").unlink()
        after = self.scope.state()
        self.assertEqual([e["path"] for event, e in self.scope.changes(before, after) if event == "file.changed"],
                         ["chapters.json", "characters/ada.json"])
        self.assertIn("problem", after.files["chapters.json"].to_json())


if __name__ == "__main__":
    unittest.main()
