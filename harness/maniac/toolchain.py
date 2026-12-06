# SPDX-License-Identifier: GPL-3.0-or-later
"""Where things are: the repository, the toolchain tools/bootstrap builds, and
what it installs. The bottom layer of the harness: it imports nothing else
from maniac (see maniac/__init__.py)."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TOOLCHAIN = ROOT / "toolchain"
BIN = TOOLCHAIN / "bin"
SCUMMC_INCLUDE = TOOLCHAIN / "share" / "scummc" / "include"
FONTS = TOOLCHAIN / "share" / "maniac" / "fonts"
SOUNDFONT = TOOLCHAIN / "share" / "maniac" / "soundfonts" / "MuseScore_General.sf3"
HARNESS = ROOT / "harness"


class ToolchainMissing(SystemExit):
    pass


def tool(name: str) -> Path:
    """A toolchain program, or an explanation of how to get it."""
    p = BIN / name
    if not p.exists():
        raise ToolchainMissing(f"{p} is missing: run tools/bootstrap first")
    return p
