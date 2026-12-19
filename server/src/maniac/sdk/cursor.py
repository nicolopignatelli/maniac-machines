# SPDX-License-Identifier: GPL-3.0-or-later
"""The mouse pointer."""

from __future__ import annotations

from dataclasses import dataclass

__all__ = ["Cursor"]


@dataclass
class Cursor:
    """The mouse pointer: a picture (`image`, a BMP an assets script makes),
    the point in it that clicks (`hotspot`, x and y from its top left), and the
    palette index drawn transparent (`transparent`)."""
    image: str
    hotspot: tuple[int, int]
    transparent: int = 255
