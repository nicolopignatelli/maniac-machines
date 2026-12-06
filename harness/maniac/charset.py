# SPDX-License-Identifier: GPL-3.0-or-later
"""Render TrueType fonts into SCUMM v6 charsets (CHAR resources).

ScummC's `char` tool can do plain one-colour charsets; this module adds what
readable game text needs: an outline or drop shadow, and line spacing. Glyphs
are rendered with FreeType (through Pillow) without anti-aliasing, so pixel
fonts must be used at their design size or a multiple of it.

Charset colours: pixel value 1 is the glyph and is drawn in the current text
colour (e.g. an actor's talk colour); value 2 is the outline or shadow and is
drawn with room palette entry `outline_color` (a script can change it later
with setCharsetColors).
"""

from __future__ import annotations

import shutil
import struct
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .session import TOOLCHAIN

FONTS = TOOLCHAIN / "share" / "maniac" / "fonts"
STYLES = ("plain", "outline", "shadow")


def font_path(name: str) -> Path:
    """A font installed in the toolchain by tools/bootstrap (see deps.lock)."""
    path = FONTS / f"{name}.ttf"
    if not path.is_file():
        have = ", ".join(sorted(f.stem for f in FONTS.glob("*.ttf"))) or "(none)"
        raise FileNotFoundError(f"no toolchain font {name!r}; installed: {have}")
    return path


def cmap_codepoints(path: str | Path) -> set[int]:
    """Code points a TrueType/OpenType font maps (cmap formats 4 and 12)."""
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
    ft = ImageFont.truetype(str(fpath), size=px)
    mapped = cmap_codepoints(fpath)

    # Byte values are Latin-1 code points, as in ScummC's `char`.
    glyphs: dict[int, tuple[int, int, int, list[list[int]]]] = {}
    for code in range(32, 255):
        if code in mapped:
            glyphs[code] = _render(ft, chr(code), px)
    if not glyphs:
        raise ValueError(f"{fpath}: no Latin-1 glyphs")

    top = max(t for _, _, t, _ in glyphs.values())
    bottom = min(t - len(r) for _, _, t, r in glyphs.values() if r)
    grow = {"plain": 0, "outline": 2, "shadow": 1}[style]
    height = top - bottom + grow + line_gap
    bpp = 1 if style == "plain" else 2
    num = max(glyphs) + 1

    blobs: dict[int, bytes] = {}
    for code, (advance, left, gtop, rows) in glyphs.items():
        rows, dx, _ = _decorate(rows, style)
        x = left + dx
        # Rows from the top of the line; the outline grows both the line and
        # the glyph by one row on top, so the difference is unchanged.
        y = top - gtop if rows else 0
        gw = len(rows[0]) if rows else 0
        w = max(advance - x, gw)  # SCUMM advances by x + w
        h = len(rows)
        if not (-128 <= x < 128 and -128 <= y < 128 and w < 256 and h < 256):
            raise ValueError(f"glyph {code} is too large for a SCUMM charset")
        bits = []
        for r in rows:
            bits.extend(r + [0] * (w - gw))
        packed = bytearray()
        acc, used = 0, 0
        for v in bits:
            acc = (acc << bpp) | v
            used += bpp
            if used == 8:
                packed.append(acc)
                acc, used = 0, 0
        if used:
            packed.append(acc << (8 - used))
        blobs[code] = struct.pack("<BBbb", w, h, x, y) + bytes(packed)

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
    # Keep the font's license with the game: the glyphs end up in its data files.
    license_file = fpath.with_suffix(".OFL.txt")
    if license_file.is_file():
        shutil.copy2(license_file, path.parent / license_file.name)
    return path
