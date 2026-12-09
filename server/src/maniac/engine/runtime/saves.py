# SPDX-License-Identifier: GPL-3.0-or-later
"""Saved games: where they are kept and what they are called.

The engine saves and loads (the bridge's `save SLOT NAME` / `load SLOT`, a
player's menu in a windowed session); this module decides where and names
the slots:

* Saves are kept with the built game, in GAME/saves/BUILD/, where BUILD
  identifies the game data (a hash of its files). A save only fits the build
  that made it: loading it into other data would run stale scripts and
  resource numbers, which the engine doesn't check. So each build has its own
  directory, and a save from an older build is never offered.
* A save's name is the description in its file's header (32 bytes, ScummVM's
  `SaveGameHeader`): the save files are the index of names, and a save made
  from the engine's menu has its name too.
"""

from __future__ import annotations

import gzip
import hashlib
import struct
from dataclasses import dataclass
from pathlib import Path

# The ScummVM target `maniac start` writes; the engine names save files
# TARGET.sNN (ScummEngine::makeSavegameName).
TARGET = "maniac"
SLOTS = range(1, 100)  # 0 is the engine's autosave
NAME_MAX = 31          # the header's 32 bytes end with a NUL
# The header: the tag "SCVM", then size and version (little-endian), then the name.
_HEADER = struct.Struct("<4sII32s")


class SaveError(Exception):
    pass


@dataclass
class Save:
    slot: int
    name: str
    path: Path


def data_files(game_dir: Path) -> list[Path]:
    """The game data: GAME.000, GAME.001, ... (index and resources)."""
    return sorted(p for p in game_dir.iterdir()
                  if p.is_file() and len(p.suffix) == 4 and p.suffix[1:].isdigit())


def build_id(game_dir: Path) -> str:
    """Identifies the game data: the same for an unchanged rebuild."""
    h = hashlib.sha256()
    for f in data_files(game_dir):
        h.update(f.name.encode() + b"\0" + f.read_bytes())
    return h.hexdigest()[:12]


def saves_dir(game_dir: Path) -> Path:
    return game_dir / "saves" / build_id(game_dir)


def read_name(path: Path) -> str | None:
    """The name in a save file's header, or None if it isn't a SCUMM save.
    ScummVM gzips save files when it has zlib (ours does)."""
    with open(path, "rb") as f:
        compressed = f.read(2) == b"\x1f\x8b"
    with (gzip.open if compressed else open)(path, "rb") as f:
        head = f.read(_HEADER.size)
    if len(head) < _HEADER.size:
        return None
    tag, _size, _ver, name = _HEADER.unpack(head)
    if tag != b"SCVM":
        return None
    return name.split(b"\0", 1)[0].decode("latin-1")


def save_path(directory: Path, slot: int) -> Path:
    return directory / f"{TARGET}.s{slot:02d}"


def list_saves(directory: Path) -> list[Save]:
    out = []
    for slot in SLOTS:
        p = save_path(directory, slot)
        if p.is_file() and (name := read_name(p)) is not None:
            out.append(Save(slot, name, p))
    return out


def check_name(name: str) -> None:
    if not name or len(name) > NAME_MAX or "\0" in name or not name.isprintable():
        raise SaveError(f"a save's name has 1-{NAME_MAX} printable characters: {name!r}")


def find(directory: Path, name: str) -> Save | None:
    return next((s for s in list_saves(directory) if s.name == name), None)


def slot_for(directory: Path, name: str) -> int:
    """The slot to save NAME in: its own if it exists (it is replaced), else
    the first free one."""
    check_name(name)
    saves = list_saves(directory)
    if same := next((s for s in saves if s.name == name), None):
        return same.slot
    used = {s.slot for s in saves} | {slot for slot in SLOTS if save_path(directory, slot).exists()}
    free = next((slot for slot in SLOTS if slot not in used), None)
    if free is None:
        raise SaveError(f"every slot ({SLOTS.start}-{SLOTS.stop - 1}) is in use in {directory}")
    return free


def in_other_builds(game_dir: Path, name: str) -> list[str]:
    """The builds other than the current one that have a save called NAME."""
    root, current = game_dir / "saves", build_id(game_dir)
    if not root.is_dir():
        return []
    return sorted(d.name for d in root.iterdir() if d.is_dir() and d.name != current and find(d, name))
