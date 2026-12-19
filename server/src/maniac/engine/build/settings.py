# SPDX-License-Identifier: GPL-3.0-or-later
"""A built game's settings for running it, beside its data: what a session
needs to know that the data doesn't say. `maniac build` writes them from
the story (game.json); `maniac start` reads them.

    {"music": "gm"}

* music: what plays the music. "adlib" (the default): an emulated AdLib, FM
  synthesis, the sound of most PCs of SCUMM's day. "gm": a General MIDI
  synthesizer (FluidLite with the toolchain's SoundFont).
"""

from __future__ import annotations

import json
from pathlib import Path

FILE = "game.json"
MUSIC = ("adlib", "gm")
DEFAULTS = {"music": "adlib"}


class SettingsError(Exception):
    pass


def check(settings: dict) -> dict:
    """`settings` if each is a known one with an allowed value; raises
    SettingsError otherwise."""
    unknown = sorted(set(settings) - set(DEFAULTS))
    if unknown:
        raise SettingsError(f"unknown settings: {', '.join(unknown)} (known: {', '.join(DEFAULTS)})")
    if settings.get("music", DEFAULTS["music"]) not in MUSIC:
        raise SettingsError(f"music {settings['music']!r}: one of {', '.join(MUSIC)}")
    return settings


def load(game_dir: Path) -> dict:
    """The settings of the game built in game_dir, with defaults for what it doesn't set."""
    path = Path(game_dir) / FILE
    data = json.loads(path.read_text()) if path.is_file() else {}
    return {**DEFAULTS, **check(data)}


def save(game_dir: Path, settings: dict) -> Path:
    """Write `settings` (checked) beside the game built in `game_dir`; the
    file's path."""
    path = Path(game_dir) / FILE
    path.write_text(json.dumps(check(settings), indent=1, sort_keys=True) + "\n")
    return path
