# SPDX-License-Identifier: GPL-3.0-or-later
"""maniac.engine.build.settings: what a built game says about running it; and what the
session makes of its music setting."""

import tempfile
import unittest
from pathlib import Path

from maniac.engine.build import settings
from maniac.engine.runtime.session import music_config
from maniac.toolchain import SOUNDFONT


class SettingsTest(unittest.TestCase):
    def test_defaults_and_round_trip(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(settings.load(Path(d)), {"music": "adlib"})  # a game built without a story
            settings.save(Path(d), {"music": "gm"})
            self.assertEqual(settings.load(Path(d)), {"music": "gm"})

    def test_checked(self):
        with self.assertRaisesRegex(settings.SettingsError, "music 'midi': one of adlib, gm"):
            settings.check({"music": "midi"})
        with self.assertRaisesRegex(settings.SettingsError, "unknown settings: speed"):
            settings.check({"speed": 2})


class MusicConfigTest(unittest.TestCase):
    def test_adlib_is_pinned_to_the_nuked_emulator(self):
        self.assertEqual(music_config("adlib"), {"music_driver": "adlib", "opl_driver": "nuked"})

    @unittest.skipUnless(SOUNDFONT.is_file(), "needs the toolchain (tools/bootstrap)")
    def test_gm_plays_on_fluidlite_with_the_toolchains_soundfont(self):
        self.assertEqual(music_config("gm"), {"music_driver": "fluidsynth", "soundfont": str(SOUNDFONT)})


if __name__ == "__main__":
    unittest.main()
