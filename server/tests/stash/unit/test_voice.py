# SPDX-License-Identifier: GPL-3.0-or-later
"""maniac.stash.voice and maniac.engine.build.lines: voices, their names, and
recordings over eSpeak NG."""

import tempfile
import unittest
from pathlib import Path

from maniac.engine.build import lines
from maniac.engine.resources import sound
from maniac.stash import voice
from maniac.stash.voice import Voice, VoiceError, Voicing


def hum(*parts) -> sound.Wave:
    """Syllables and pauses, in seconds: (sound, 0.3), (silence, 0.2), ..."""
    w = sound.silence(0.0, voice.RATE)
    for loud, seconds in parts:
        w = w + (sound.tone(140, seconds, shape="triangle", rate=voice.RATE).gain(0.7) if loud
                 else sound.silence(seconds, voice.RATE))
    return w


class VoiceSettingsTest(unittest.TestCase):
    def test_settings_are_checked(self):
        Voice("en-gb", variant="grandpa", pitch=0, speed=450)
        for bad in (dict(language="English"), dict(pitch=100), dict(speed=79), dict(variant="a b")):
            with self.assertRaises(VoiceError):
                Voice(**bad)

    def test_describe(self):
        self.assertEqual(Voice().describe(), "en")
        self.assertEqual(Voice("de", "m3", pitch=40, speed=120).describe(), "de+m3, pitch 40, speed 120")

    def test_espeak_knows_the_language_and_variant(self):
        voice.check(Voice("en-gb", variant="grandpa"))
        with self.assertRaisesRegex(VoiceError, "no language 'xx'"):
            voice.check(Voice("xx"))
        # eSpeak NG would speak an unknown variant in the language's voice.
        with self.assertRaisesRegex(VoiceError, "no voice variant 'nobody'"):
            voice.check(Voice("en", variant="nobody"))


class LineIdTest(unittest.TestCase):
    def test_speaker_first_words_and_a_hash(self):
        self.assertEqual(voice.line_id("gardener", "Here."), "gardener_here_f17d")
        long = voice.line_id("hero", "Water the roses. The key is with me. - G.")
        self.assertTrue(long.startswith("hero_water_the_roses_the_key_"))
        self.assertTrue(long.replace("_", "").isalnum())

    def test_a_changed_text_is_another_line(self):
        self.assertNotEqual(voice.line_id("hero", "Mind the roses!"), voice.line_id("hero", "Mind the roses."))
        self.assertNotEqual(voice.line_id("hero", "Hi."), voice.line_id("gardener", "Hi."))


class SynthesisTest(unittest.TestCase):
    def test_espeak_speaks_the_same_every_time(self):
        a = voice.synthesize("Mind the roses!", Voice("en-gb", pitch=35))
        b = voice.synthesize("Mind the roses!", Voice("en-gb", pitch=35))
        self.assertEqual(a, b)
        self.assertEqual(a.rate, voice.RATE)
        self.assertAlmostEqual(a.peak, voice.PEAK)
        self.assertGreater(a.seconds, 0.5)
        self.assertNotEqual(voice.synthesize("Mind the roses!", Voice("en-gb", pitch=70)), a)


class VoicingTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.out = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_recordings_espeak_or_text_only(self):
        sound.save_wav(hum((1, 0.3), (0, 0.2), (1, 0.3)), self.out / "voices" / "gardener_here_f17d.wav")
        sound.save_wav(hum((1, 0.2)), self.out / "voices" / "nobody_says_this_0000.wav")
        v = Voicing(self.out)
        recorded = v.line("gardener", None, "Here.")         # a recording needs no voice
        self.assertEqual((recorded.source, recorded.mouth), ("recording", [(0, 18), (30, 48)]))
        self.assertEqual(recorded.symbol, "voice_gardener_here_f17d")
        self.assertTrue((self.out / recorded.file).is_file())
        spoken = v.line("gardener", Voice("en-gb"), "Thank you!")
        self.assertEqual(spoken.source, "espeak")
        self.assertIs(v.line("gardener", Voice("en-gb"), "Thank you!"), spoken)
        self.assertIsNone(v.line("hero", None, "Locked."))   # no recording, no voice
        self.assertEqual(v.unused_recordings(), ["voices/nobody_says_this_0000.wav"])

        v.save()
        saved = {ln["id"]: ln for ln in lines.load(self.out)}
        self.assertEqual(saved["gardener_here_f17d"]["times"], recorded.times)
        self.assertEqual(saved[spoken.id]["source"], "espeak")
        self.assertIsNone(saved[voice.line_id("hero", "Locked.")]["source"])
        self.assertEqual(lines.load(self.out / "nowhere"), [])

    def test_a_recording_must_be_heard(self):
        sound.save_wav(sound.silence(0.5), self.out / "voices" / "hero_locked_e7ea.wav")
        with self.assertRaisesRegex(VoiceError, "silent"):
            Voicing(self.out).line("hero", None, "Locked.")


if __name__ == "__main__":
    unittest.main()
