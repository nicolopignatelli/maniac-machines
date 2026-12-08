# SPDX-License-Identifier: GPL-3.0-or-later
"""Voices: the story's lines spoken aloud, the speaker's mouth moving in time.

A line is voiced when the game has a recording of it, or else when its
speaker has a `Voice` (see maniac.sdk.story's `game.actor(..., voice=...)`), by
eSpeak NG, the speech synthesizer in the toolchain. Recordings are WAV files
named after the line, in the game's `voices/` directory (or written there by
assets.py): `tools/maniac voices PATH` lists every line with its name.

    hero = game.actor("hero", "you", voice=Voice("en-gb", pitch=40))

What SCUMM v6 talkies did, and the engine still does (Sound::startTalkSound
and processSfxQueues in ScummVM): each voice is a VOC file in the game's SOU
file, ahead of it a list of times, in ticks of 1/60 s, at which the
speaker's mouth closes and opens again. The engine starts the speaker's
talkStart animation when a line begins and switches between talkStop and
talkStart at those times. The build works them out from how loud the voice
is (`mouth`), so recordings and synthesized lines move the mouth alike.
"""

from __future__ import annotations

import hashlib
import math
import re
import subprocess
import tempfile
from dataclasses import asdict, dataclass, field
from pathlib import Path

from ..base import lines as manifest
from ..base.toolchain import TOOLCHAIN, tool
from . import sound

ESPEAK_DATA = TOOLCHAIN / "share"           # holds espeak-ng-data
RATE = 22050                                # what eSpeak NG writes; recordings are resampled to it
TICKS = 60                                  # the engine's speech clock, ticks a second
# The engine keeps 64 mouth times and asserts there are at most 62.
MAX_TIMES = 62
# v6 talkies switch the mouth this many ticks before a time says
# (Sound::isMouthSyncOff: pos + 10 > time); the build writes each time
# that much later, so the mouth moves when the voice does.
ENGINE_LEAD = 9
# How loud a tick must be, relative to the line's loudest, for the mouth to
# be open; shorter openings and closings than MIN_TICKS are smoothed away,
# as the eye wouldn't catch them (a frame is 2 ticks at 30 frames a second).
OPEN_LEVEL = 0.2
MIN_TICKS = 4
PEAK = 0.8                                  # synthesized lines are normalized to this level
PITCHES = range(0, 100)
SPEEDS = range(80, 451)
RECORDINGS = "voices"                       # where a game's recordings are


class VoiceError(Exception):
    pass


@dataclass(frozen=True)
class Voice:
    """How eSpeak NG speaks an actor's lines: a `language` (en, en-gb,
    en-us, de, fr, it, ...: `toolchain/bin/espeak-ng --voices` lists them),
    a `variant` (a voice of eSpeak NG's: Annie, Andy, Edward, ...: the
    files in toolchain/share/espeak-ng-data/voices/!v), a `pitch` (0-99,
    50 the language's own) and a `speed` (words a minute, 80-450)."""

    language: str = "en"
    variant: str | None = None
    pitch: int = 50
    speed: int = 175

    def __post_init__(self):
        if not re.fullmatch(r"[a-z]{2,3}(-[\w-]+)?", self.language):
            raise VoiceError(f"voice language {self.language!r}: use a code such as en, en-gb or de")
        if self.variant is not None and not re.fullmatch(r"[\w-]+", self.variant):
            raise VoiceError(f"voice variant {self.variant!r}: use the name of one, such as Annie")
        if self.pitch not in PITCHES:
            raise VoiceError(f"voice pitch {self.pitch}: from {PITCHES[0]} to {PITCHES[-1]}")
        if self.speed not in SPEEDS:
            raise VoiceError(f"voice speed {self.speed}: from {SPEEDS[0]} to {SPEEDS[-1]} words a minute")

    def describe(self) -> str:
        parts = [self.language + (f"+{self.variant}" if self.variant else "")]
        if self.pitch != 50:
            parts.append(f"pitch {self.pitch}")
        if self.speed != 175:
            parts.append(f"speed {self.speed}")
        return ", ".join(parts)


def variants() -> list[str]:
    """The variants eSpeak NG has (Voice.variant)."""
    return sorted(p.name for p in (ESPEAK_DATA / "espeak-ng-data" / "voices" / "!v").iterdir())


def check(voice: Voice) -> None:
    """Raise VoiceError unless eSpeak NG has `voice`'s language and variant
    (it would speak an unknown variant in the language's own voice)."""
    if voice.variant is not None and voice.variant not in variants():
        raise VoiceError(f"eSpeak NG has no voice variant {voice.variant!r} (it has: {', '.join(variants())})")
    proc = subprocess.run([str(tool("espeak-ng")), f"--path={ESPEAK_DATA}", "-q", "-v", voice.language, "."],
                          capture_output=True, text=True)
    if proc.returncode != 0:
        raise VoiceError(f"eSpeak NG has no language {voice.language!r} "
                         f"(toolchain/bin/espeak-ng --voices lists them)")


def synthesize(text: str, voice: Voice) -> sound.Wave:
    """`text` spoken by eSpeak NG in `voice` (see `check`)."""
    name = voice.language + (f"+{voice.variant}" if voice.variant else "")
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / "line.wav"
        proc = subprocess.run(
            [str(tool("espeak-ng")), f"--path={ESPEAK_DATA}", "--stdin", "-v", name,
             "-p", str(voice.pitch), "-s", str(voice.speed), "-w", str(wav)],
            input=text, capture_output=True, text=True)
        if proc.returncode != 0 or not wav.is_file():
            why = (proc.stderr or proc.stdout).strip() or f"exit status {proc.returncode}"
            raise VoiceError(f"eSpeak NG can't speak in {name!r}: {why}")
        w = sound.read_wav(wav)
    if w.peak == 0:
        raise VoiceError(f"eSpeak NG said nothing for {text!r}")
    return w.resample(RATE).normalize(PEAK)


def line_id(speaker: str, text: str) -> str:
    """The name of a line: its speaker, its first words and a hash of the
    whole text, so it stays the same until the text changes."""
    words = re.findall(r"[a-z0-9]+", text.lower())[:5]
    digest = hashlib.sha1(text.encode()).hexdigest()[:4]
    return "_".join([speaker, *words, digest])


def mouth(w: sound.Wave) -> list[tuple[int, int]]:
    """When the mouth is open while `w` plays: [start, end) in ticks of
    1/60 s, where the voice is loud (see OPEN_LEVEL and MIN_TICKS)."""
    per_tick = w.rate / TICKS
    n = math.ceil(len(w.samples) / per_tick)
    levels = []
    for t in range(n):
        chunk = w.samples[round(t * per_tick):round((t + 1) * per_tick)]
        levels.append(math.sqrt(sum(s * s for s in chunk) / len(chunk)) if chunk else 0.0)
    loudest = max(levels, default=0.0)
    if loudest == 0:
        return []
    runs: list[list[int]] = []
    for t, level in enumerate(levels):
        if level >= OPEN_LEVEL * loudest:
            if runs and runs[-1][1] == t:
                runs[-1][1] = t + 1
            else:
                runs.append([t, t + 1])
    # Close short gaps, then drop what is still too short to see.
    merged: list[list[int]] = []
    for r in runs:
        if merged and r[0] - merged[-1][1] < MIN_TICKS:
            merged[-1][1] = r[1]
        else:
            merged.append(r)
    return [(a, b) for a, b in merged if b - a >= MIN_TICKS]


def sync_times(opens: list[tuple[int, int]], ticks: int) -> list[int]:
    """The engine's mouth times for a voice `ticks` long whose mouth is open
    during `opens`: when it closes and opens again, in turn. The mouth is
    open as a line starts; it closes for good when the voice ends."""
    opens = list(opens)
    # Fewer times than the engine keeps: close the shortest gaps first.
    while 2 * len(opens) > MAX_TIMES:
        i = min(range(len(opens) - 1), key=lambda k: (opens[k + 1][0] - opens[k][1], k))
        opens[i:i + 2] = [(opens[i][0], opens[i + 1][1])]
    times: list[int] = []
    if not opens:
        times.append(0)                                 # closed throughout
    elif opens[0][0] > 0:
        times += [0, opens[0][0]]                       # quiet first: close at once
    for i, (_, end) in enumerate(opens):
        if end >= ticks:
            break                                       # open until the voice ends
        times.append(end)
        if i + 1 < len(opens):
            times.append(opens[i + 1][0])
    return [t + ENGINE_LEAD for t in times]


@dataclass
class Line:
    """A voiced line, as the build made it."""

    id: str
    speaker: str
    text: str
    source: str                         # "recording" or "espeak"
    seconds: float
    mouth: list[tuple[int, int]]        # open, in ticks
    times: list[int] = field(default_factory=list)   # the engine's mouth times

    @property
    def symbol(self) -> str:
        """Its name in the generated ScummC sources (and the symbol table)."""
        return f"voice_{self.id}"

    @property
    def file(self) -> str:
        return f"{self.symbol}.voc"


class Voicing:
    """The lines a build voices: each written once to OUT/voice_ID.voc."""

    def __init__(self, out: Path):
        self.out = Path(out)
        self.lines: dict[str, Line] = {}
        self.unvoiced: dict[str, tuple[str, str]] = {}     # id -> (speaker, text)
        recordings = self.out / RECORDINGS
        self.recordings = {p.stem: p for p in sorted(recordings.glob("*.wav"))} if recordings.is_dir() else {}

    def line(self, speaker: str, voice: Voice | None, text: str) -> Line | None:
        """The voiced line `text` of `speaker`, made the first time it is
        asked for; None when it has no recording and the speaker no voice."""
        lid = line_id(speaker, text)
        if lid in self.lines:
            return self.lines[lid]
        if lid in self.recordings:
            try:
                w = sound.read_wav(self.recordings[lid]).resample(RATE)
            except sound.SoundError as e:
                raise VoiceError(str(e)) from None
            if w.peak > 1.0 or w.peak == 0:
                raise VoiceError(f"{RECORDINGS}/{lid}.wav is silent or clips")
            source = "recording"
        elif voice is not None:
            w = synthesize(text, voice)
            source = "espeak"
        else:
            self.unvoiced[lid] = (speaker, text)
            return None
        opens = mouth(w)
        ticks = math.ceil(w.seconds * TICKS)
        line = Line(lid, speaker, text, source, round(w.seconds, 3), opens, sync_times(opens, ticks))
        try:
            sound.save_voc(w, self.out / line.file, RATE)
        except sound.SoundError as e:
            raise VoiceError(f"line {lid}: {e}") from None
        self.lines[lid] = line
        return line

    def unused_recordings(self) -> list[str]:
        return [f"{RECORDINGS}/{lid}.wav" for lid in self.recordings if lid not in self.lines]

    def save(self) -> Path:
        """Write every line, voiced or not, beside the game (maniac.base.lines)."""
        return manifest.save(self.out, [asdict(ln) for ln in self.lines.values()]
                             + [{"id": lid, "speaker": s, "text": t, "source": None}
                                for lid, (s, t) in self.unvoiced.items()])
