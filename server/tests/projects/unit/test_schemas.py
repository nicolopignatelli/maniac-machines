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
            "cover": "art/cover.png",
        }))

    def test_what_isnt_in_the_schema_is_refused(self):
        self.assertEqual(self.problem({"themes": "loss"}), "core.json must not contain {'themes'} properties")
        self.assertIsNotNone(self.problem({"title": ""}))

    def test_the_cover_is_a_path_in_the_project(self):
        for path in ("/etc/cover.png", "../cover.png", "art/../../cover.png", ""):
            self.assertIsNotNone(self.problem({"cover": path}), path)
        for path in ("cover.png", "art/cover.png", "art/..cover.png"):
            self.assertIsNone(self.problem({"cover": path}), path)


class StorySchemaTest(unittest.TestCase):
    def problem(self, data) -> str | None:
        return schemas.problem("story", "story.json", data)

    def test_a_whole_story_and_an_empty_one_are_fine(self):
        self.assertIsNone(self.problem({}))
        self.assertIsNone(self.problem({
            "world": {"description": "A rock in the fog.", "image": "pictures/world.png"},
            "goal": "Leave the rock.",
        }))

    def test_what_isnt_in_the_schema_is_refused(self):
        self.assertEqual(self.problem({"world": {"map": "x"}}),
                         "story.json: world must not contain {'map'} properties")

    def test_the_worlds_picture_is_a_path_in_the_project(self):
        for path in ("/etc/world.png", "../world.png", "pictures/../../world.png", ""):
            self.assertIsNotNone(self.problem({"world": {"image": path}}), path)
        for path in ("world.png", "pictures/world.png", "pictures/..world.png"):
            self.assertIsNone(self.problem({"world": {"image": path}}), path)


class CharacterSchemaTest(unittest.TestCase):
    def problem(self, data) -> str | None:
        return schemas.problem("character", "characters/ada.json", data)

    def test_a_character_has_a_name_and_maybe_a_one_line_description(self):
        self.assertIsNone(self.problem({"name": "Ada"}))
        self.assertIsNone(self.problem({"name": "Ada", "description": "The cook, who visits by boat."}))
        self.assertEqual(self.problem({}), "characters/ada.json must contain ['name'] properties")
        self.assertEqual(self.problem({"name": ""}),
                         "characters/ada.json: name must be longer than or equal to 1 characters")

    def test_the_description_is_one_line(self):
        self.assertIsNotNone(self.problem({"name": "Ada", "description": "The cook.\nWho visits by boat."}))


if __name__ == "__main__":
    unittest.main()
