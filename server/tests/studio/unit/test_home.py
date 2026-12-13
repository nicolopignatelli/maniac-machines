# SPDX-License-Identifier: GPL-3.0-or-later
"""The Studio's home: the links agents find in it, the skills linked for an
agent that asks, and which home a command acts on."""

import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from maniac.projects.files import ProjectFiles
from maniac.studio import home as studio_home
from maniac.studio.home import AGENTS, SKILLS, command_home, is_home, link, link_skills_for, links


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

    def linked(self) -> dict[str, Path]:
        """The home's links, by their path in it."""
        return {str(p.relative_to(self.home)): Path(os.readlink(p)) for p in self.home.rglob("*") if p.is_symlink()}

    def test_the_home_gets_the_guide_the_command_line_the_schemas_and_the_skills(self):
        self.assertEqual(link(self.home), [])
        self.assertEqual(self.linked(), links())
        self.assertTrue(all(target.exists() for target in links().values()))
        self.assertIn(".agents/skills/start-a-game", links())
        self.assertFalse((self.home / ".claude").exists())   # only for an agent that asks
        self.assertTrue((self.home / ".agents" / "skills" / "start-a-game" / "SKILL.md").is_file())
        self.assertTrue((self.home / "schemas" / "core.schema.json").is_file())
        self.assertTrue(is_home(self.home))

    def test_skills_the_studio_no_longer_has_go_and_the_users_own_stay(self):
        link(self.home)
        skills = self.home / ".agents" / "skills"
        (skills / "retired").symlink_to(SKILLS / "retired")
        (skills / "mine").mkdir()
        (skills / "mine" / "SKILL.md").write_text("my own skill")
        self.assertEqual(link(self.home), [])
        studios = sorted(p.name for p in SKILLS.iterdir() if (p / "SKILL.md").is_file())
        self.assertEqual(sorted(p.name for p in skills.iterdir()), sorted(["mine", *studios]))

    def test_an_agent_that_asks_gets_its_folder_linked_to_the_skills(self):
        self.assertEqual(link_skills_for(self.home, "claude"), (".claude/skills", []))
        self.assertEqual(Path(os.readlink(self.home / ".claude" / "skills")), Path("../.agents/skills"))
        self.assertTrue((self.home / ".claude" / "skills" / "start-a-game" / "SKILL.md").is_file())
        self.assertEqual(link_skills_for(self.home, "claude"), (".claude/skills", []))   # again: nothing to do
        self.assertEqual(set(AGENTS), {"claude"})

    def test_links_leading_elsewhere_are_mended(self):
        self.home.mkdir()
        (self.home / "AGENTS.md").symlink_to("/moved/away/server/home/AGENTS.md")   # left dangling by a move
        (self.home / "maniac").symlink_to(self.home)
        self.assertEqual(link(self.home), [])
        self.assertEqual(self.linked(), links())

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

    def test_it_links_the_skills_for_an_agent_in_its_home(self):
        elsewhere = Path(self.tmp.name) / "elsewhere"
        self.assertEqual(run(["./maniac", "skills", "claude"], self.home, {"MANIAC_HOME": str(elsewhere)}),
                         {"ok": True, "linked": ".claude/skills", "warnings": []})
        self.assertTrue((self.home / ".claude" / "skills").is_symlink())
        self.assertFalse(elsewhere.exists())

    def test_it_works_from_inside_a_project(self):
        (self.home / "night-shift").mkdir()
        self.assertEqual(run(["../maniac", "check"], self.home / "night-shift"), {"ok": True, "problems": []})

    def test_a_project_folder_doesnt_shadow_the_command_lines_modules(self):
        # A project with the codename "json" is a folder "json" in the home, where commands run.
        (self.home / "json").mkdir()
        (self.home / "json" / "__init__.py").write_text("raise SystemExit('shadowed')")
        self.assertEqual(run(["./maniac", "check", "--project", "json"], self.home), {"ok": True, "problems": []})


if __name__ == "__main__":
    unittest.main()
