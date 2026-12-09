# SPDX-License-Identifier: GPL-3.0-or-later
"""Lip sync: the mouth times a SCUMM v6 voice carries.

What v6 talkies did, and the engine still does (Sound::startTalkSound and
processSfxQueues in ScummVM): each voice in the game's SOU file has ahead of
it a list of times, in ticks of 1/60 s, at which the speaker's mouth closes
and opens again; a voice is declared in ScummC with them:

    voice voice_LINE = { "LINE.voc", 27, 39 };

The engine starts the speaker's talkStart animation when a line begins and
switches between talkStop and talkStart at those times. `mouth` finds when
the mouth is open from how loud a voice is; `sync_times` turns that into the
times the engine reads.
"""

from __future__ import annotations

import math

from . import sound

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
