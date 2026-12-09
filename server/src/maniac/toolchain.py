# SPDX-License-Identifier: GPL-3.0-or-later
"""Where things are: the server's directory, the toolchain tools/bootstrap
builds, and what it installs. The server's, not the engine's alone: the
stash uses its utilities (eSpeak NG) too. It imports nothing else from
maniac (see maniac/__init__.py)."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]  # server/
TOOLCHAIN = ROOT / "toolchain"
BIN = TOOLCHAIN / "bin"
SCUMMC_INCLUDE = TOOLCHAIN / "share" / "scummc" / "include"
FONTS = TOOLCHAIN / "share" / "maniac" / "fonts"
SOUNDFONT = TOOLCHAIN / "share" / "maniac" / "soundfonts" / "MuseScore_General.sf3"
SRC = ROOT / "src"                         # where the maniac package is


class ToolchainMissing(SystemExit):
    pass


def tool(name: str) -> Path:
    """A toolchain program, or an explanation of how to get it."""
    p = BIN / name
    if not p.exists():
        raise ToolchainMissing(f"{p} is missing: run tools/bootstrap first")
    return p
