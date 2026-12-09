# SPDX-License-Identifier: GPL-3.0-or-later
"""maniac.engine.resources.sound: synthesis, WAV input, and the VOC files the engine plays."""

import struct
import subprocess
import tempfile
import unittest
import wave
from pathlib import Path

from maniac.engine.resources import sound
from maniac.toolchain import BIN


def crossings(samples) -> int:
    """Rising zero crossings: the cycles of a plain tone (less the first,
    which starts at 0 with nothing before it)."""
    return sum(1 for a, b in zip(samples, samples[1:], strict=False) if a < 0 <= b)


class GeneratorTest(unittest.TestCase):
    def test_tones(self):
        t = sound.tone(441, 1.0, rate=22050)
        self.assertEqual(len(t), 22050)
        self.assertAlmostEqual(t.seconds, 1.0)
        self.assertEqual(crossings(t.samples), 440)
        self.assertAlmostEqual(t.peak, 1.0, places=2)
        for shape in sound.SHAPES:
            w = sound.tone(100, 0.1, shape=shape, volume=0.5)
            self.assertLessEqual(w.peak, 0.5 + 1e-9, shape)
            self.assertIn(crossings(w.samples), (9, 10), shape)
        self.assertEqual(set(sound.tone(100, 0.1, shape="square").samples), {1.0, -1.0})
        with self.assertRaisesRegex(sound.SoundError, "shape 'buzz'"):
            sound.tone(100, 0.1, shape="buzz")

    def test_sweeps_glide_from_start_to_end(self):
        up = sound.sweep(200, 800, 1.0)
        first, last = up.cut(0, 0.1), up.cut(0.9)
        self.assertLess(crossings(first.samples), crossings(last.samples))
        self.assertAlmostEqual(crossings(first.samples), 21, delta=2)   # ~200-230 Hz
        self.assertAlmostEqual(crossings(last.samples), 75, delta=3)    # ~700-800 Hz
        lin = sound.sweep(200, 800, 1.0, curve="linear")
        self.assertGreater(crossings(lin.cut(0, 0.5).samples), crossings(up.cut(0, 0.5).samples))
        with self.assertRaisesRegex(sound.SoundError, "above 0"):
            sound.sweep(0, 100, 0.1)

    def test_noise_is_seeded(self):
        a, b = sound.noise(0.1, seed=1), sound.noise(0.1, seed=1)
        self.assertEqual(a, b)
        self.assertNotEqual(a, sound.noise(0.1, seed=2))
        self.assertLessEqual(a.peak, 1.0)
        brown = sound.noise(0.5, volume=0.7, color="brown")
        self.assertAlmostEqual(brown.peak, 0.7)
        # Brown noise changes slowly: far fewer zero crossings than white.
        self.assertLess(crossings(brown.samples) * 5, crossings(sound.noise(0.5).samples))

    def test_silence(self):
        self.assertEqual(sound.silence(0.2, rate=11025), sound.Wave((0.0,) * 2205, 11025))


class ShapingTest(unittest.TestCase):
    def test_envelope(self):
        w = sound.tone(100, 1.0, shape="square").envelope(attack=0.1, decay=0.1, sustain=0.5, release=0.2)
        r = w.rate
        self.assertEqual(w.samples[0], 0.0)
        self.assertAlmostEqual(abs(w.samples[r // 10]), 1.0, places=3)        # the top of the attack
        self.assertAlmostEqual(abs(w.samples[r // 2]), 0.5, places=3)         # sustaining
        self.assertLess(abs(w.samples[-1]), 0.001)                            # released
        with self.assertRaisesRegex(sound.SoundError, "longer than the wave"):
            sound.tone(100, 0.1).envelope(attack=0.2)
        self.assertEqual(sound.tone(100, 0.1).fade_out(0.05).samples[-1], 0.0)

    def test_gain_normalize_and_filters(self):
        w = sound.tone(100, 0.1, volume=0.25)
        self.assertAlmostEqual(w.gain(2).peak, 0.5, places=3)
        self.assertAlmostEqual(w.normalize(0.8).peak, 0.8)
        self.assertEqual(sound.silence(0.1).normalize().peak, 0)
        high = sound.tone(5000, 0.2)
        self.assertLess(high.lowpass(200).peak, 0.1)      # muffled away
        self.assertGreater(high.highpass(200).peak, 0.8)  # let through
        low = sound.tone(50, 0.2)
        self.assertLess(low.cut(0.1).highpass(2000).peak, 0.1)

    def test_joining_and_layering(self):
        a, b = sound.tone(100, 0.1), sound.tone(200, 0.2)
        self.assertEqual(len(a + b), len(a) + len(b))
        self.assertEqual(len(a.repeat(3, gap=0.05)), 3 * len(a) + 2 * round(0.05 * a.rate))
        m = sound.mix(a, (0.3, b))
        self.assertAlmostEqual(m.seconds, 0.5)
        self.assertEqual(m.samples[len(a) + 10], 0.0)  # between the two
        with self.assertRaisesRegex(sound.SoundError, "different rates"):
            sound.mix(a, sound.tone(100, 0.1, rate=11025))
        with self.assertRaisesRegex(sound.SoundError, "different rates"):
            _ = a + sound.silence(0.1, rate=11025)

    def test_resample_keeps_the_pitch(self):
        t = sound.tone(441, 1.0, rate=22050).resample(11025)
        self.assertEqual((t.rate, len(t)), (11025, 11025))
        self.assertEqual(crossings(t.samples), 440)


def voc_block(data: bytes) -> tuple[int, int, int, bytes, bytes]:
    """type, rate byte, codec, the samples, and what follows the block."""
    offset = struct.unpack_from("<H", data, 20)[0]
    kind, length = data[offset], int.from_bytes(data[offset + 1:offset + 4], "little")
    end = offset + 4 + length
    return kind, data[offset + 4], data[offset + 5], data[offset + 6:end], data[end:]


class VocTest(unittest.TestCase):
    def test_what_the_engine_plays(self):
        w = sound.Wave((0.0, 1.0, -1.0, 0.5), 22050)
        data = sound.voc_bytes(w)
        self.assertEqual(data[:20], b"Creative Voice File\x1a")
        offset, version, check = struct.unpack_from("<HHH", data, 20)
        self.assertEqual((offset, version, check), (26, 0x010A, 0x1129))
        kind, rate, codec, pcm, rest = voc_block(data)
        self.assertEqual((kind, rate, codec), (1, 0xD3, 0))     # 8-bit PCM at 22050 Hz
        self.assertEqual(list(pcm), [128, 255, 1, 192])          # unsigned, silence at 128
        self.assertEqual(rest, b"\0")                             # the terminator
        self.assertEqual(voc_block(sound.voc_bytes(w, rate=11025))[1], 0xA6)

    def test_rates_and_resampling(self):
        w = sound.tone(440, 0.1, rate=44100)
        info = sound.check_voc(sound.voc_bytes(w))
        self.assertEqual((info.rate, info.samples), (22050, 2205))
        self.assertEqual(sound.check_voc(sound.voc_bytes(sound.silence(0.1, rate=11025))).rate, 11025)
        with self.assertRaisesRegex(sound.SoundError, "11025 or 22050"):
            sound.voc_bytes(w, rate=44100)

    def test_refuses_what_would_not_play_right(self):
        with self.assertRaisesRegex(sound.SoundError, "clip"):
            sound.voc_bytes(sound.tone(100, 0.1).gain(1.5))
        with self.assertRaisesRegex(sound.SoundError, "empty"):
            sound.voc_bytes(sound.silence(0))

    def test_round_trip(self):
        w = sound.noise(0.05, volume=0.9, seed=3)
        with tempfile.TemporaryDirectory() as d:
            back = sound.read_voc(sound.save_voc(w, Path(d) / "n.voc"))
        self.assertEqual((back.rate, len(back)), (22050, len(w)))
        self.assertLess(max(abs(a - b) for a, b in zip(w.samples, back.samples, strict=True)), 1 / 127)

    def test_check_voc(self):
        good = sound.voc_bytes(sound.tone(100, 0.01))
        self.assertAlmostEqual(sound.check_voc(good).seconds, 0.01, places=3)
        with self.assertRaisesRegex(sound.SoundError, "not a VOC"):
            sound.check_voc(b"RIFF....WAVE")
        packed = bytearray(good)
        packed[26 + 5] = 1
        with self.assertRaisesRegex(sound.SoundError, "packed"):
            sound.check_voc(bytes(packed))
        with self.assertRaisesRegex(sound.SoundError, "more than one block"):
            sound.check_voc(good[:-1] + good[26:])
        silence_block = bytearray(good)
        silence_block[26] = 3
        with self.assertRaisesRegex(sound.SoundError, "first block"):
            sound.check_voc(bytes(silence_block))

    @unittest.skipUnless((BIN / "soun").exists(), "needs the toolchain (tools/bootstrap)")
    def test_soun_packs_it_the_way_the_engine_reads_it(self):
        """Sound::triggerSound reads an SBL chunk's VOC block at byte 27 of
        the chunk (SBL, AUhd and its 3 bytes, AUdt) and plays block type 1."""
        w = sound.tone(300, 0.02, volume=0.5)
        with tempfile.TemporaryDirectory() as d:
            voc, out = Path(d) / "t.voc", Path(d) / "t.soun"
            sound.save_voc(w, voc)
            subprocess.run([str(BIN / "soun"), "-voc", str(voc), "-o", str(out)], check=True,
                           capture_output=True)
            data = out.read_bytes()
        self.assertEqual((data[:4], data[8:12], data[16:20]), (b"SOUN", b"SOU ", b"SBL "))
        sbl = data[16:]
        self.assertEqual((sbl[8:12], sbl[16:19], sbl[19:23]), (b"AUhd", b"\0\0\x80", b"AUdt"))
        block = sbl[27:]
        length = int.from_bytes(block[1:4], "little")
        self.assertEqual((block[0], block[4], block[5]), (1, 0xD3, 0))
        self.assertEqual(block[6:4 + length], voc_block(sound.voc_bytes(w))[3])


class WavTest(unittest.TestCase):
    def write(self, path: Path, width: int, channels: int, frames: bytes, rate: int = 8000):
        with wave.open(str(path), "wb") as f:
            f.setnchannels(channels)
            f.setsampwidth(width)
            f.setframerate(rate)
            f.writeframes(frames)

    def test_save_wav_round_trip(self):
        with tempfile.TemporaryDirectory() as d:
            w = sound.tone(440, 0.05, volume=0.5)
            back = sound.read_wav(sound.save_wav(w, Path(d) / "sub" / "a.wav"))
            self.assertEqual((back.rate, len(back)), (w.rate, len(w)))
            self.assertLess(max(abs(a - b) for a, b in zip(w.samples, back.samples, strict=True)), 1e-4)
            with self.assertRaisesRegex(sound.SoundError, "would clip"):
                sound.save_wav(w.gain(3), Path(d) / "b.wav")

    def test_channels_are_mixed_to_mono(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "s.wav"
            self.write(p, 2, 2, struct.pack("<4h", 16384, -16384, 32767, 32767))
            w = sound.read_wav(p)
            self.assertEqual(w.rate, 8000)
            self.assertEqual(len(w), 2)
            self.assertAlmostEqual(w.samples[0], 0.0)
            self.assertAlmostEqual(w.samples[1], 1.0, places=3)
            self.write(p, 1, 1, bytes([128, 255, 0]))
            self.assertEqual(sound.read_wav(p).samples[0], 0.0)
            self.assertEqual(sound.read_wav(p).samples[2], -1.0)
            p.write_bytes(b"not a wav")
            with self.assertRaisesRegex(sound.SoundError, "not a PCM WAV"):
                sound.read_wav(p)


if __name__ == "__main__":
    unittest.main()
