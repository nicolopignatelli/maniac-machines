# SPDX-License-Identifier: GPL-3.0-or-later
"""The Studio's home: the links agents find in it, and which home a command
acts on."""

import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from maniac.projects.files import ProjectFiles
from maniac.studio import home as studio_home
from maniac.studio.home import LINKS, command_home, is_home, link


def run(cmd: list, cwd: Path, env: dict | None = None) -> dict:
    """A command line run, its JSON output."""
    environ = {k: v for k, v in os.environ.items() if k not in ("MANIAC_HOME", studio_home.LINKED_FROM)}
    proc = subprocess.run(cmd, cwd=cwd, env={**environ, **(env or {})}, capture_output=True, text=True, timeout=30)
    return json.loads(proc.stdout)


class LinksTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name) / "home"

    def tearDown(self):
        self.tmp.cleanup()

    def test_the_home_gets_the_guide_and_the_command_line(self):
        self.assertEqual(link(self.home), [])
        self.assertEqual({p.name: Path(os.readlink(p)) for p in self.home.iterdir()}, LINKS)
        self.assertTrue(all(target.is_file() for target in LINKS.values()))
        self.assertTrue(is_home(self.home))

    def test_links_leading_elsewhere_are_mended(self):
        self.home.mkdir()
        (self.home / "AGENTS.md").symlink_to("/moved/away/server/home/AGENTS.md")   # left dangling by a move
        (self.home / "maniac").symlink_to(self.home)
        self.assertEqual(link(self.home), [])
        self.assertEqual({p.name: Path(os.readlink(p)) for p in self.home.iterdir()}, LINKS)

    def test_a_file_of_the_users_is_left_alone(self):
        self.home.mkdir()
        (self.home / "AGENTS.md").write_text("my own notes")
        problems = link(self.home)
        self.assertEqual(len(problems), 1)
        self.assertIn("AGENTS.md is not the Studio's link", problems[0])
        self.assertEqual((self.home / "AGENTS.md").read_text(), "my own notes")
        self.assertTrue((self.home / "maniac").is_symlink())
        self.assertFalse(is_home(self.home))

    def test_the_links_are_not_projects(self):
        link(self.home)
        self.assertEqual(ProjectFiles(self.home).all(), [])


class CommandHomeTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name) / "home"
        link(self.home)

    def tearDown(self):
        self.tmp.cleanup()

    def test_the_home_given_comes_first(self):
        other = Path(self.tmp.name) / "other"
        with mock.patch.dict(os.environ, {studio_home.LINKED_FROM: str(self.home), "MANIAC_HOME": "/elsewhere"}):
            self.assertEqual(command_home(other), other)

    def test_then_the_home_whose_link_ran_the_command(self):
        with mock.patch.dict(os.environ, {studio_home.LINKED_FROM: str(self.home), "MANIAC_HOME": "/elsewhere"}):
            self.assertEqual(command_home(), self.home)

    def test_a_link_elsewhere_is_not_a_home(self):
        with mock.patch.dict(os.environ, {studio_home.LINKED_FROM: self.tmp.name, "MANIAC_HOME": "/elsewhere"}):
            self.assertEqual(command_home(), Path("/elsewhere"))

    def test_then_the_configured_home(self):
        with mock.patch.dict(os.environ, {"MANIAC_HOME": "/elsewhere"}):
            os.environ.pop(studio_home.LINKED_FROM, None)
            self.assertEqual(command_home(), Path("/elsewhere"))


class ThroughTheLinkTest(unittest.TestCase):
    """The command line as an agent runs it: through the home's link."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name) / "home"
        link(self.home)

    def tearDown(self):
        self.tmp.cleanup()

    def test_it_acts_on_its_home(self):
        elsewhere = Path(self.tmp.name) / "elsewhere"
        out = run(["./maniac", "projects", "create", "Night Shift"], self.home, {"MANIAC_HOME": str(elsewhere)})
        self.assertEqual(out, {"ok": True, "project": {"id": "night-shift", "name": "Night Shift"}})
        self.assertTrue((self.home / "night-shift" / "project.json").is_file())
        self.assertFalse(elsewhere.exists())

    def test_it_works_from_inside_a_project(self):
        run(["./maniac", "projects", "create", "Night Shift"], self.home)
        out = run(["../maniac", "projects", "list"], self.home / "night-shift")
        self.assertEqual(out, {"ok": True, "projects": [{"id": "night-shift", "name": "Night Shift"}]})

    def test_a_project_folder_doesnt_shadow_the_command_lines_modules(self):
        # A project named "JSON" has a folder "json" in the home, where commands run.
        run(["./maniac", "projects", "create", "JSON"], self.home)
        (self.home / "json" / "__init__.py").write_text("raise SystemExit('shadowed')")
        self.assertEqual(run(["./maniac", "projects", "list"], self.home)["projects"], [{"id": "json", "name": "JSON"}])


if __name__ == "__main__":
    unittest.main()
