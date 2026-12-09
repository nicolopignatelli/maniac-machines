# SPDX-License-Identifier: GPL-3.0-or-later
"""maniac.engine.runtime.saves: where saves are kept and what they are called."""

import gzip
import struct
import tempfile
import unittest
from pathlib import Path

from maniac.engine.runtime import saves


def write_save(path: Path, name: str, compressed: bool = True) -> None:
    """A save file as ScummVM writes it: the header (ScummEngine's
    SaveGameHeader) and then the game state, gzipped when it has zlib."""
    data = struct.pack("<4sII32s", b"SCVM", 0, 120, name.encode("latin-1")) + b"state"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(gzip.compress(data) if compressed else data)


class GameDir:
    def __init__(self, root: Path, data: bytes = b"index"):
        self.dir = root / "game"
        self.dir.mkdir(exist_ok=True)
        (self.dir / "scummc6.000").write_bytes(data)
        (self.dir / "scummc6.001").write_bytes(b"resources")
        (self.dir / "symbols.json").write_text("{}")


class BuildIdTest(unittest.TestCase):
    def test_only_the_game_data_counts(self):
        with tempfile.TemporaryDirectory() as d:
            g = GameDir(Path(d))
            before = saves.build_id(g.dir)
            (g.dir / "symbols.json").write_text('{"changed": 1}')
            self.assertEqual(saves.build_id(g.dir), before)
            (g.dir / "scummc6.001").write_bytes(b"other resources")
            self.assertNotEqual(saves.build_id(g.dir), before)

    def test_saves_dir_is_per_build(self):
        with tempfile.TemporaryDirectory() as d:
            g = GameDir(Path(d))
            self.assertEqual(saves.saves_dir(g.dir), g.dir / "saves" / saves.build_id(g.dir))


class NamesTest(unittest.TestCase):
    def test_names_come_from_the_headers(self):
        with tempfile.TemporaryDirectory() as d:
            here = Path(d)
            write_save(here / "maniac.s01", "start")
            write_save(here / "maniac.s03", "before the door", compressed=False)
            (here / "maniac.s04").write_bytes(b"not a save")
            got = [(s.slot, s.name) for s in saves.list_saves(here)]
            self.assertEqual(got, [(1, "start"), (3, "before the door")])
            self.assertEqual(saves.find(here, "before the door").slot, 3)
            self.assertIsNone(saves.find(here, "nope"))

    def test_a_name_keeps_its_slot_and_new_ones_take_the_first_free(self):
        with tempfile.TemporaryDirectory() as d:
            here = Path(d)
            write_save(here / "maniac.s01", "start")
            (here / "maniac.s02").write_bytes(b"not a save, but the slot is taken")
            self.assertEqual(saves.slot_for(here, "start"), 1)
            self.assertEqual(saves.slot_for(here, "later"), 3)

    def test_names_must_fit_the_header(self):
        with tempfile.TemporaryDirectory() as d:
            for bad in ("", "x" * 32, "tab\there"):
                with self.assertRaises(saves.SaveError):
                    saves.slot_for(Path(d), bad)
            self.assertEqual(saves.slot_for(Path(d), "x" * 31), 1)

    def test_every_slot_taken(self):
        with tempfile.TemporaryDirectory() as d:
            here = Path(d)
            for slot in saves.SLOTS:
                write_save(saves.save_path(here, slot), f"s{slot}", compressed=False)
            with self.assertRaisesRegex(saves.SaveError, "every slot"):
                saves.slot_for(here, "one more")

    def test_saves_of_other_builds(self):
        with tempfile.TemporaryDirectory() as d:
            g = GameDir(Path(d), b"old data")
            write_save(saves.saves_dir(g.dir) / "maniac.s01", "start")
            (g.dir / "scummc6.000").write_bytes(b"new data")
            self.assertIsNone(saves.find(saves.saves_dir(g.dir), "start"))
            self.assertEqual(len(saves.in_other_builds(g.dir, "start")), 1)
            self.assertEqual(saves.in_other_builds(g.dir, "other"), [])


if __name__ == "__main__":
    unittest.main()
