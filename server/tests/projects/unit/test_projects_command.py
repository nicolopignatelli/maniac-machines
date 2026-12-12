# SPDX-License-Identifier: GPL-3.0-or-later
"""`maniac projects`: the projects from the command line, and creating them
from several processes at once."""

import json
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

from maniac.projects.files import ProjectFiles
from maniac.toolchain import ROOT

MANIAC = ROOT / "tools" / "maniac"


class ProjectsCommandTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name) / "home"

    def tearDown(self):
        self.tmp.cleanup()

    def command(self, *args: str) -> list:
        return [MANIAC, "projects", "--home", self.home, *args]

    def run_command(self, *args: str) -> tuple[int, dict]:
        proc = subprocess.run(self.command(*args), capture_output=True, text=True, timeout=30)
        return proc.returncode, json.loads(proc.stdout)

    def test_create_then_list(self):
        self.assertEqual(self.run_command("list"), (0, {"ok": True, "projects": []}))
        self.assertEqual(self.run_command("create", " The Lost  Lighthouse "),
                         (0, {"ok": True, "project": {"id": "the-lost-lighthouse", "name": "The Lost Lighthouse"}}))
        self.assertEqual(self.run_command("list"),
                         (0, {"ok": True, "projects": [{"id": "the-lost-lighthouse", "name": "The Lost Lighthouse"}]}))

    def test_a_name_that_wont_do_is_an_error(self):
        self.run_command("create", "Night Shift")
        self.assertEqual(self.run_command("create", "NIGHT SHIFT"),
                         (1, {"ok": False, "error": "there is already a project named 'Night Shift'"}))
        self.assertEqual(self.run_command("create", "  "), (1, {"ok": False, "error": "a project needs a name"}))

    def test_creating_waits_for_the_home_another_process_holds(self):
        files = ProjectFiles(self.home)
        with files.lock():
            proc = subprocess.Popen(self.command("create", "Night Shift"), stdout=subprocess.PIPE, text=True)
            time.sleep(0.5)
            self.assertIsNone(proc.poll(), "created while another process held the home")
            self.assertEqual(files.all(), [])
        out, _ = proc.communicate(timeout=30)
        self.assertEqual(json.loads(out)["project"]["id"], "night-shift")


if __name__ == "__main__":
    unittest.main()
