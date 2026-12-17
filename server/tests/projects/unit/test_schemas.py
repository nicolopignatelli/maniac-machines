# SPDX-License-Identifier: GPL-3.0-or-later
"""The schemas of what is in a project (home/schemas/): each one a valid
schema, and what each accepts and refuses."""

import json
import unittest

import fastjsonschema

from maniac.projects import schemas


class SchemasTest(unittest.TestCase):
    def test_every_schema_is_one(self):
        found = sorted(schemas.SCHEMAS.glob("*.schema.json"))
        self.assertTrue(found)
        for path in found:
            fastjsonschema.compile(json.loads(path.read_text()))


class AssetsTest(unittest.TestCase):
    def test_an_asset_is_a_path_in_assets(self):
        for path in ("cover.png", "art/cover.png", "/assets/core/cover.png", "assets", "assets/",
                     "assets/../cover.png", "assets/core/../../cover.png", "assets/./cover.png",
                     "assets//cover.png", "assets/core/", ""):
            self.assertIsNotNone(schemas.problem("core", "core.json", {"cover": path}), path)
        for path in ("assets/core/cover.png", "assets/Cover Art.PNG", "assets/core/walk", "assets/a/..b"):
            self.assertIsNone(schemas.problem("core", "core.json", {"cover": path}), path)

    def test_the_assets_a_file_holds_with_where_their_fields_are(self):
        self.assertEqual(schemas.assets("core", {"title": "T", "cover": "assets/core/cover.png"}),
                         [(("cover",), "assets/core/cover.png")])
        self.assertEqual(schemas.assets("story", {"world": {"image": "x.png", "type": "y"}, "goal": "z"}),
                         [(("world", "image"), "x.png")])
        self.assertEqual(schemas.assets("chapters", [{"id": "a", "picture": "x.png"}, {"id": "b"},
                                                     {"id": "c", "picture": "y.png"}]),
                         [(("a", "picture"), "x.png"), (("c", "picture"), "y.png")])
        self.assertEqual(schemas.assets("character", {"name": "Ada", "portrait": "p.png", "study": {
            "turnaround": "t", "details": [{"picture": "d.png"}, {"picture": "e.png", "caption": "E."}]}}),
            [(("portrait",), "p.png"), (("study", "turnaround"), "t"), (("study", "details", "0", "picture"), "d.png"),
             (("study", "details", "1", "picture"), "e.png")])
        self.assertEqual(schemas.assets("visuals", {"palette": {"colours": [{"name": "n", "rgb": "#000000"}]}}),
                         [])


class CoreSchemaTest(unittest.TestCase):
    def problem(self, data) -> str | None:
        return schemas.problem("core", "core.json", data)

    def test_a_whole_core_and_an_empty_one_are_fine(self):
        self.assertIsNone(self.problem({}))
        self.assertIsNone(self.problem({
            "title": "The Lost Lighthouse",
            "premise": "Film noir in a *lighthouse*.",
            "genre": "A noir mystery, played straight.",
            "tone": "Bleak, rain-soaked, quietly funny.",
            "cover": "assets/core/cover.png",
        }))

    def test_what_isnt_in_the_schema_is_refused(self):
        self.assertEqual(self.problem({"themes": "loss"}), "core.json must not contain {'themes'} properties")
        self.assertIsNotNone(self.problem({"title": ""}))

    def test_the_cover_is_an_asset(self):
        self.assertIsNotNone(self.problem({"cover": "cover.png"}))
        self.assertIsNone(self.problem({"cover": "assets/core/cover.png"}))


class StorySchemaTest(unittest.TestCase):
    def problem(self, data) -> str | None:
        return schemas.problem("story", "story.json", data)

    def test_a_whole_story_and_an_empty_one_are_fine(self):
        self.assertIsNone(self.problem({}))
        self.assertIsNone(self.problem({
            "outline": {
                "exposition": "Ada keeps a lighthouse no ship needs.",
                "inciting_event": "A ship runs aground.",
                "rising_action": "Its crew won't leave.",
                "dilemma": "The light, or the crew.",
                "climax": "She puts the light out.",
                "denouement": "The rock is quiet again.",
            },
            "world": {
                "description": "A rock in the fog.",
                "image": "assets/story/world/image.png",
                "type": "Realistic, with one ghost.",
                "time": "1912, the winter the light was automated.",
                "society": "The lighthouse board, far away, decides who keeps the light.",
                "rules": [
                    {"name": "The light holds the dead", "description": "While it turns, the drowned stay.",
                     "impact": "Ada can free the crew only by putting it out."},
                    {"name": "Fog lifts at dawn"},
                ],
            },
            "goal": "Leave the rock.",
            "conflict": "The fog, which never lifts.",
        }))
        self.assertIsNone(self.problem({"outline": {"climax": "She puts the light out."}}))

    def test_what_isnt_in_the_schema_is_refused(self):
        self.assertEqual(self.problem({"world": {"map": "x"}}),
                         "story.json: world must not contain {'map'} properties")
        self.assertEqual(self.problem({"outline": {"epilogue": "x"}}),
                         "story.json: outline must not contain {'epilogue'} properties")
        self.assertIsNotNone(self.problem({"chapters": []}))
        self.assertIsNotNone(self.problem({"world": {"atmosphere": "Damp."}}))
        self.assertEqual(self.problem({"world": {"rules": [{"description": "No name."}]}}),
                         "story.json: world.rules[0] must contain ['name'] properties")

    def test_the_worlds_picture_is_an_asset(self):
        self.assertIsNotNone(self.problem({"world": {"image": "world.png"}}))
        self.assertIsNone(self.problem({"world": {"image": "assets/story/world/image.png"}}))


class ChaptersSchemaTest(unittest.TestCase):
    def problem(self, data) -> str | None:
        return schemas.problem("chapters", "chapters.json", data)

    def test_chapters_in_order_each_with_an_id(self):
        self.assertIsNone(self.problem([]))
        self.assertIsNone(self.problem([
            {"id": "the-wreck", "title": "The Wreck", "synopsis": "Ada rows out. The crew won't come ashore.",
             "start": "Fog.", "goal": "Reach the ship.",
             "end": "The crew is ashore.", "stage": "inciting_event"},
            {"id": "ada-alone", "stage": "rising_action", "character_arc": "ada"},
            {"id": "ada-again", "character_arc": "ada"},
            {"id": "part-3"},
        ]))
        self.assertEqual(self.problem({}), "chapters.json must be array")
        self.assertEqual(self.problem([{"title": "The Wreck"}]), "chapters.json[0] must contain ['id'] properties")

    def test_an_id_is_lowercase_ascii_words_joined_by_hyphens(self):
        for id in ("The-Wreck", "the wreck", "the--wreck", "", "the_wreck"):
            self.assertIsNotNone(self.problem([{"id": id}]), id)

    def test_a_chapter_is_in_a_stage_and_may_advance_an_arc(self):
        for chapter in ({"stage": "epilogue"}, {"character_arc": ""}, {"advances": {"stage": "climax"}},
                        {"theme": "loss"}):
            self.assertIsNotNone(self.problem([{"id": "a", **chapter}]), chapter)
        for stage in ("exposition", "inciting_event", "rising_action", "dilemma", "climax", "denouement"):
            self.assertIsNone(self.problem([{"id": "a", "stage": stage}]), stage)

    def test_a_chapters_picture_is_an_asset(self):
        self.assertIsNotNone(self.problem([{"id": "a", "picture": "wreck.png"}]))
        self.assertIsNone(self.problem([{"id": "a", "picture": "assets/chapters/a/picture.png"}]))

    def test_the_stages_are_the_outlines(self):
        story = json.loads((schemas.SCHEMAS / "story.schema.json").read_text())
        chapters = json.loads((schemas.SCHEMAS / "chapters.schema.json").read_text())
        self.assertEqual(list(story["properties"]["outline"]["properties"]),
                         chapters["items"]["properties"]["stage"]["enum"])


class CharacterSchemaTest(unittest.TestCase):
    def problem(self, data) -> str | None:
        return schemas.problem("character", "characters/ada.json", data)

    def test_a_character_has_a_name_and_maybe_a_one_line_description(self):
        self.assertIsNone(self.problem({"name": "Ada"}))
        self.assertIsNone(self.problem({"name": "Ada", "description": "The cook, who visits by boat."}))
        self.assertEqual(self.problem({}), "characters/ada.json must contain ['name'] properties")
        self.assertEqual(self.problem({"name": ""}),
                         "characters/ada.json: name must be longer than or equal to 1 characters")

    def test_a_character_may_have_a_role(self):
        for role in ("protagonist", "major", "minor"):
            self.assertIsNone(self.problem({"name": "Ada", "role": role}), role)
        for role in ("supporting", "", None, True):
            self.assertIsNotNone(self.problem({"name": "Ada", "role": role}), role)

    def test_the_description_is_one_line(self):
        self.assertIsNotNone(self.problem({"name": "Ada", "description": "The cook.\nWho visits by boat."}))

    def test_who_they_are_in_groups_of_text(self):
        groups = {"identity": ("full_name", "other_names", "pronouns", "age", "origin", "occupation"),
                  "appearance": ("build", "look", "clothing", "features"),
                  "personality": ("traits", "values", "contradictions"),
                  "inner_life": ("want", "need", "fear", "wound", "false_belief", "secrets", "worldview"),
                  "background": ("family", "formative_events", "past"),
                  "abilities": ("strengths", "weaknesses"),
                  "arc": ("start", "end")}
        for group, fields in groups.items():
            self.assertIsNone(self.problem({"name": "Ada", group: {field: "Text." for field in fields}}), group)
            self.assertIsNone(self.problem({"name": "Ada", group: {}}), group)
            self.assertIsNotNone(self.problem({"name": "Ada", group: {"other": "Text."}}), group)
            self.assertIsNotNone(self.problem({"name": "Ada", group: "Text."}), group)
        self.assertIsNone(self.problem({"name": "Ada", "voice": "Text."}))

    def test_relationships_name_a_character_and_a_relation(self):
        self.assertIsNone(self.problem({"name": "Ada", "relationships": [
            {"character": "bo", "relation": "Her brother."}]}))
        for relationship in ({"character": "bo"}, {"relation": "Her brother."},
                             {"character": "", "relation": "Her brother."}, {"character": "bo", "relation": ""},
                             {"character": "bo", "relation": "Her brother.", "since": "always"}):
            self.assertIsNotNone(self.problem({"name": "Ada", "relationships": [relationship]}), relationship)

    def test_a_portrait_and_a_study_of_assets(self):
        self.assertIsNone(self.problem({"name": "Ada", "portrait": "assets/characters/ada/portrait.png", "study": {
            "turnaround": "assets/characters/ada/turnaround", "expressions": "assets/characters/ada/expressions.png",
            "poses": "assets/characters/ada/poses", "colours": "assets/characters/ada/colours.png",
            "details": [{"picture": "assets/characters/ada/locket.png", "caption": "Her locket."},
                        {"picture": "assets/characters/ada/boots.png"}]}}))
        for data in ({"portrait": "ada.png"}, {"study": {"turnaround": "ada.png"}}, {"study": {"sketches": "assets/a"}},
                     {"study": {"details": [{"caption": "Her locket."}]}},
                     {"study": {"details": [{"picture": "assets/a.png", "caption": ""}]}}):
            self.assertIsNotNone(self.problem({"name": "Ada", **data}), data)


class ItemSchemaTest(unittest.TestCase):
    def problem(self, data) -> str | None:
        return schemas.problem("item", "items/key.json", data)

    def test_an_item_has_a_name_and_maybe_a_description(self):
        self.assertIsNone(self.problem({"name": "the key"}))
        self.assertIsNone(self.problem({"name": "the key", "description": "Brass, *warm* from his pocket."}))
        self.assertEqual(self.problem({}), "items/key.json must contain ['name'] properties")
        self.assertIsNotNone(self.problem({"name": ""}))
        self.assertIsNotNone(self.problem({"name": "the key", "weight": 1}))

    def test_an_item_may_have_a_picture_among_the_assets(self):
        self.assertIsNone(self.problem({"name": "the key", "picture": "assets/items/key.png"}))
        self.assertIsNotNone(self.problem({"name": "the key", "picture": "key.png"}))
        self.assertEqual(schemas.assets("item", {"name": "the key", "picture": "assets/items/key.png"}),
                         [(("picture",), "assets/items/key.png")])


class PuzzlesSchemaTest(unittest.TestCase):
    def problem(self, data) -> str | None:
        return schemas.problem("puzzles", "puzzles/the-dark.json", data)

    def test_a_whole_chart_and_a_bare_one_are_fine(self):
        self.assertIsNone(self.problem({}))
        self.assertIsNone(self.problem({
            "start": {"gives": {"places": ["keepers-room"], "characters": ["bo"]}, "takes": {"items": ["oar"]}},
            "goal": "get-the-key",
            "puzzles": [
                {"id": "get-the-key", "name": "Get the key",
                 "needs": {"characters": ["bo"], "facts": ["letter-read"], "places": ["keepers-room"]},
                 "gives": {"items": ["key"]}, "takes": {"facts": ["letter-read"]},
                 "obstacle": "Locked.", "solution": "A promise.", "clues": "What he says.",
                 "motivation": "The dark.", "outcome": "She promises."},
                {"id": "bare", "name": "Bare"},
            ],
        }))

    def test_a_puzzle_has_an_id_and_a_name(self):
        for puzzle in ({"name": "A"}, {"id": "a"}, {"id": "A b", "name": "A"}, {"id": "a", "name": ""},
                       {"id": "a", "name": "A", "after": ["b"]}):
            self.assertIsNotNone(self.problem({"puzzles": [puzzle]}), puzzle)

    def test_conditions_are_lists_of_ids_by_kind_each_once(self):
        for needs in ({"items": "key"}, {"items": ["key", "key"]}, {"items": [""]}, {"exits": ["a"]}):
            self.assertIsNotNone(self.problem({"puzzles": [{"id": "a", "name": "A", "needs": needs}]}), needs)
        self.assertIsNotNone(self.problem({"start": {"needs": {"items": ["key"]}}}))

    def test_its_goal_is_a_puzzles_id_and_facts_are_files_of_their_own(self):
        self.assertIsNotNone(self.problem({"goal": "Not an id"}))
        self.assertIsNotNone(self.problem({"facts": {"letter-read": "Read."}}))


class RoomSchemaTest(unittest.TestCase):
    def problem(self, data) -> str | None:
        return schemas.problem("room", "rooms/kitchen.json", data)

    def test_a_room_has_a_name_and_a_place_and_maybe_exits_and_a_picture(self):
        self.assertIsNone(self.problem({"name": "Kitchen", "place": "house"}))
        self.assertIsNone(self.problem({"name": "Kitchen", "place": "house", "description": "Steam.",
                                        "exits": [{"to": "hall", "through": "the door", "side": "left"},
                                                  {"to": "yard", "side": "travel", "one_way": True}],
                                        "picture": "assets/rooms/kitchen.png"}))
        for data in ({"name": "Kitchen"}, {"place": "house"}, {"name": "", "place": "house"},
                     {"name": "K", "place": "house", "exits": [{"through": "the door"}]},
                     {"name": "K", "place": "house", "exits": [{"to": ""}]},
                     {"name": "K", "place": "house", "exits": [{"to": "hall", "side": "north"}]},
                     {"name": "K", "place": "house", "picture": "kitchen.png"}):
            self.assertIsNotNone(self.problem(data), data)

    def test_a_chapter_may_begin_in_a_room(self):
        self.assertIsNone(schemas.problem("puzzles", "puzzles/one.json", {"start": {"room": "kitchen"}}))
        self.assertIsNotNone(schemas.problem("puzzles", "puzzles/one.json", {"start": {"room": ""}}))


class FactSchemaTest(unittest.TestCase):
    def problem(self, data) -> str | None:
        return schemas.problem("fact", "facts/letter-read.json", data)

    def test_a_whole_fact_and_a_bare_one_are_fine(self):
        self.assertIsNone(self.problem({"name": "Letter read"}))
        self.assertIsNone(self.problem({"name": "Letter read", "says": "Bo has read his father's letter.",
                                        "kind": "mind", "about": {"character": "bo"}}))

    def test_a_fact_has_a_name_a_kind_of_four_and_is_about_one_thing(self):
        for data in ({}, {"name": ""}, {"name": "N", "says": ""}, {"name": "N", "kind": "rumour"},
                     {"name": "N", "about": {}}, {"name": "N", "about": {"character": "bo", "place": "jetty"}},
                     {"name": "N", "about": {"chapter": "one"}}, {"name": "N", "about": "bo"}):
            self.assertIsNotNone(self.problem(data), data)
        for kind in ("knowledge", "mind", "state", "event"):
            self.assertIsNone(self.problem({"name": "N", "kind": kind}), kind)


class PlaceSchemaTest(unittest.TestCase):
    def problem(self, data) -> str | None:
        return schemas.problem("place", "places/the-rock.json", data)

    def test_a_whole_place_and_a_bare_one_are_fine(self):
        self.assertIsNone(self.problem({"name": "The Rock"}))
        self.assertIsNone(self.problem({
            "name": "The Lamp Room",
            "description": "The top of the tower, *all glass*.\n\nWhere the keeper keeps watch.",
            "within": "the-tower",
            "senses": {"sight": "Glass.", "sound": "Wind.", "smell": "Paraffin.", "touch": "Cold brass.",
                       "temperature": "Freezing.", "mood": "Watchful."},
            "picture": "assets/places/the-lamp-room/picture.png",
            "gallery": [{"picture": "assets/places/the-lamp-room/gallery/1.png", "caption": "At night."},
                        {"picture": "assets/places/the-lamp-room/gallery/2.png"}],
        }))

    def test_a_place_has_a_name(self):
        self.assertEqual(self.problem({}), "places/the-rock.json must contain ['name'] properties")
        self.assertIsNotNone(self.problem({"name": ""}))

    def test_what_isnt_in_the_schema_is_refused(self):
        for place in ({"exits": ["north"]}, {"senses": {"taste": "Salt."}}, {"within": ""},
                      {"gallery": [{"caption": "No picture."}]}, {"gallery": [{"picture": "x.png"}]},
                      {"gallery": [{"picture": "assets/x.png", "caption": ""}]}, {"picture": "x.png"}):
            self.assertIsNotNone(self.problem({"name": "The Rock", **place}), place)

    def test_its_pictures_are_assets(self):
        data = {"name": "The Rock", "picture": "assets/a.png", "gallery": [{"picture": "assets/b.png"}]}
        self.assertEqual(schemas.assets("place", data), [(("picture",), "assets/a.png"),
                                                         (("gallery", "0", "picture"), "assets/b.png")])


class VisualsSchemaTest(unittest.TestCase):
    def problem(self, data) -> str | None:
        return schemas.problem("visuals", "visuals.json", data)

    def test_a_whole_art_direction_and_an_empty_one_are_fine(self):
        self.assertIsNone(self.problem({}))
        self.assertIsNone(self.problem({
            "direction": "Bleak washes of grey; the people in warm, outlined shapes against them.",
            "palette": {
                "description": "Greys by day, *one* warm light at night.",
                "colours": [{"name": "Fog", "rgb": "#8A9099"}, {"name": "Lamp", "rgb": "#f2b84b"}],
            },
            "influences": [
                {"name": "Early 20th-century etching", "takes": "hatching for shade"},
                {"name": "Woodcut"},
            ],
            "artwork": {"rendering": "Ink and grey wash on rough paper.",
                        "detail": "Faces finished, the rest sketched."},
        }))
        self.assertIsNone(self.problem({"artwork": {}}))

    def test_the_in_game_direction_has_pictures_animation_and_an_interface(self):
        self.assertIsNone(self.problem({"in_game": {
            "pictures": {"rendering": "Hard edges, no dither.", "detail": "Spent near what can be used.",
                         "colours": "Sixteen kept for the cast.", "rooms": "Low horizons.",
                         "characters": "A third of the room's height.", "items": "Icons seen from above.",
                         "special_screens": "Close-ups fill the screen."},
            "animation": "Few drawings, long holds.",
            "interface": {"screen": "A band under the room.", "verbs": "A panel.", "inventory": "Beside the verbs.",
                          "sentence": "Above the verbs.", "choices": "In the band, one per line.",
                          "look": "Quiet, the room's darkest colours."},
        }}))
        self.assertIsNone(self.problem({"in_game": {"pictures": {}, "interface": {}}}))

    def test_what_isnt_in_the_in_game_direction_is_refused(self):
        self.assertEqual(self.problem({"in_game": {"rooms": "Low horizons."}}),
                         "visuals.json: in_game must not contain {'rooms'} properties")
        self.assertEqual(self.problem({"in_game": {"interface": {"room_height": 144}}}),
                         "visuals.json: in_game.interface must not contain {'room_height'} properties")
        self.assertIsNotNone(self.problem({"in_game": {"animation": {"style": "Broad."}}}))
        self.assertIsNotNone(self.problem({"in_game": {"pictures": "Hard edges."}}))

    def test_what_isnt_in_the_schema_is_refused(self):
        self.assertEqual(self.problem({"rendering": "Painted."}),
                         "visuals.json must not contain {'rendering'} properties")
        self.assertIsNotNone(self.problem({"palette": "Greys."}))
        self.assertIsNotNone(self.problem({"palette": {"mood": "grey"}}))
        self.assertEqual(self.problem({"influences": [{"takes": "hatching"}]}),
                         "visuals.json: influences[0] must contain ['name'] properties")
        self.assertEqual(self.problem({"artwork": {"palette": "Greys."}}),
                         "visuals.json: artwork must not contain {'palette'} properties")
        self.assertIsNotNone(self.problem({"artwork": "Ink."}))

    def test_a_key_colour_has_a_name_and_an_rgb_value(self):
        for colour in ({"name": "Fog"}, {"rgb": "#8A9099"}, {"name": "", "rgb": "#8A9099"},
                       {"name": "Fog", "rgb": "8A9099"}, {"name": "Fog", "rgb": "#8A90"},
                       {"name": "Fog", "rgb": "#8A9099FF"}, {"name": "Fog", "rgb": "grey"}):
            self.assertIsNotNone(self.problem({"palette": {"colours": [colour]}}), colour)


if __name__ == "__main__":
    unittest.main()
