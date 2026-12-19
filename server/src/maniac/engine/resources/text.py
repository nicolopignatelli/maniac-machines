# SPDX-License-Identifier: GPL-3.0-or-later
"""Game text as SCUMM holds it: one byte per character, which a charset
draws by its byte (a charset has a glyph for each byte, whatever character
it stands for).

Every game made with the Studio writes its text in one code page, CODE_PAGE:
Windows-1252 (the letters of Western European languages, curly quotes,
dashes, the euro and trade mark signs...), except for three characters the
engine can't take at their Windows-1252 bytes and that go to bytes
Windows-1252 leaves unused instead: "@", which a v6 game never draws
(ScummEngine::convertMessageToString drops it), and "þ" and "ÿ", whose
bytes 0xFE and 0xFF start the engine's control codes (a new line, a wait, a
colour...). A build writes a game's text in it (maniac.engine.build.pipeline),
a charset draws its glyphs at the bytes it gives (maniac.engine.resources
.charset) and the bridge's text is read back with it
(maniac.engine.runtime.bridge).
"""

from __future__ import annotations

__all__ = ["CODE_PAGE", "CHARACTERS", "encode", "decode", "UnwritableText"]

# Windows-1252's bytes 0x80-0x9F (those Latin-1 gives to control codes);
# None where it has no character.
_CP1252_HIGH = ("€", None, "‚", "ƒ", "„", "…", "†", "‡", "ˆ", "‰", "Š", "‹", "Œ", None, "Ž", None,
                None, "‘", "’", "“", "”", "•", "–", "—", "˜", "™", "š", "›", "œ", None, "ž", "Ÿ")
# The characters the engine can't take at their own bytes, and where they go.
_MOVED = {"@": 0x81, "þ": 0x8D, "ÿ": 0x8F}


def _code_page() -> dict[str, int]:
    out = {chr(b): b for b in range(0x20, 0x7F)}
    out.update({c: 0x80 + i for i, c in enumerate(_CP1252_HIGH) if c is not None})
    out.update({chr(b): b for b in range(0xA0, 0x100)})
    out.update(_MOVED)
    return out


# Each character game text can hold, and the byte it is written as.
CODE_PAGE: dict[str, int] = _code_page()
# Every character game text can hold, by byte.
CHARACTERS = "".join(sorted(CODE_PAGE, key=CODE_PAGE.__getitem__))
_DECODE = {b: c for c, b in CODE_PAGE.items()}


class UnwritableText(ValueError):
    """Text with a character the code page has no byte for: the `character`,
    at `index` in the text."""

    def __init__(self, text: str, index: int):
        self.text, self.index, self.character = text, index, text[index]
        super().__init__(f"{self.character!r} (U+{ord(self.character):04X}) is not a character game text can "
                         f"hold (maniac.engine.resources.text)")


def encode(text: str) -> bytes:
    """`text` in the code page. Raises UnwritableText for a character it has
    no byte for (a control character among them)."""
    out = bytearray()
    for i, c in enumerate(text):
        b = CODE_PAGE.get(c)
        if b is None:
            raise UnwritableText(text, i)
        out.append(b)
    return bytes(out)


def decode(data: bytes) -> str:
    """`data`, bytes in the code page, as text; a byte it gives no character
    (a control code) stays as the character of the same number."""
    return "".join(_DECODE.get(b) or chr(b) for b in data)
