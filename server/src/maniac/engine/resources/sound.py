# SPDX-License-Identifier: GPL-3.0-or-later
"""Sound effects from code: synthesise them or read WAV files, and write the
VOC files the build packs into sound resources (ScummC's `soun -voc`).

Asset scripts reach it as `maniac.engine.resources.sound`:

    from maniac.engine.resources.assets import sound

    knock = sound.noise(0.06, seed=1).lowpass(900).envelope(attack=0.002, release=0.05)
    sound.save_voc(knock + sound.silence(0.12) + knock, OUT / "knock.voc")

A `Wave` is mono samples between -1 and 1 at a sample rate. Make one with
`tone`, `sweep`, `noise`, `silence` or `read_wav`; shape it (`envelope`,
`gain`, `normalize`, `fade_in`, `fade_out`, `lowpass`, `highpass`, `cut`,
`repeat`); join waves with `+` or layer them with `mix`; then `save_voc`
(or `save_wav`, for a recording of a story line: see maniac.stash.voice).
Everything is deterministic: noise comes from a seeded generator, so a
rebuild writes the same bytes.

What SCUMM v6 plays (Sound::triggerSound in ScummVM, the original's SBL
resources): 8-bit unsigned mono PCM in one VOC block, at 11025 or 22050 Hz.
`save_voc` writes exactly that and refuses a wave that would clip.
"""

from __future__ import annotations

import math
import random
import struct
import wave as wavfile
from dataclasses import dataclass
from pathlib import Path

RATES = (11025, 22050)
RATE = 22050
SHAPES = ("sine", "square", "triangle", "saw")

# VOC: the 26-byte header, then blocks (type byte, 24-bit length, data).
VOC_MAGIC = b"Creative Voice File\x1a"
VOC_VERSION = 0x010A
VOC_HEADER = struct.Struct("<20sHHH")


class SoundError(Exception):
    pass


@dataclass(frozen=True)
class Wave:
    """Mono samples in [-1, 1] (a wave may exceed that while being built;
    `save_voc` checks it doesn't) at `rate` samples a second."""

    samples: tuple[float, ...]
    rate: int = RATE

    @property
    def seconds(self) -> float:
        return len(self.samples) / self.rate

    @property
    def peak(self) -> float:
        return max((abs(s) for s in self.samples), default=0.0)

    def _new(self, samples) -> Wave:
        return Wave(tuple(samples), self.rate)

    def __len__(self) -> int:
        return len(self.samples)

    def __add__(self, other: object) -> Wave:
        """One wave after the other."""
        if not isinstance(other, Wave):
            return NotImplemented
        _same_rate(self, other)
        return self._new(self.samples + other.samples)

    def gain(self, factor: float) -> Wave:
        """Louder (factor > 1) or quieter."""
        return self._new(s * factor for s in self.samples)

    def normalize(self, peak: float = 0.9) -> Wave:
        """Scale so the loudest sample is `peak` (silence stays silent)."""
        p = self.peak
        return self if p == 0 else self.gain(peak / p)

    def envelope(self, attack: float = 0.0, decay: float = 0.0, sustain: float = 1.0,
                 release: float = 0.0) -> Wave:
        """Shape the volume over the wave's length (seconds): rise from 0
        during `attack`, fall to the `sustain` level during `decay`, hold,
        and fall to 0 during the last `release` seconds."""
        n, r = len(self.samples), self.rate
        a, d, rel = round(attack * r), round(decay * r), round(release * r)
        if a + d + rel > n:
            raise SoundError(f"envelope: attack+decay+release ({attack + decay + release:g}s) "
                             f"is longer than the wave ({self.seconds:g}s)")
        out = []
        for i, s in enumerate(self.samples):
            if i < a:
                level = i / a
            elif i < a + d:
                level = 1 - (1 - sustain) * (i - a) / d
            else:
                level = sustain
            if i >= n - rel:
                level *= (n - 1 - i) / rel  # 0 at the last sample
            out.append(s * level)
        return self._new(out)

    def fade_in(self, seconds: float) -> Wave:
        """The wave rising from silence over its first `seconds`."""
        return self.envelope(attack=seconds)

    def fade_out(self, seconds: float) -> Wave:
        """The wave falling to silence over its last `seconds`."""
        return self.envelope(release=seconds)

    def lowpass(self, cutoff: float) -> Wave:
        """Keep what is below `cutoff` Hz (a gentle one-pole filter: muffles)."""
        k = 1 - math.exp(-2 * math.pi * cutoff / self.rate)
        out, y = [], 0.0
        for s in self.samples:
            y += k * (s - y)
            out.append(y)
        return self._new(out)

    def highpass(self, cutoff: float) -> Wave:
        """Keep what is above `cutoff` Hz (one-pole: thins, takes out rumble)."""
        low = self.lowpass(cutoff)
        return self._new(s - lo for s, lo in zip(self.samples, low.samples, strict=True))

    def cut(self, start: float = 0.0, end: float | None = None) -> Wave:
        """The part from `start` to `end` seconds."""
        a = round(start * self.rate)
        b = len(self.samples) if end is None else round(end * self.rate)
        return self._new(self.samples[a:b])

    def repeat(self, times: int, gap: float = 0.0) -> Wave:
        """The wave `times` times, with `gap` seconds of silence between."""
        if times < 1:
            raise SoundError("repeat: times must be at least 1")
        pause = (0.0,) * round(gap * self.rate)
        out = self.samples
        for _ in range(times - 1):
            out = out + pause + self.samples
        return self._new(out)

    def resample(self, rate: int) -> Wave:
        """The same sound at another sample rate (linear interpolation)."""
        if rate == self.rate:
            return self
        n = round(len(self.samples) * rate / self.rate)
        src, step, out = self.samples, self.rate / rate, []
        for i in range(n):
            x = i * step
            j = int(x)
            f = x - j
            a = src[j] if j < len(src) else 0.0
            b = src[j + 1] if j + 1 < len(src) else a
            out.append(a + (b - a) * f)
        return Wave(tuple(out), rate)


def _same_rate(*waves: Wave) -> None:
    rates = {w.rate for w in waves}
    if len(rates) > 1:
        raise SoundError(f"waves at different rates {sorted(rates)}: resample() one of them")


def _rate(rate: int) -> int:
    if rate <= 0:
        raise SoundError(f"rate must be positive, not {rate}")
    return rate


def silence(seconds: float, rate: int = RATE) -> Wave:
    """`seconds` of silence, at `rate` samples a second."""
    return Wave((0.0,) * round(seconds * _rate(rate)), rate)


def _oscillate(phases, shape: str, volume: float) -> tuple[float, ...]:
    """Samples of a waveform at the given phases (in cycles)."""
    if shape == "sine":
        return tuple(volume * math.sin(2 * math.pi * p) for p in phases)
    if shape == "square":
        return tuple(volume * (1.0 if p % 1 < 0.5 else -1.0) for p in phases)
    if shape == "triangle":
        return tuple(volume * (4 * abs((p + 0.25) % 1 - 0.5) - 1) for p in phases)
    if shape == "saw":
        return tuple(volume * (2 * ((p + 0.5) % 1) - 1) for p in phases)
    raise SoundError(f"shape {shape!r}: one of {', '.join(SHAPES)}")


def tone(freq: float, seconds: float, shape: str = "sine", volume: float = 1.0,
         rate: int = RATE) -> Wave:
    """A steady note of `freq` Hz lasting `seconds`, its waveform's `shape`
    (one of SHAPES: sine, square, triangle, saw) at `volume` (0-1), at `rate` samples a second."""
    n = round(seconds * _rate(rate))
    return Wave(_oscillate((freq * i / rate for i in range(n)), shape, volume), rate)


def sweep(start: float, end: float, seconds: float, shape: str = "sine", volume: float = 1.0,
          curve: str = "exp", rate: int = RATE) -> Wave:
    """A note gliding from `start` to `end` Hz over `seconds`: evenly in
    pitch (`curve` "exp", how a siren or a falling whistle sounds) or in Hz
    ("linear"); its waveform's `shape` (one of SHAPES: sine, square, triangle, saw) at `volume` (0-1), at
    `rate` samples a second."""
    if curve not in ("exp", "linear"):
        raise SoundError(f"curve {curve!r}: exp or linear")
    if curve == "exp" and (start <= 0 or end <= 0):
        raise SoundError("an exp sweep needs frequencies above 0")
    n = round(seconds * _rate(rate))
    phases, p = [], 0.0
    for i in range(n):
        t = i / max(n - 1, 1)
        f = start * (end / start) ** t if curve == "exp" else start + (end - start) * t
        phases.append(p)
        p += f / rate
    return Wave(_oscillate(phases, shape, volume), rate)


def noise(seconds: float, volume: float = 1.0, seed: int = 0, color: str = "white",
          rate: int = RATE) -> Wave:
    """`seconds` of random samples at `volume` (0-1), at `rate` samples a
    second; its `color` "white" (hiss, crashes; shape it with lowpass) or
    "brown" (deeper: rumble, wind). The same `seed` gives the same noise."""
    rng = random.Random(seed)
    n = round(seconds * _rate(rate))
    if color == "white":
        return Wave(tuple(volume * rng.uniform(-1, 1) for _ in range(n)), rate)
    if color == "brown":
        out, y = [], 0.0
        for _ in range(n):
            y = 0.98 * y + 0.06 * rng.uniform(-1, 1)
            out.append(y)
        return Wave(tuple(out), rate).normalize(volume)
    raise SoundError(f"color {color!r}: white or brown")


def mix(*parts) -> Wave:
    """Layer `parts`, each a Wave starting at 0 or (start_seconds, wave):
    mix(thud, (0.05, rattle)). The result is as long as the longest part."""
    placed = []
    for p in parts:
        start, w = (0.0, p) if isinstance(p, Wave) else p
        if not isinstance(w, Wave):
            raise SoundError(f"mix: {p!r} is not a Wave or (seconds, Wave)")
        placed.append((round(start * w.rate), w))
    if not placed:
        raise SoundError("mix needs at least one wave")
    _same_rate(*(w for _, w in placed))
    out = [0.0] * max(off + len(w) for off, w in placed)
    for off, w in placed:
        for i, s in enumerate(w.samples):
            out[off + i] += s
    return Wave(tuple(out), placed[0][1].rate)


# -- files ---------------------------------------------------------------------------

def read_wav(path: str | Path) -> Wave:
    """The WAV file at `path` (PCM, 8 to 32 bits, any number of channels,
    mixed to mono)."""
    try:
        with wavfile.open(str(path), "rb") as f:
            channels, width, rate = f.getnchannels(), f.getsampwidth(), f.getframerate()
            data = f.readframes(f.getnframes())
    except (wavfile.Error, EOFError) as e:
        raise SoundError(f"{path}: not a PCM WAV file ({e})") from None
    if width == 1:
        values = [(b - 128) / 128 for b in data]
    else:
        full = float(1 << (8 * width - 1))
        values = [int.from_bytes(data[i:i + width], "little", signed=True) / full
                  for i in range(0, len(data), width)]
    mono = tuple(sum(values[i:i + channels]) / channels for i in range(0, len(values), channels))
    return Wave(mono, rate)


def save_wav(w: Wave, path: str | Path) -> Path:
    """Write `w` to `path` as a 16-bit mono WAV file, such as a recording of a line
    (see maniac.stash.voice). Refuses a wave that would clip."""
    if w.peak > 1.0:
        raise SoundError(f"the wave would clip (peak {w.peak:.2f}): normalize() or gain() it below 1")
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with wavfile.open(str(path), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(w.rate)
        f.writeframes(b"".join(max(-32768, min(32767, round(s * 32767))).to_bytes(2, "little", signed=True)
                               for s in w.samples))
    return path


def _voc_rate_byte(rate: int) -> int:
    return 256 - 1000000 // rate


def _voc_rate(rate_byte: int) -> int:
    """The rate the engine plays a VOC rate byte at (Audio::getSampleRateFromVOCRate)."""
    if rate_byte in (0xA5, 0xA6):
        return 11025
    if rate_byte in (0xD2, 0xD3):
        return 22050
    return 1000000 // (256 - rate_byte)


def voc_bytes(w: Wave, rate: int | None = None) -> bytes:
    """`w` as a VOC file the engine plays: one block of 8-bit unsigned PCM, at
    `rate` (by default its own if SCUMM plays it, else 22050 Hz)."""
    rate = rate or (w.rate if w.rate in RATES else RATE)
    if rate not in RATES:
        raise SoundError(f"rate {rate}: SCUMM plays effects at {' or '.join(map(str, RATES))} Hz")
    w = w.resample(rate)
    if w.peak > 1.0:
        raise SoundError(f"the wave would clip (peak {w.peak:.2f}): normalize() or gain() it below 1")
    if not w.samples:
        raise SoundError("the wave is empty")
    pcm = bytes(min(255, max(0, round(s * 127) + 128)) for s in w.samples)
    length = len(pcm) + 2
    if length >= 1 << 24:
        raise SoundError(f"too long for one VOC block ({w.seconds:.1f}s)")
    header = VOC_HEADER.pack(VOC_MAGIC, VOC_HEADER.size, VOC_VERSION, (~VOC_VERSION + 0x1234) & 0xFFFF)
    block = bytes([1]) + length.to_bytes(3, "little") + bytes([_voc_rate_byte(rate), 0]) + pcm
    return header + block + b"\0"


def save_voc(w: Wave, path: str | Path, rate: int | None = None) -> Path:
    """Write `w` to `path` as a VOC file (at `rate`, by default its own if SCUMM
    plays it, else 22050 Hz)."""
    path = Path(path)
    path.write_bytes(voc_bytes(w, rate))
    return path


@dataclass(frozen=True)
class VocInfo:
    rate: int
    samples: int

    @property
    def seconds(self) -> float:
        return self.samples / self.rate


def check_voc(data: bytes) -> VocInfo:
    """What the engine needs of the VOC file `data`: one block of 8-bit unsigned PCM
    (type 1, not packed), then nothing but the terminator. The engine
    plays only that first block and stops the game on anything else."""
    if len(data) < VOC_HEADER.size or not data.startswith(VOC_MAGIC):
        raise SoundError("not a VOC file")
    _, offset, version, _ = VOC_HEADER.unpack_from(data)
    if version != VOC_VERSION:
        raise SoundError(f"VOC version {version >> 8}.{version & 0xFF}: the build packs version 1.10 only")
    if offset + 6 > len(data) or data[offset] != 1:
        raise SoundError("the first block is not sound data (type 1): write one block of 8-bit PCM")
    length = int.from_bytes(data[offset + 1:offset + 4], "little")
    rate_byte, pack = data[offset + 4], data[offset + 5]
    if pack != 0:
        raise SoundError(f"packed sound (codec {pack}): write 8-bit unsigned PCM")
    end = offset + 4 + length
    if end > len(data):
        raise SoundError("the sound block runs past the end of the file")
    rest = data[end:]
    if rest not in (b"", b"\0"):
        raise SoundError("more than one block: the engine plays only the first; write one block")
    return VocInfo(_voc_rate(rate_byte), length - 2)


def read_voc(path: str | Path) -> Wave:
    """The VOC file at `path`, as save_voc writes it (see check_voc)."""
    data = Path(path).read_bytes()
    try:
        info = check_voc(data)
    except SoundError as e:
        raise SoundError(f"{path}: {e}") from None
    offset = VOC_HEADER.unpack_from(data)[1]
    pcm = data[offset + 6:offset + 6 + info.samples]
    return Wave(tuple((b - 128) / 127 for b in pcm), info.rate)
