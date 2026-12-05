# SPDX-License-Identifier: GPL-3.0-or-later
"""Harness logic that doesn't need a running engine."""

import tempfile
import unittest
from pathlib import Path

from maniac.__main__ import resolve_object
from maniac.bridge import BridgeError
from maniac.build import BuildError, build, charset_command


class FakeBridge:
    def __init__(self, names):
        self.objs = [{"id": i, "name": n} for i, n in names.items()]

    def state(self):
        return {"objects": self.objs}


class ResolveObjectTest(unittest.TestCase):
    b = FakeBridge({17: "cursor", 18: "the door", 19: "door bell", 20: "front window"})

    def test_ids_pass_through(self):
        self.assertEqual(resolve_object(self.b, "42"), 42)

    def test_exact_name_wins_over_substring(self):
        self.assertEqual(resolve_object(self.b, "door"), 18)  # not "door bell"
        self.assertEqual(resolve_object(self.b, "The Door"), 18)

    def test_unique_substring(self):
        self.assertEqual(resolve_object(self.b, "window"), 20)

    def test_ambiguous_and_missing_names_are_errors(self):
        with self.assertRaisesRegex(BridgeError, "ambiguous"):
            resolve_object(FakeBridge({1: "red key", 2: "blue key"}), "key")
        with self.assertRaisesRegex(BridgeError, "no object named"):
            resolve_object(self.b, "piano")


class BuildErrorsTest(unittest.TestCase):
    def test_game_without_scripts(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(BuildError, "scan"):
                build(Path(d), Path(d) / "out")

    def test_missing_charset_explains_how_to_make_one(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(BuildError) as cm:
                charset_command("text", [Path(d)])
            self.assertIn("make_charset", str(cm.exception))


if __name__ == "__main__":
    unittest.main()
