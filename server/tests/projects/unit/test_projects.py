# SPDX-License-Identifier: GPL-3.0-or-later
"""Projects: names and ids, their files, listing and creating them, and how
the list's changes are told."""

import json
import os
import tempfile
import unittest
from pathlib import Path

from maniac.projects import services
from maniac.projects.events import ProjectsScope
from maniac.projects.files import MANIFEST, ProjectFiles
from maniac.projects.model import (
    MAX_NAME,
    BrokenProject,
    InvalidName,
    NameTaken,
    Project,
    changes,
    clean_name,
    new_id,
    slug,
)


class NamesTest(unittest.TestCase):
    def test_a_name_is_kept_trimmed_with_single_spaces(self):
        self.assertEqual(clean_name("  The   Lost\tLighthouse \n"), "The Lost Lighthouse")

    def test_a_name_must_have_something_in_it(self):
        for name in ("", "   ", "\n\t"):
            with self.assertRaises(InvalidName):
                clean_name(name)

    def test_a_name_has_a_maximum_length(self):
        clean_name("x" * MAX_NAME)
        with self.assertRaises(InvalidName):
            clean_name("x" * (MAX_NAME + 1))

    def test_a_name_has_no_control_characters(self):
        with self.assertRaises(InvalidName):
            clean_name("Bell\x07")


class IdsTest(unittest.TestCase):
    def test_an_id_is_the_name_in_lowercase_ascii_words(self):
        self.assertEqual(slug("The Lost Lighthouse"), "the-lost-lighthouse")
        self.assertEqual(slug("Café Noir: Part II!"), "cafe-noir-part-ii")
        self.assertEqual(slug("  --Ünder__score--  "), "under-score")

    def test_a_name_without_ascii_letters_or_digits_still_gets_an_id(self):
        self.assertEqual(slug("灯台"), "project")

    def test_an_id_already_taken_is_numbered(self):
        self.assertEqual(new_id("My Game", set()), "my-game")
        self.assertEqual(new_id("My Game!", {"my-game"}), "my-game-2")
        self.assertEqual(new_id("my game?", {"my-game", "my-game-2"}), "my-game-3")


class FilesTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name) / "home"
        self.files = ProjectFiles(self.home)

    def tearDown(self):
        self.tmp.cleanup()

    def project(self, folder: str, manifest: str | None) -> Path:
        path = self.home / folder
        path.mkdir(parents=True)
        if manifest is not None:
            (path / MANIFEST).write_text(manifest)
        return path

    def test_no_home_no_projects(self):
        self.assertEqual(self.files.all(), [])

    def test_every_visible_folder_is_a_project(self):
        self.project("b", json.dumps({"name": "Beta"}))
        self.project("a", json.dumps({"name": "alpha"}))
        self.project(".git", None)
        (self.home / "notes.txt").write_text("not a project")
        self.assertEqual(self.files.all(), [Project("a", "alpha"), Project("b", "Beta")])

    def test_a_folder_whose_manifest_is_wrong_is_a_broken_project(self):
        self.project("missing", None)
        self.project("garbled", "{not json")
        self.project("nameless", json.dumps({"title": "Oops"}))
        self.project("blank", json.dumps({"name": "  "}))
        self.project("listed", json.dumps(["name"]))
        self.project("fine", json.dumps({"name": "Fine"}))
        listed = self.files.all()
        self.assertEqual(listed[0], Project("fine", "Fine"))
        broken = {p.id: p.problem for p in listed[1:]}
        self.assertTrue(all(isinstance(p, BrokenProject) for p in listed[1:]))
        self.assertEqual(list(broken), ["blank", "garbled", "listed", "missing", "nameless"])
        self.assertEqual(broken["missing"], "project.json is missing")
        self.assertTrue(broken["garbled"].startswith("project.json can't be read"))
        self.assertEqual(broken["nameless"], "project.json has no name")

    def test_creating_makes_the_folder_and_its_manifest_and_nothing_else(self):
        self.files.create(Project("the-lighthouse", "The Lighthouse"))
        self.assertEqual(os.listdir(self.home), ["the-lighthouse"])
        folder = self.home / "the-lighthouse"
        self.assertEqual(os.listdir(folder), [MANIFEST])
        self.assertEqual(json.loads((folder / MANIFEST).read_text()), {"name": "The Lighthouse"})

    def test_created_files_follow_the_umask(self):
        old = os.umask(0o022)
        try:
            self.files.create(Project("p", "P"))
        finally:
            os.umask(old)
        self.assertEqual((self.home / "p").stat().st_mode & 0o777, 0o755)
        self.assertEqual((self.home / "p" / MANIFEST).stat().st_mode & 0o777, 0o644)

    def test_creating_over_an_existing_folder_fails(self):
        self.project("taken", None)
        with self.assertRaises(FileExistsError):
            self.files.create(Project("taken", "Taken"))
        self.assertEqual(sorted(os.listdir(self.home)), ["taken"])

    def test_taken_names_ignore_case(self):
        self.project("My-Game", None)
        (self.home / "notes").write_text("")
        self.assertEqual(self.files.taken(), {"my-game", "notes"})


class ServicesTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.files = ProjectFiles(Path(self.tmp.name) / "home")

    def tearDown(self):
        self.tmp.cleanup()

    def test_a_created_project_is_listed(self):
        project = services.create_project(self.files, "  The Lost  Lighthouse ")
        self.assertEqual(project, Project("the-lost-lighthouse", "The Lost Lighthouse"))
        self.assertEqual(services.list_projects(self.files), [project])

    def test_names_are_unique_ignoring_case(self):
        services.create_project(self.files, "Night Shift")
        with self.assertRaisesRegex(NameTaken, "'Night Shift'"):
            services.create_project(self.files, "NIGHT  shift")

    def test_different_names_with_the_same_id_get_numbered_ids(self):
        first = services.create_project(self.files, "Night Shift")
        second = services.create_project(self.files, "Night Shift!")
        self.assertEqual((first.id, second.id), ("night-shift", "night-shift-2"))

    def test_an_invalid_name_creates_nothing(self):
        with self.assertRaises(InvalidName):
            services.create_project(self.files, "   ")
        self.assertEqual(services.list_projects(self.files), [])


class ChangesTest(unittest.TestCase):
    def test_projects_added_changed_and_removed(self):
        before = {"a": Project("a", "A"), "b": Project("b", "B"), "c": Project("c", "C")}
        after = {"a": Project("a", "A"), "b": Project("b", "Bee"), "d": BrokenProject("d", "project.json is missing")}
        self.assertEqual([(c.event, c.to_json()) for c in changes(before, after)], [
            ("project.changed", {"project": {"id": "b", "name": "Bee"}}),
            ("project.removed", {"id": "c"}),
            ("project.added", {"project": {"id": "d", "problem": "project.json is missing"}}),
        ])

    def test_no_change_no_events(self):
        state = {"a": Project("a", "A")}
        self.assertEqual(changes(state, dict(state)), [])

    def test_the_scope_starts_with_the_whole_list_by_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            files = ProjectFiles(Path(tmp))
            services.create_project(files, "zebra")
            services.create_project(files, "Aardvark")
            scope = ProjectsScope(files)
            self.assertEqual(scope.snapshot(scope.state()), ("projects", {"projects": [
                {"id": "aardvark", "name": "Aardvark"}, {"id": "zebra", "name": "zebra"}]}))
            self.assertEqual(scope.watched(), [Path(tmp), Path(tmp) / "aardvark", Path(tmp) / "zebra"])


if __name__ == "__main__":
    unittest.main()
