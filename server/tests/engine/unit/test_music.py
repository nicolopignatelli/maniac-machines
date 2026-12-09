# SPDX-License-Identifier: GPL-3.0-or-later
"""maniac.engine.resources.music: tunes as MIDI files, and preparing MIDI files for iMUSE."""

import struct
import subprocess
import tempfile
import unittest
from pathlib import Path

from maniac.engine.resources import music
from maniac.toolchain import BIN


def notes(data: bytes) -> list[tuple[int, int, int, int]]:
    """(tick, status, key, velocity) of every note event, from read_midi."""
    _, events, _ = music.read_midi(data)
    return [(t, d[0], d[1], d[2]) for t, d in events if d[0] & 0xE0 == 0x80]


class NotationTest(unittest.TestCase):
    def test_pitches(self):
        self.assertEqual(music.pitch("C4"), 60)
        self.assertEqual(music.pitch("A4"), 69)
        self.assertEqual(music.pitch("F#3"), 54)
        self.assertEqual(music.pitch("Bb2"), 46)
        self.assertEqual(music.pitch("c-1"), 0)
        with self.assertRaisesRegex(music.MusicError, "an octave"):
            music.pitch("H4")
        with self.assertRaisesRegex(music.MusicError, "out of the MIDI range"):
            music.pitch("B9")

    def test_instruments(self):
        self.assertEqual(music.instrument("Acoustic Grand Piano"), 0)
        self.assertEqual(music.instrument("vibraphone"), 11)
        self.assertEqual(music.instrument(127), 127)
        with self.assertRaisesRegex(music.MusicError, "did you mean"):
            music.instrument("Piano")

    def test_lengths_carry_on_and_rests_and_chords(self):
        song = music.Song()
        p = song.part("Flute").play("C4:1 D4 r:0.5 E4+G4")
        self.assertEqual(p.notes, [(0, 480, 60, 100), (480, 480, 62, 100), (1200, 240, 64, 100),
                                   (1200, 240, 67, 100)])
        self.assertEqual(p.time, 1440)
        with self.assertRaisesRegex(music.MusicError, "more than 0"):
            p.play("C4:0")
        with self.assertRaisesRegex(music.MusicError, "number of beats"):
            p.play("C4:x")

    def test_drums_and_layering(self):
        song = music.Song()
        d = song.drums(volume=50)
        d.play("kick:1 snare").at(0).play("r:0.5 hat:0.5", velocity=30)
        self.assertEqual(d.channel, music.DRUM_CHANNEL)
        self.assertEqual(d.notes, [(0, 480, 36, 50), (480, 480, 38, 50), (240, 240, 42, 30)])
        with self.assertRaisesRegex(music.MusicError, "drum 'C4'"):
            d.play("C4")
        with self.assertRaisesRegex(music.MusicError, "one drum part"):
            song.drums()

    def test_channels(self):
        song = music.Song()
        parts = [song.part(i) for i in range(15)]
        self.assertNotIn(music.DRUM_CHANNEL, [p.channel for p in parts])
        with self.assertRaisesRegex(music.MusicError, "at most 15"):
            song.part(0)


class MidiFileTest(unittest.TestCase):
    def test_the_file(self):
        song = music.Song(tempo=100, beats_per_bar=3)
        song.part("Cello", volume=90).play("C3:1 E3")
        data = song.midi()
        fmt, tracks, division = struct.unpack_from(">HHH", data, 8)
        self.assertEqual((data[:4], fmt, tracks, division), (b"MThd", 0, 1, music.TICKS))
        _, events, end = music.read_midi(data)
        self.assertEqual(events[0], (0, b"\xff\x51\x03" + (600000).to_bytes(3, "big")))  # 100 bpm
        self.assertIn((0, bytes([0xC0, 42])), events)                                  # Cello
        self.assertEqual(notes(data), [(0, 0x90, 48, 90), (480, 0x80, 48, 0), (480, 0x90, 52, 90),
                                       (960, 0x80, 52, 0)])                          # off before on
        self.assertEqual(end, 3 * music.TICKS)  # a whole bar

    def test_length(self):
        song = music.Song(length=2)
        song.part(0).play("C4:3")
        with self.assertRaisesRegex(music.MusicError, "past the song's length"):
            song.midi()
        self.assertEqual(music.Song().ticks, 4 * music.TICKS)

    def test_reading_type_1_and_running_status(self):
        def track(body: bytes) -> bytes:
            return b"MTrk" + struct.pack(">I", len(body)) + body
        data = (b"MThd" + struct.pack(">IHHH", 6, 1, 2, 96)
                + track(b"\x00\xff\x51\x03\x07\xa1\x20\x00\xff\x2f\x00")
                + track(b"\x00\x90\x3c\x40\x60\x3c\x00\x00\x3e\x40\x60\x3e\x00\x00\xff\x2f\x00"))
        division, events, end = music.read_midi(data)
        self.assertEqual((division, end), (96, 192))
        self.assertEqual([d for _, d in events][1:], [b"\x90\x3c\x40", b"\x90\x3c\x00", b"\x90\x3e\x40",
                                                      b"\x90\x3e\x00"])
        with self.assertRaisesRegex(music.MusicError, "not a MIDI file"):
            music.read_midi(b"RIFF")

    def test_prepare_pads_the_end_for_looping(self):
        song = music.Song()
        song.part(0).play("C4:8")
        p = music.prepare(song.midi())
        self.assertEqual((p.loop, p.loop_point), (8 * 480, (9, 0)))
        self.assertEqual(music.read_midi(p.smf)[2], 9 * 480)  # a beat after the loop point
        self.assertEqual(notes(p.smf), notes(song.midi()))

    @unittest.skipUnless((BIN / "soun").exists(), "needs the toolchain (tools/bootstrap)")
    def test_soun_packs_it_where_imuse_finds_it(self):
        """IMuseInternal::findStartOfSound looks for MThd near the start of a
        resource whose tag (MIDI) says it is music."""
        song = music.Song()
        song.part(0).play("C4:4")
        smf = music.prepare(song.midi()).smf
        with tempfile.TemporaryDirectory() as d:
            mid, out = Path(d) / "t.mid", Path(d) / "t.soun"
            mid.write_bytes(smf)
            subprocess.run([str(BIN / "soun"), "-midi", str(mid), "-o", str(out)], check=True, capture_output=True)
            data = out.read_bytes()
        self.assertEqual((data[:4], data[8:12]), (b"SOUN", b"MIDI"))
        self.assertEqual(data[16:], smf)  # the whole file, right after the chunk header


if __name__ == "__main__":
    unittest.main()
