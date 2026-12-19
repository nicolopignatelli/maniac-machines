# SPDX-License-Identifier: GPL-3.0-or-later
"""Music from code: write tunes as standard MIDI files, which the build
packs into sound resources (ScummC's `soun -midi`) for iMUSE, SCUMM's
music system, to play.

Asset scripts reach it as `maniac.engine.resources.music`:

    from maniac.engine.resources.assets import music

    song = music.Song(tempo=96)
    bass = song.part("Acoustic Bass")
    bass.play("C2:1 G2 A1 E2")                 # NOTE:BEATS; a length carries on
    keys = song.part("Electric Piano 1", volume=80)
    keys.play("C4+E4+G4:2 A3+C4+E4:2")          # + makes a chord
    drums = song.drums()
    drums.play("kick:1 hat snare hat")
    song.save(OUT / "theme.mid")

Notes are a name, maybe a sharp (#) or flat (b), and an octave: C4 is
middle C, A4 440 Hz. `r` rests. Each part plays its notes one after
another from the start of the song; `rest(beats)` and `at(beat)` move it.
Instruments are General MIDI programs, by name (`INSTRUMENTS`) or number;
`drums()` plays General MIDI percussion by name (`DRUMS`).

How it sounds depends on the music driver: AdLib (FM synthesis, which maps
the General MIDI instruments to its own sounds) by default, or a General
MIDI synthesizer.

The build runs every MIDI file, written here or shipped with the game,
through `prepare`: one track (type 0), and a beat of silence after the end
so iMUSE can loop it (see `prepare`).
"""

from __future__ import annotations

import re
import struct
from dataclasses import dataclass, field
from pathlib import Path

TICKS = 480  # per beat: iMUSE counts 480 to a beat (TICKS_PER_BEAT), so loop points line up

INSTRUMENTS = [
    "Acoustic Grand Piano", "Bright Acoustic Piano", "Electric Grand Piano", "Honky-tonk Piano",
    "Electric Piano 1", "Electric Piano 2", "Harpsichord", "Clavinet", "Celesta", "Glockenspiel",
    "Music Box", "Vibraphone", "Marimba", "Xylophone", "Tubular Bells", "Dulcimer", "Drawbar Organ",
    "Percussive Organ", "Rock Organ", "Church Organ", "Reed Organ", "Accordion", "Harmonica",
    "Tango Accordion", "Acoustic Guitar (nylon)", "Acoustic Guitar (steel)", "Electric Guitar (jazz)",
    "Electric Guitar (clean)", "Electric Guitar (muted)", "Overdriven Guitar", "Distortion Guitar",
    "Guitar Harmonics", "Acoustic Bass", "Electric Bass (finger)", "Electric Bass (pick)",
    "Fretless Bass", "Slap Bass 1", "Slap Bass 2", "Synth Bass 1", "Synth Bass 2", "Violin", "Viola",
    "Cello", "Contrabass", "Tremolo Strings", "Pizzicato Strings", "Orchestral Harp", "Timpani",
    "String Ensemble 1", "String Ensemble 2", "Synth Strings 1", "Synth Strings 2", "Choir Aahs",
    "Voice Oohs", "Synth Choir", "Orchestra Hit", "Trumpet", "Trombone", "Tuba", "Muted Trumpet",
    "French Horn", "Brass Section", "Synth Brass 1", "Synth Brass 2", "Soprano Sax", "Alto Sax",
    "Tenor Sax", "Baritone Sax", "Oboe", "English Horn", "Bassoon", "Clarinet", "Piccolo", "Flute",
    "Recorder", "Pan Flute", "Blown Bottle", "Shakuhachi", "Whistle", "Ocarina", "Lead 1 (square)",
    "Lead 2 (sawtooth)", "Lead 3 (calliope)", "Lead 4 (chiff)", "Lead 5 (charang)", "Lead 6 (voice)",
    "Lead 7 (fifths)", "Lead 8 (bass + lead)", "Pad 1 (new age)", "Pad 2 (warm)", "Pad 3 (polysynth)",
    "Pad 4 (choir)", "Pad 5 (bowed)", "Pad 6 (metallic)", "Pad 7 (halo)", "Pad 8 (sweep)",
    "FX 1 (rain)", "FX 2 (soundtrack)", "FX 3 (crystal)", "FX 4 (atmosphere)", "FX 5 (brightness)",
    "FX 6 (goblins)", "FX 7 (echoes)", "FX 8 (sci-fi)", "Sitar", "Banjo", "Shamisen", "Koto",
    "Kalimba", "Bagpipe", "Fiddle", "Shanai", "Tinkle Bell", "Agogo", "Steel Drums", "Woodblock",
    "Taiko Drum", "Melodic Tom", "Synth Drum", "Reverse Cymbal", "Guitar Fret Noise", "Breath Noise",
    "Seashore", "Bird Tweet", "Telephone Ring", "Helicopter", "Applause", "Gunshot",
]

# General MIDI percussion (channel 10): name -> key.
DRUMS = {
    "kick": 36, "rim": 37, "snare": 38, "clap": 39, "snare2": 40, "tom_low": 41, "hat": 42,
    "tom_low2": 43, "hat_pedal": 44, "tom_mid": 45, "hat_open": 46, "tom_mid2": 47, "tom_high": 48,
    "crash": 49, "tom_high2": 50, "ride": 51, "china": 52, "ride_bell": 53, "tambourine": 54,
    "splash": 55, "cowbell": 56, "crash2": 57, "vibraslap": 58, "ride2": 59, "bongo_high": 60,
    "bongo_low": 61, "conga_mute": 62, "conga_high": 63, "conga_low": 64, "timbale_high": 65,
    "timbale_low": 66, "agogo_high": 67, "agogo_low": 68, "cabasa": 69, "maracas": 70,
    "whistle_short": 71, "whistle_long": 72, "guiro_short": 73, "guiro_long": 74, "claves": 75,
    "woodblock_high": 76, "woodblock_low": 77, "cuica_mute": 78, "cuica_open": 79,
    "triangle_mute": 80, "triangle": 81,
}

DRUM_CHANNEL = 9
_STEPS = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
_NOTE = re.compile(r"([A-Ga-g])([#b]?)(-?\d)")


class MusicError(Exception):
    pass


def pitch(name: str) -> int:
    """The MIDI key of a note name: C4 is 60 (middle C), A4 69."""
    m = _NOTE.fullmatch(name)
    if not m:
        raise MusicError(f"note {name!r}: a letter A-G, maybe # or b, and an octave (C4, F#3, Bb2)")
    letter, accidental, octave = m.groups()
    key = 12 * (int(octave) + 1) + _STEPS[letter.upper()] + {"#": 1, "b": -1, "": 0}[accidental]
    if not 0 <= key <= 127:
        raise MusicError(f"note {name!r} is out of the MIDI range")
    return key


def instrument(which: str | int) -> int:
    """The General MIDI program of `which`: a number 0-127, or an instrument's
    name in INSTRUMENTS (any case). Raises MusicError, suggesting names that
    contain it, when there is none."""
    if isinstance(which, int):
        if not 0 <= which <= 127:
            raise MusicError(f"instrument {which}: General MIDI programs are 0-127")
        return which
    for i, name in enumerate(INSTRUMENTS):
        if name.lower() == which.lower():
            return i
    close = [n for n in INSTRUMENTS if which.lower() in n.lower()]
    raise MusicError(f"no General MIDI instrument {which!r}" + (f"; did you mean {close[:4]}" if close else ""))


@dataclass
class Part:
    """One instrument's line: notes in order, from the start of the song.
    Song.part makes one: its `name`, the MIDI `channel` it plays on, its
    General MIDI `program` (None for drums), the `volume` its notes are played
    at (1-127), its `notes` so far, (start, length, key, velocity) in ticks,
    and the `time` the next note starts at, in ticks."""

    name: str
    channel: int
    program: int | None   # None for drums
    volume: int
    notes: list[tuple[int, int, int, int]] = field(default_factory=list)  # (start, length, key, velocity) in ticks
    time: int = 0         # where the next note goes, in ticks
    _length: float = 1.0  # the last length given, in beats

    def play(self, text: str, velocity: int | None = None) -> Part:
        """Play `text`, notes as `NOTE:BEATS` tokens: `C4:1 E4:0.5 r:0.5
        C4+E4+G4:2`. A token without `:BEATS` takes the last length given;
        `r` rests; `+` joins notes into a chord. For drums, notes are names
        from DRUMS (`kick:1 hat snare hat`). `velocity` (1-127) overrides the
        part's volume for these notes."""
        vel = self.volume if velocity is None else velocity
        if not 1 <= vel <= 127:
            raise MusicError(f"velocity {vel}: 1-127")
        for token in text.split():
            what, _, beats = token.partition(":")
            if beats:
                try:
                    self._length = float(beats)
                except ValueError:
                    raise MusicError(f"{token!r}: the length after ':' is a number of beats") from None
                if self._length <= 0:
                    raise MusicError(f"{token!r}: a length must be more than 0 beats")
            ticks = round(self._length * TICKS)
            if what.lower() != "r":
                for note in what.split("+"):
                    self.notes.append((self.time, ticks, self._key(note), vel))
            self.time += ticks
        return self

    def _key(self, note: str) -> int:
        if self.program is None:
            if note not in DRUMS:
                raise MusicError(f"drum {note!r}: one of {', '.join(DRUMS)}")
            return DRUMS[note]
        return pitch(note)

    def rest(self, beats: float) -> Part:
        """Play nothing for `beats`."""
        self.time += round(beats * TICKS)
        return self

    def at(self, beat: float) -> Part:
        """Go to a beat of the song (0 is the start)."""
        self.time = round(beat * TICKS)
        return self


class Song:
    """A tune: parts (one instrument each, up to 15, plus drums) at a `tempo`
    in beats a minute, `beats_per_bar` to a bar. Its length is whole bars, up
    to its last note, unless `length` (in beats) says otherwise; looping goes
    back to the start."""

    def __init__(self, tempo: float = 120, beats_per_bar: int = 4, length: float | None = None):
        if tempo <= 0:
            raise MusicError("tempo must be more than 0")
        self.tempo, self.beats_per_bar, self.length = tempo, beats_per_bar, length
        self.parts: list[Part] = []

    def part(self, instrument_: str | int, volume: int = 100, name: str | None = None) -> Part:
        """A new part playing `instrument_`, a General MIDI instrument (see
        instrument()), called `name` (by default the instrument's); `volume`
        is its notes' velocity (1-127)."""
        used = {p.channel for p in self.parts}
        free = [c for c in range(16) if c != DRUM_CHANNEL and c not in used]
        if not free:
            raise MusicError("a song has at most 15 instrument parts (and drums)")
        program = instrument(instrument_)
        p = Part(name or INSTRUMENTS[program], free[0], program, volume)
        self.parts.append(p)
        return p

    def drums(self, volume: int = 100) -> Part:
        """The song's drum part (one at most), its notes at `volume` (1-127)."""
        if any(p.channel == DRUM_CHANNEL for p in self.parts):
            raise MusicError("a song has one drum part")
        p = Part("drums", DRUM_CHANNEL, None, volume)
        self.parts.append(p)
        return p

    @property
    def ticks(self) -> int:
        """The song's length in ticks."""
        if self.length is not None:
            return round(self.length * TICKS)
        end = max((s + n for p in self.parts for s, n, _, _ in p.notes), default=0)
        bar = self.beats_per_bar * TICKS
        return max(bar, -(-end // bar) * bar)

    def midi(self) -> bytes:
        """The song as a standard MIDI file: one track, ending at the song's length."""
        events: list[tuple[int, int, bytes]] = []  # (tick, order, data): note-offs before note-ons
        tempo = round(60_000_000 / self.tempo)
        events.append((0, 0, b"\xff\x51\x03" + tempo.to_bytes(3, "big")))
        events.append((0, 0, b"\xff\x58\x04" + bytes([self.beats_per_bar, 2, 24, 8])))
        for p in self.parts:
            if p.program is not None:
                events.append((0, 1, bytes([0xC0 | p.channel, p.program])))
            for start, length, key, vel in p.notes:
                events.append((start, 2, bytes([0x90 | p.channel, key, vel])))
                events.append((start + length, 0, bytes([0x80 | p.channel, key, 0])))
        end = self.ticks
        if any(t > end for t, _, _ in events):
            raise MusicError(f"notes run past the song's length ({end / TICKS:g} beats)")
        events.sort(key=lambda e: (e[0], e[1]))
        return _smf([(t, d) for t, _, d in events], end)

    def save(self, path: str | Path) -> Path:
        """Write the song to `path` as a MIDI file; the file's path."""
        path = Path(path)
        path.write_bytes(self.midi())
        return path


# -- MIDI files --------------------------------------------------------------------------------

def _vlq(n: int) -> bytes:
    out = [n & 0x7F]
    n >>= 7
    while n:
        out.append(0x80 | (n & 0x7F))
        n >>= 7
    return bytes(reversed(out))


def _smf(events: list[tuple[int, bytes]], end: int, division: int = TICKS) -> bytes:
    """A type 0 MIDI file of (tick, event) in order, its end-of-track at `end`."""
    body, last = bytearray(), 0
    for tick, data in events:
        body += _vlq(tick - last) + data
        last = tick
    body += _vlq(end - last) + b"\xff\x2f\x00"
    return b"MThd" + struct.pack(">IHHH", 6, 0, 1, division) + b"MTrk" + struct.pack(">I", len(body)) + bytes(body)


def _read_vlq(data: bytes, i: int) -> tuple[int, int]:
    n = 0
    while True:
        if i >= len(data):
            raise MusicError("a track ends in the middle of a number")
        b = data[i]
        i += 1
        n = (n << 7) | (b & 0x7F)
        if not b & 0x80:
            return n, i


def read_midi(data: bytes) -> tuple[int, list[tuple[int, bytes]], int]:
    """The MIDI file `data`'s division and its events (absolute tick, event
    bytes) from every track, merged in time order, with where the last track
    ends."""
    if data[:4] != b"MThd" or len(data) < 14:
        raise MusicError("not a MIDI file")
    hlen, fmt, ntracks, division = struct.unpack_from(">IHHH", data, 4)
    if fmt not in (0, 1):
        raise MusicError(f"MIDI type {fmt}: only types 0 and 1 (tracks played together) are supported")
    if division & 0x8000:
        raise MusicError("SMPTE timing is not supported: use ticks per beat")
    pos, events, end, order = 8 + hlen, [], 0, 0
    for _ in range(ntracks):
        if data[pos:pos + 4] != b"MTrk":
            raise MusicError("a track is missing")
        size = struct.unpack_from(">I", data, pos + 4)[0]
        track, pos = data[pos + 8:pos + 8 + size], pos + 8 + size
        i, tick, status = 0, 0, 0
        while i < len(track):
            delta, i = _read_vlq(track, i)
            tick += delta
            if track[i] & 0x80:
                status = track[i]
                i += 1
            elif not status:
                raise MusicError("running status without a status byte")
            if status == 0xFF:
                kind = track[i]
                length, j = _read_vlq(track, i + 1)
                if kind == 0x2F:  # end of track
                    end = max(end, tick)
                    break
                events.append((tick, order, bytes([0xFF, kind]) + _vlq(length) + track[j:j + length]))
                i = j + length
            elif status in (0xF0, 0xF7):
                length, j = _read_vlq(track, i)
                events.append((tick, order, bytes([status]) + _vlq(length) + track[j:j + length]))
                i = j + length
                status = 0
            else:
                n = 1 if status & 0xF0 in (0xC0, 0xD0) else 2
                events.append((tick, order, bytes([status]) + track[i:i + n]))
                i += n
            order += 1
        end = max(end, tick)
    events.sort(key=lambda e: (e[0], e[1]))
    return division, [(t, d) for t, _, d in events], end


@dataclass(frozen=True)
class Prepared:
    smf: bytes   # what the build packs
    loop: int    # where a looping tune goes back to the start: its end, in ticks
    division: int

    @property
    def loop_point(self) -> tuple[int, int]:
        """The loop point as iMUSE counts: (beat from 1, tick within it), at
        480 ticks a beat whatever the file's division."""
        return self.loop // TICKS + 1, self.loop % TICKS


def prepare(data: bytes) -> Prepared:
    """The MIDI file `data` as the build packs it: one track (type 0, which iMUSE's
    parser plays), and a beat of silence after its end. iMUSE loops a tune
    by jumping back when it reaches the loop point, and stops it at the end
    of the track; with the end a beat later, it loops instead."""
    division, events, end = read_midi(data)
    if end == 0:
        raise MusicError("the MIDI file is empty")
    return Prepared(_smf(events, end + division, division), end, division)
