# SPDX-License-Identifier: GPL-3.0-or-later
"""A game's ScummC sources are UTF-8; the text in them (its strings and
character constants) goes into the game data in the Studio's code page
(maniac.engine.resources.text), one byte per character. `encode_source`
writes a source with its text in the code page, the rest of it (code,
comments) as it is, for ScummC to compile.
"""

from __future__ import annotations

from ..resources import text as code_page

__all__ = ["SourceTextError", "encode_source"]


class SourceTextError(ValueError):
    """A character in a source's text that the code page has no byte for, at
    `line` (from 1)."""

    def __init__(self, message: str, line: int):
        super().__init__(f"line {line}: {message}")
        self.line = line


def encode_source(source: str) -> bytes:
    """`source`, ScummC, as bytes: the characters of its strings and
    character constants in the code page, everything else in UTF-8. Raises
    SourceTextError for a character in its text the code page can't hold."""
    out = bytearray()
    i, n, line = 0, len(source), 1
    while i < n:
        c = source[i]
        if source.startswith("//", i):
            end = source.find("\n", i)
            end = n if end < 0 else end
        elif source.startswith("/*", i):
            end = source.find("*/", i + 2)
            end = n if end < 0 else end + 2
        elif c in "\"'":
            end = _closing(source, i)
            for ch in source[i:end]:
                if ch == "\n":   # an unclosed string: ScummC says so
                    line += 1
                    out.append(10)
                    continue
                b = code_page.CODE_PAGE.get(ch)
                if b is None:
                    raise SourceTextError(f"{ch!r} (U+{ord(ch):04X}) in {source[i:end][:60]} is not a character "
                                          "game text can hold (maniac.engine.resources.text)", line)
                out.append(b)
            i = end
            continue
        else:
            end = i + 1
        chunk = source[i:end]
        line += chunk.count("\n")
        out += chunk.encode()
        i = end
    return bytes(out)


def _closing(source: str, start: int) -> int:
    """Where the string or character constant opening at `start` ends (past
    its closing quote, or the end of the source)."""
    quote, i = source[start], start + 1
    while i < len(source):
        if source[i] == "\\":
            i += 2
            continue
        if source[i] == quote:
            return i + 1
        if source[i] == "\n" and quote == "'":
            return i
        i += 1
    return len(source)
