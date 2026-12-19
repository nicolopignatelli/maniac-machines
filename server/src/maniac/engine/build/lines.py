# SPDX-License-Identifier: GPL-3.0-or-later
"""The story's lines, as a build voiced them, beside the game's data:
`maniac build` writes them (lines.json, see maniac.stash.voice); the server
reads them to say which line a voice speaks, and `tools/maniac voices`
lists them, so an actor knows what to record and how to name it.

    {"lines": [{"id": "gardener_here_f17d", "speaker": "gardener", "text": "Here.",
                "source": "recording", "seconds": 0.8, "mouth": [[0, 18], [30, 48]],
                "times": [27, 39]}, ...]}

* id: the line's name; a recording of it is voices/ID.wav in the game.
* source: "recording", "espeak" (eSpeak NG spoke it, in the speaker's
  voice) or null (not voiced: shown as text only).
* seconds, mouth (when the mouth is open: [start, end) in ticks of 1/60 s)
  and times (the mouth times written for the engine): voiced lines only.
"""

from __future__ import annotations

import json
from pathlib import Path

FILE = "lines.json"


def save(out: str | Path, lines: list[dict]) -> Path:
    """Write `lines` beside the game built in `out`; the file's path."""
    path = Path(out) / FILE
    path.write_text(json.dumps({"lines": lines}, indent=1) + "\n")
    return path


def load(out: str | Path) -> list[dict]:
    """The lines of the game built in `out`; [] if it has none."""
    path = Path(out) / FILE
    if not path.is_file():
        return []
    return json.loads(path.read_text())["lines"]
