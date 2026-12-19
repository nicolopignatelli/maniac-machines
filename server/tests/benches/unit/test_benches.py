# SPDX-License-Identifier: GPL-3.0-or-later
"""maniac.benches: where a project's benches are, their records, capture
commands that can't run, and what a capture makes of what the engine says
(the engine runs the benches: tests/benches/fixtures)."""

import json
import tempfile
import unittest
from pathlib import Path

from maniac.benches import records
from maniac.benches.captures import TYPES, Capturing
from maniac.benches.records import Bench
from maniac.engine.runtime.playtest import ExpectationFailed


class RecordsTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.project = Path(tmp.name)
        for name in ("interface", "characters/massimo", "characters/nicolo"):
            folder = self.project / "benches" / name
            folder.mkdir(parents=True)
            (folder / "script.txt").write_text("wait_idle 300\n")
        (self.project / "benches" / "characters" / "notes.txt").write_text("not a bench")

    def test_a_bench_is_a_folder_with_a_script_named_by_its_path(self):
        found = records.benches(self.project)
        self.assertEqual([b.name for b in found], ["characters/massimo", "characters/nicolo", "interface"])
        massimo = found[0]
        self.assertEqual((massimo.aspect, massimo.subject), ("characters", "massimo"))
        self.assertEqual((found[2].aspect, found[2].subject), ("interface", None))
        self.assertEqual(massimo.out, self.project / "build" / "benches" / "characters" / "massimo")
        self.assertEqual(records.benches(self.project / "nowhere"), [])

    def test_a_record_is_outdated_once_its_benchs_files_change(self):
        bench = Bench(self.project, "interface")
        self.assertIsNone(records.read_record(bench))
        record = {"inputs": records.inputs(bench), "sdk": records.sdk_digest()}
        bench.out.mkdir(parents=True)
        (bench.out / records.RECORD).write_text(json.dumps(record))
        self.assertEqual(records.read_record(bench), record)
        self.assertFalse(records.outdated(bench, record))
        (bench.folder / "ui.scc").write_text("room Ui {}\n")
        self.assertTrue(records.outdated(bench, record))
        self.assertTrue(records.outdated(bench, {**record, "inputs": records.inputs(bench), "sdk": "older"}))


class CapturesTest(unittest.TestCase):
    def test_a_bench_captures_with_its_own_aspects_types_only(self):
        self.assertIn("state", TYPES["interface"])
        interface = Capturing(None, Path("."), "interface")   # type: ignore[arg-type]
        with self.assertRaisesRegex(ExpectationFailed, "captures with: capture state"):
            interface.command(["frame", "Idle"])
        with self.assertRaisesRegex(ExpectationFailed, "usage: capture state NAME"):
            interface.command(["state"])
        with self.assertRaisesRegex(ExpectationFailed, "a bench of music captures with: none"):
            Capturing(None, Path("."), "music").command(["state", "Idle"])   # type: ignore[arg-type]

    def test_a_state_whose_text_the_screen_cuts_is_kept_and_fails(self):
        class Game:
            def command(self, line):
                return {"ok": True}

            def state(self):
                slot = {"symbol": "Line", "id": 40, "mode": "visible", "rect": [200, 184, 120, 8], "clipped": True}
                return {"screen": {"w": 320, "h": 200, "main_top": 0, "main_h": 144}, "mouse": {"x": 0, "y": 0},
                        "flags": {"cursor": 0}, "verbs": [slot]}

        class Driver:
            game = Game()

        with tempfile.TemporaryDirectory() as d:
            c = Capturing(Driver(), Path(d), "interface")   # type: ignore[arg-type]
            with self.assertRaisesRegex(ExpectationFailed, "the screen's edge cuts the text of Line"):
                c.command(["state", "Idle"])
            self.assertEqual([e["name"] for e in c.entries], ["Idle"])
            self.assertIsNone(c.entries[0]["pointer"])


if __name__ == "__main__":
    unittest.main()
