# SPDX-License-Identifier: GPL-3.0-or-later
"""Independent decoders for the files our asset writers produce, so tests can
compare them with what ScummC's own tools produce."""

from __future__ import annotations

import struct
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Glyph:
    w: int
    h: int
    x: int
    y: int
    pixels: list[int]  # w*h values, row-major

    @property
    def advance(self) -> int:
        return self.x + self.w

    def ink(self, value: int | None = None) -> frozenset[tuple[int, int]]:
        """Pixel positions relative to the pen (x) and the line top (y)."""
        return frozenset((self.x + i % self.w, self.y + i // self.w)
                         for i, v in enumerate(self.pixels) if v and (value is None or v == value))


@dataclass
class Charset:
    bpp: int
    height: int
    colors: bytes  # colour map for pixel values 1..15
    glyphs: dict[int, Glyph]


def read_charset(path: str | Path) -> Charset:
    data = Path(path).read_bytes()
    assert data[:4] == b"CHAR", "not a CHAR resource"
    colors = data[14:29]
    f = data[29:]
    bpp, height, num = f[0], f[1], struct.unpack_from("<H", f, 2)[0]
    glyphs = {}
    for code in range(num):
        off = struct.unpack_from("<I", f, 4 + 4 * code)[0]
        if not off:
            continue
        w, h, x, y = struct.unpack_from("<BBbb", f, off)
        raw = f[off + 4:off + 4 + (w * h * bpp + 7) // 8]
        vals = []
        for byte in raw:
            for k in range(8 // bpp):
                vals.append((byte >> (8 - bpp * (k + 1))) & ((1 << bpp) - 1))
        glyphs[code] = Glyph(w, h, x, y, vals[:w * h])
    return Charset(bpp, height, colors, glyphs)


@dataclass
class BoxFile:
    boxes: list[tuple[str, list[tuple[int, int]], int, int, int]]  # name, points, mask, flags, scale
    boxd: bytes          # the whole boxd block
    matrix: list[dict[int, int]]  # per box: destination box -> next box
    scal: bytes


def read_box_file(path: str | Path) -> BoxFile:
    data = Path(path).read_bytes()
    assert data[:4] == b"boxd", "not a ScummC box file"
    end = struct.unpack_from(">I", data, 4)[0]
    pos, boxes = 8, []
    while pos < end:
        n = data[pos]
        name = data[pos + 1:pos + 1 + n].decode()
        pos += 1 + n
        c = struct.unpack_from("<8h", data, pos)
        mask, flags, scale = struct.unpack_from("<BBH", data, pos + 16)
        pos += 20
        boxes.append((name, [(c[0], c[1]), (c[2], c[3]), (c[4], c[5]), (c[6], c[7])], mask, flags, scale))
    assert data[end:end + 4] == b"BOXM"
    mlen = struct.unpack_from(">I", data, end + 4)[0]
    rle = data[end + 8:end + mlen]
    rows: list[dict[int, int]] = []
    i = 0
    while i < len(rle):
        if rle[i] == 0xFF:
            rows.append({})
            i += 1
            continue
        start, stop, via = rle[i:i + 3]
        for j in range(start, stop + 1):
            rows[-1][j] = via
        i += 3
    if rows and rows[-1] == {}:  # the terminating 0xFF
        rows.pop()
    scal = data[end + mlen:]
    return BoxFile(boxes, data[:end], rows, scal)


@dataclass
class IndexedBmp:
    width: int
    height: int
    ncolors: int
    pixels: list[list[int]]  # rows, top first


def read_indexed_bmp(path: str | Path) -> IndexedBmp:
    """Read an uncompressed 8-bit BMP's palette indices, as ScummC does
    (Pillow decodes black-and-white 8-bit BMPs as mode "1" and loses them)."""
    data = Path(path).read_bytes()
    offset, = struct.unpack_from("<I", data, 10)
    width, height, _planes, bpp, compression = struct.unpack_from("<iiHHI", data, 18)
    ncolors, = struct.unpack_from("<I", data, 46)
    if bpp != 8 or compression != 0:
        raise ValueError(f"{path}: {bpp} bpp, compression {compression}; expected plain 8-bit")
    stride = (width + 3) & ~3
    rows = [list(data[offset + y * stride:offset + y * stride + width]) for y in range(abs(height))]
    if height > 0:  # stored bottom-up
        rows.reverse()
    return IndexedBmp(width, abs(height), ncolors or 256, rows)


# The MAXS block of a SCUMM v6 index (scummc6.000), field by field.
MAXS_V6 = ("variables", None, "bit_variables", "local_objects", "arrays", None, "verbs", "fl_objects",
           "inventory", "rooms", "scripts", "sounds", "charsets", "costumes", "global_objects")


def read_index(path: str | Path) -> dict[str, int]:
    """The counts a SCUMM v6 index declares: its MAXS fields, and the number
    of objects in DOBJ (`dobj`)."""
    data = Path(path).read_bytes()
    out: dict[str, int] = {}
    pos = 0
    while pos + 8 <= len(data):
        tag, size = data[pos:pos + 4], struct.unpack(">I", data[pos + 4:pos + 8])[0]
        body = data[pos + 8:pos + size]
        if tag == b"MAXS":
            for name, value in zip(MAXS_V6, struct.unpack(f"<{len(MAXS_V6)}H", body[:2 * len(MAXS_V6)]),
                                   strict=True):
                if name:
                    out[name] = value
        elif tag == b"DOBJ":
            out["dobj"] = struct.unpack("<H", body[:2])[0]
        pos += size
    return out
