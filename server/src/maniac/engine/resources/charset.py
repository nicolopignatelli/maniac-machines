# SPDX-License-Identifier: GPL-3.0-or-later
"""Make SCUMM v6 charsets (CHAR resources) from TrueType fonts or from glyphs
drawn in a picture (a glyph sheet).

ScummC's `char` tool can do plain one-colour charsets; this module adds what
readable game text needs: an outline or drop shadow, and line spacing.
TrueType glyphs are rendered with FreeType (through Pillow) without
anti-aliasing, so pixel fonts must be used at their design size or a
multiple of it (make_charset). A font drawn pixel by pixel comes as a glyph
sheet: a picture with one glyph per cell of a grid (make_charset_from_sheet).

A charset's glyphs are at the bytes the Studio's code page gives their
characters (maniac.engine.resources.text), the bytes a game's text is
written in.

Charset colours: pixel value 1 is the glyph and is drawn in the current text
colour (e.g. an actor's talk colour); value 2 is the outline or shadow and is
drawn with room palette entry `outline_color` (a script can change it later
with setCharsetColors).
"""

from __future__ import annotations

import shutil
import struct
from dataclasses import dataclass, field
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from ...toolchain import FONTS
from . import text as code_page

STYLES = ("plain", "outline", "shadow")


def font_path(name: str) -> Path:
    """The file of the font `name`, installed in the toolchain by
    tools/bootstrap (see deps.lock)."""
    path = FONTS / f"{name}.ttf"
    if not path.is_file():
        have = ", ".join(sorted(f.stem for f in FONTS.glob("*.ttf"))) or "(none)"
        raise FileNotFoundError(f"no toolchain font {name!r}; installed: {have}")
    return path


def cmap_codepoints(path: str | Path) -> set[int]:
    """Code points the TrueType/OpenType font at `path` maps (cmap formats 4
    and 12)."""
    data = Path(path).read_bytes()
    num_tables = struct.unpack_from(">H", data, 4)[0]
    tables = {data[12 + 16 * i:16 + 16 * i]: struct.unpack_from(">II", data, 20 + 16 * i)
              for i in range(num_tables)}
    if b"cmap" not in tables:
        raise ValueError(f"{path}: no cmap table")
    base = tables[b"cmap"][0]
    out: set[int] = set()
    for i in range(struct.unpack_from(">H", data, base + 2)[0]):
        plat, enc, off = struct.unpack_from(">HHI", data, base + 4 + 8 * i)
        if (plat, enc) not in ((3, 1), (3, 10), (0, 3), (0, 4)):
            continue
        sub = base + off
        fmt = struct.unpack_from(">H", data, sub)[0]
        if fmt == 4:
            segs = struct.unpack_from(">H", data, sub + 6)[0] // 2
            ends = struct.unpack_from(f">{segs}H", data, sub + 14)
            starts = struct.unpack_from(f">{segs}H", data, sub + 16 + 2 * segs)
            deltas = struct.unpack_from(f">{segs}h", data, sub + 16 + 4 * segs)
            ro_pos = sub + 16 + 6 * segs
            ranges = struct.unpack_from(f">{segs}H", data, ro_pos)
            for s, (start, end, delta, ro) in enumerate(zip(starts, ends, deltas, ranges, strict=True)):
                for c in range(start, end + 1):
                    if c == 0xFFFF:
                        continue
                    if ro == 0:
                        gid = (c + delta) & 0xFFFF
                    else:
                        gpos = ro_pos + 2 * s + ro + 2 * (c - start)
                        gid = struct.unpack_from(">H", data, gpos)[0]
                        gid = (gid + delta) & 0xFFFF if gid else 0
                    if gid:
                        out.add(c)
        elif fmt == 12:
            groups = struct.unpack_from(">I", data, sub + 12)[0]
            for g in range(groups):
                start, end, gid = struct.unpack_from(">III", data, sub + 16 + 12 * g)
                out.update(c for c in range(start, end + 1) if gid + c - start)
    return out


def _render(font: ImageFont.FreeTypeFont, ch: str, px: int):
    """-> (advance, left, top, ink rows as lists of 0/1); top is above the baseline."""
    size = px * 4
    canvas = Image.new("L", (size, size), 0)
    draw = ImageDraw.Draw(canvas)
    draw.fontmode = "1"  # no anti-aliasing
    ox, oy = px, px * 3
    draw.text((ox, oy), ch, font=font, fill=255, anchor="ls")
    advance = round(font.getlength(ch))
    bbox = canvas.getbbox()
    if bbox is None:
        return advance, 0, 0, []
    x0, y0, x1, y1 = bbox
    px_ = canvas.load()
    assert px_ is not None
    rows = [[1 if px_[x, y] else 0 for x in range(x0, x1)] for y in range(y0, y1)]
    return advance, x0 - ox, oy - y0, rows


def _decorate(rows: list[list[int]], style: str) -> tuple[list[list[int]], int, int]:
    """Add the outline/shadow (value 2). -> (rows, dx, dy) where dx/dy is how far
    the glyph's top-left moved (negative: grew to the left/top)."""
    if style == "plain" or not rows:
        return rows, 0, 0
    h, w = len(rows), len(rows[0])
    if style == "shadow":
        out = [[0] * (w + 1) for _ in range(h + 1)]
        for y in range(h):
            for x in range(w):
                if rows[y][x]:
                    out[y + 1][x + 1] = 2
        for y in range(h):
            for x in range(w):
                if rows[y][x]:
                    out[y][x] = 1
        return out, 0, 0
    out = [[0] * (w + 2) for _ in range(h + 2)]
    for y in range(h):
        for x in range(w):
            if rows[y][x]:
                for dy in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        out[y + 1 + dy][x + 1 + dx] = 2
    for y in range(h):
        for x in range(w):
            if rows[y][x]:
                out[y + 1][x + 1] = 1
    return out, -1, -1


def make_charset(path: str | Path, font: str | Path, px: int, style: str = "outline",
                 line_gap: int = 1, outline_color: int = 0) -> Path:
    """Write a SCUMM charset for `font` (a toolchain font name or a .ttf/.otf path).

    px:            em size in pixels (pixel fonts: their design size, e.g. 8)
    style:         "plain", "outline" (1px all round) or "shadow" (1px down-right)
    line_gap:      extra pixels between wrapped lines
    outline_color: room palette index for the outline/shadow
    """
    if style not in STYLES:
        raise ValueError(f"style must be one of {STYLES}")
    fpath = Path(font) if Path(font).suffix else font_path(str(font))
    # The basic layout draws each character by its own glyph, as ScummC's
    # `char` does: no shaping, whichever libraries Pillow has.
    ft = ImageFont.truetype(str(fpath), size=px, layout_engine=ImageFont.Layout.BASIC)
    mapped = cmap_codepoints(fpath)

    # Each character the font has, at the code page's byte for it.
    glyphs: dict[int, tuple[int, int, int, list[list[int]]]] = {}
    for ch, code in code_page.CODE_PAGE.items():
        if ord(ch) in mapped:
            glyphs[code] = _render(ft, ch, px)
    if not glyphs:
        raise ValueError(f"{fpath}: no glyph for any character game text can hold")
    path = _write_glyphs(path, glyphs, style, line_gap, outline_color)
    # Keep the font's license with the game: the glyphs end up in its data files.
    license_file = fpath.with_suffix(".OFL.txt")
    if license_file.is_file():
        shutil.copy2(license_file, path.parent / license_file.name)
    return path


def make_charset_from_sheet(path: str | Path, sheet: str | Path, chars: str, cell: tuple[int, int],
                            style: str = "outline", line_gap: int = 1, outline_color: int = 0,
                            spacing: int = 1, space_width: int | None = None, monospace: bool = False) -> Path:
    """Write to `path` a SCUMM charset for a font drawn in the picture `sheet`.

    sheet:         a picture (PNG, BMP...) cut into a grid of `cell` (width,
                   height) cells, read left to right then top to bottom, one
                   glyph per cell for each character of `chars` in turn; a
                   pixel of any colour but the background (the sheet's top
                   left pixel) is ink. The cells' bottom row is the baseline.
    chars:         the characters drawn, in the cells' order, each one game
                   text can hold (maniac.engine.resources.text); a space
                   draws nothing
    style:         "plain", "outline" (1px all round) or "shadow" (1px down-right)
    line_gap:      extra pixels between wrapped lines
    outline_color: room palette index for the outline/shadow
    spacing:       pixels between a glyph's ink and the next glyph's
                   (proportional fonts)
    space_width:   how far a space moves the pen (default half a cell, or a
                   cell with `monospace`)
    monospace:     every glyph moves the pen by the cell's width, its ink
                   where the cell has it
    """
    if style not in STYLES:
        raise ValueError(f"style must be one of {STYLES}")
    try:
        codes = code_page.encode(chars)
    except code_page.UnwritableText as e:
        raise ValueError(f"{sheet}: {e}") from None
    if len(set(chars)) != len(chars):
        raise ValueError(f"{sheet}: a character is drawn twice")
    cw, ch = cell
    img = Image.open(sheet).convert("RGBA")
    columns = img.width // cw
    if columns < 1 or len(chars) > columns * (img.height // ch):
        raise ValueError(f"{sheet}: {len(chars)} characters don't fit its {cw}x{ch} cells "
                         f"({img.width}x{img.height} pixels)")
    pixels = img.load()
    assert pixels is not None
    background = pixels[0, 0]
    glyphs: dict[int, tuple[int, int, int, list[list[int]]]] = {}
    for i, (c, code) in enumerate(zip(chars, codes, strict=True)):
        x0, y0 = (i % columns) * cw, (i // columns) * ch
        ink = [[1 if pixels[x0 + x, y0 + y] != background else 0 for x in range(cw)] for y in range(ch)]
        cols = [x for x in range(cw) if any(r[x] for r in ink)]
        rows_inked = [y for y in range(ch) if any(ink[y])]
        if not cols:
            if c != " ":
                raise ValueError(f"{sheet}: the cell of {c!r} (number {i + 1}) is empty")
            glyphs[code] = (space_width if space_width is not None else cw if monospace else cw // 2, 0, 0, [])
            continue
        if c == " ":
            raise ValueError(f"{sheet}: the space's cell (number {i + 1}) has ink")
        left, right = cols[0], cols[-1] + 1
        top, bottom = rows_inked[0], rows_inked[-1] + 1
        rows = [r[left:right] for r in ink[top:bottom]]
        advance = cw if monospace else right - left + spacing
        glyphs[code] = (advance, left if monospace else 0, ch - top, rows)
    return _write_glyphs(path, glyphs, style, line_gap, outline_color)


def _write_glyphs(path: str | Path, glyphs: dict[int, tuple[int, int, int, list[list[int]]]], style: str,
                  line_gap: int, outline_color: int) -> Path:
    """Place `glyphs` (code -> advance, left of the pen, top above the
    baseline, ink rows) on lines, add the `style`'s outline or shadow, and
    write the charset."""
    top = max(t for _, _, t, _ in glyphs.values())
    bottom = min((t - len(r) for _, _, t, r in glyphs.values() if r), default=0)
    grow = {"plain": 0, "outline": 2, "shadow": 1}[style]
    height = top - bottom + grow + line_gap
    bpp = 1 if style == "plain" else 2

    placed: dict[int, tuple[int, int, int, list[list[int]]]] = {}
    for code, (advance, left, gtop, rows) in glyphs.items():
        rows, dx, _ = _decorate(rows, style)
        x = left + dx
        # Rows from the top of the line; the outline grows both the line and
        # the glyph by one row on top, so the difference is unchanged.
        y = top - gtop if rows else 0
        gw = len(rows[0]) if rows else 0
        w = max(advance - x, gw)  # SCUMM advances by x + w
        placed[code] = (x, y, w, [r + [0] * (w - gw) for r in rows])
    return write_charset(path, placed, height, bpp, outline_color)


def write_charset(path: str | Path, glyphs: dict[int, tuple[int, int, int, list[list[int]]]], height: int,
                  bpp: int = 2, outline_color: int = 0) -> Path:
    """Write to `path` a SCUMM v6 charset: `glyphs` gives, for each byte
    value, (x, y, width, rows), rows being `width` pixel values each (0
    transparent, 1 the text colour, 2 the outline); `height` is the line
    height, `bpp` the bits per pixel (1 without an outline), `outline_color`
    the room palette index of value 2."""
    blobs: dict[int, bytes] = {}
    for code, (x, y, w, rows) in glyphs.items():
        h = len(rows)
        if not (-128 <= x < 128 and -128 <= y < 128 and w < 256 and h < 256):
            raise ValueError(f"glyph {code} is too large for a SCUMM charset")
        packed = bytearray()
        acc, used = 0, 0
        for v in (v for r in rows for v in r):
            acc = (acc << bpp) | v
            used += bpp
            if used == 8:
                packed.append(acc)
                acc, used = 0, 0
        if used:
            packed.append(acc << (8 - used))
        blobs[code] = struct.pack("<BBbb", w, h, x, y) + bytes(packed)
    num = max(glyphs) + 1
    table, body, off = b"", b"", 4 + num * 4
    for code in range(num):
        if code in blobs:
            table += struct.pack("<I", off)
            body += blobs[code]
            off += len(blobs[code])
        else:
            table += struct.pack("<I", 0)

    # Colour map for pixel values 1..15: 1 is replaced by the text colour.
    colors = bytes([15, outline_color] + [0] * 13)
    data = struct.pack("<BBH", bpp, height, num) + table + body
    size = 4 + 2 + 15 + len(data)
    out = b"CHAR" + struct.pack(">I", 8 + size) + struct.pack("<IH", size - 15, 0x0363) + colors + data
    path = Path(path)
    path.write_bytes(out)
    return path


@dataclass(frozen=True)
class Glyph:
    x: int          # offsets from the pen, as drawn
    y: int
    width: int
    height: int


@dataclass
class Charset:
    """A SCUMM v6 charset's measures, as the engine reads them: the line
    `height`, and the `glyphs` by byte value."""
    height: int                                  # the line height
    glyphs: dict[int, Glyph] = field(default_factory=dict)

    def width(self, text: str) -> int:
        """How wide `text` is drawn on its own (a verb, a line), as the
        engine ends its rectangle: each glyph advances the pen by its x
        offset and its width, except the first, whose x offset the engine
        ignores (ScummEngine::drawString sets _disableOffsX). A byte the
        charset has no glyph for draws nothing and takes no room."""
        glyphs = [self.glyphs[c] for c in _bytes(text) if c in self.glyphs]
        return sum(g.x + g.width for g in glyphs) - (glyphs[0].x if glyphs else 0)

    def bottom(self, text: str) -> int:
        """The lowest row `text` draws, from its top: where the engine ends
        the text's rectangle."""
        return max((self.glyphs[c].y + self.glyphs[c].height
                    for c in _bytes(text) if c in self.glyphs), default=0)


def _bytes(text: str) -> bytes:
    """`text` as the engine gets it: its characters' bytes, those the code
    page has no byte for left out."""
    return bytes(b for c in text if (b := code_page.CODE_PAGE.get(c)) is not None)


def read_charset(path: str | Path) -> Charset:
    """Read the measures of the charset at `path`, written by make_charset,
    make_charset_from_sheet or ScummC's char."""
    data = Path(path).read_bytes()
    if data[:4] != b"CHAR":
        raise ValueError(f"{path}: not a SCUMM charset (no CHAR block)")
    base = 8 + 4 + 2 + 15              # block header, size, version, colour map
    _bpp, height, num = struct.unpack_from("<BBH", data, base)
    cs = Charset(height)
    for code in range(num):
        off = struct.unpack_from("<I", data, base + 4 + code * 4)[0]
        if off:
            w, h, x, y = struct.unpack_from("<BBbb", data, base + off)
            cs.glyphs[code] = Glyph(x, y, w, h)
    return cs
