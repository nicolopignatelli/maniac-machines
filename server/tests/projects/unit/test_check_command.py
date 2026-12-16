# SPDX-License-Identifier: GPL-3.0-or-later
"""`maniac check`: what is wrong with a project, in its folder or given by
it, until nothing is; and nothing outside a Studio home is a project."""

import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from maniac.studio.home import link
from maniac.toolchain import ROOT

MANIAC = ROOT / "tools" / "maniac"


class CheckCommandTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name) / "home"
        link(self.home)
        self.folder = self.home / "night-shift"
        self.folder.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def check(self, *args: str, cwd: Path | None = None) -> tuple[int, dict]:
        proc = subprocess.run([MANIAC, "check", *args], cwd=cwd, capture_output=True, text=True, timeout=30)
        return proc.returncode, json.loads(proc.stdout)

    def test_in_a_projects_folder_it_says_whats_wrong_until_nothing_is(self):
        self.assertEqual(self.check(cwd=self.folder), (0, {"ok": True, "problems": []}))
        (self.folder / "story.json").write_text(json.dumps({"goal": 1}))
        self.assertEqual(self.check(cwd=self.folder),
                         (1, {"ok": False, "problems": ["story.json: goal must be string"]}))
        (self.folder / "story.json").write_text(json.dumps({"goal": "Get through the night."}))
        self.assertEqual(self.check(cwd=self.folder), (0, {"ok": True, "problems": []}))

    def test_a_project_given_by_its_folder(self):
        (self.folder / "core.json").write_text("{")
        for args, cwd in ((["--project", "night-shift"], self.home), (["--project", str(self.folder)], None)):
            code, reply = self.check(*args, cwd=cwd)
            self.assertEqual((code, reply["ok"]), (1, False))
            self.assertTrue(reply["problems"][0].startswith("core.json can't be read"))

    def test_a_folder_whose_name_wont_do_as_a_codename(self):
        (self.home / "Night Shift").mkdir()
        code, reply = self.check("--project", "Night Shift", cwd=self.home)
        self.assertEqual((code, reply["ok"]), (1, False))
        self.assertIn("won't do as a codename", reply["problems"][0])

    def test_outside_a_project_is_an_error(self):
        elsewhere = Path(self.tmp.name) / "elsewhere" / "night-shift"
        elsewhere.mkdir(parents=True)
        for cwd in (self.home, self.home / "schemas", elsewhere):
            code, reply = self.check(cwd=cwd)
            self.assertEqual((code, reply["ok"]), (1, False), cwd)
            self.assertIn("is not a project's folder", reply["error"])
        code, reply = self.check("--project", "day-shift", cwd=self.home)
        self.assertEqual((code, reply["ok"]), (1, False))



class PuzzlesCommandTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name) / "home"
        link(self.home)
        self.folder = self.home / "night-shift"
        self.folder.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def puzzles(self, *args: str, cwd: Path | None = None) -> tuple[int, dict]:
        proc = subprocess.run([MANIAC, "puzzles", *args], cwd=cwd, capture_output=True, text=True, timeout=30)
        return proc.returncode, json.loads(proc.stdout)

    def test_it_maps_a_projects_puzzles_chapter_by_chapter(self):
        self.assertEqual(self.puzzles(cwd=self.folder), (0, {"ok": True, "chapters": []}))
        (self.folder / "chapters.json").write_text(json.dumps([{"id": "one"}]))
        (self.folder / "places").mkdir()
        (self.folder / "places" / "jetty.json").write_text(json.dumps({"name": "Jetty"}))
        (self.folder / "puzzles").mkdir()
        (self.folder / "puzzles" / "one.json").write_text(json.dumps({
            "start": {"gives": {"places": ["jetty"]}}, "goal": "a",
            "puzzles": [{"id": "a", "name": "A", "needs": {"places": ["jetty"]}}]}))
        code, reply = self.puzzles("--project", "night-shift", cwd=self.home)
        self.assertEqual(code, 0)
        self.assertEqual(reply["chapters"][0]["puzzles"],
                         [{"id": "a", "after": [], "start": True, "goal": True, "event": False, "solved": "always"}])

    def test_outside_a_project_is_an_error(self):
        code, reply = self.puzzles(cwd=self.home)
        self.assertEqual((code, reply["ok"]), (1, False))
        self.assertIn("is not a project's folder", reply["error"])


if __name__ == "__main__":
    unittest.main()


class LayoutCommandTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name) / "home"
        link(self.home)
        self.folder = self.home / "night-shift"
        (self.folder / "rooms").mkdir(parents=True)
        (self.folder / "places").mkdir()
        (self.folder / "places" / "house.json").write_text(json.dumps({"name": "House"}))

    def tearDown(self):
        self.tmp.cleanup()

    def layout(self, *args: str) -> tuple[int, dict]:
        proc = subprocess.run([MANIAC, "layout", *args], cwd=self.folder, capture_output=True, text=True, timeout=30)
        return proc.returncode, json.loads(proc.stdout)

    def test_it_draws_a_rooms_layout(self):
        floor = [{"id": "floor", "corners": [[0, 0.6], [1, 0.6], [1, 1], [0, 1]]}]
        (self.folder / "rooms" / "kitchen.json").write_text(json.dumps(
            {"name": "Kitchen", "place": "house", "layout": {"screens": 1, "floor": floor}}))
        out = Path(self.tmp.name) / "kitchen.png"
        self.assertEqual(self.layout("kitchen", "--out", str(out)), (0, {"ok": True, "file": str(out)}))
        self.assertTrue(out.is_file())

    def test_a_room_without_layout_or_no_room_is_an_error(self):
        (self.folder / "rooms" / "hall.json").write_text(json.dumps({"name": "Hall", "place": "house"}))
        self.assertEqual(self.layout("hall"), (1, {"ok": False, "error": "rooms/hall.json has no layout yet"}))
        self.assertEqual(self.layout("cellar"),
                         (1, {"ok": False, "error": "there is no room cellar (rooms/cellar.json)"}))
