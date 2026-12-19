# SPDX-License-Identifier: GPL-3.0-or-later
"""Names and text a game gives become names and strings in its ScummC: what
they may be."""

from __future__ import annotations

import re

from ..engine.resources import text as code_page

__all__ = ["GameError", "SCUMMC_KEYWORDS", "identifier", "game_text", "string"]


class GameError(Exception):
    """A mistake in what a game says: its `message`, and `where` it says it
    (a file and a line, when known)."""

    def __init__(self, message: str, where: str | None = None):
        super().__init__(f"{where}: {message}" if where else message)
        self.where = where


# ScummC's keywords (scc_lexer.c): names in a game become names in ScummC.
SCUMMC_KEYWORDS = frozenset(
    "actor bit break byte case char chset class continue cost cutscene cycle default do else for global if "
    "int is local nibble object override return room script sound switch try unless until verb voice while "
    "word".split())


def identifier(kind: str, name: str, where: str | None, symbol: bool = False) -> str:
    """Check `name`, a `kind` of thing's name: an identifier (letters, digits,
    _). A `symbol` becomes a name in the compiled ScummC too, so it can't be
    one of ScummC's keywords. `where` says where the game gives it. Returns
    the name; raises GameError."""
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name or ""):
        raise GameError(f"{kind} name {name!r} must be an identifier (letters, digits, _)", where)
    if symbol and name in SCUMMC_KEYWORDS:
        raise GameError(f"{kind} name {name!r} is a word ScummC keeps for itself; choose another", where)
    return name


def game_text(kind: str, text: str, where: str | None) -> str:
    """Check `text`, a `kind` of text the game shows: characters game text
    can hold (maniac.engine.resources.text). `where` says where the game
    gives it. Returns the text; raises GameError."""
    if not isinstance(text, str):
        raise GameError(f"{kind} must be text, not {type(text).__name__}", where)
    try:
        code_page.encode(text)
    except code_page.UnwritableText as e:
        raise GameError(f"{kind} {text!r}: {e}", where) from None
    return text


def string(text: str) -> str:
    """`text` as a ScummC string: in double quotes, with ScummC's escapes for
    the characters its strings give a meaning (" \\ %)."""
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"').replace("%", "%%") + '"'
