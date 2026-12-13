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
        (self.folder / "narrative.json").write_text(json.dumps({"goal": 1}))
        self.assertEqual(self.check(cwd=self.folder),
                         (1, {"ok": False, "problems": ["narrative.json: goal must be string"]}))
        (self.folder / "narrative.json").write_text(json.dumps({"goal": "Get through the night."}))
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


if __name__ == "__main__":
    unittest.main()
