# SPDX-License-Identifier: GPL-3.0-or-later
"""Generate SCUMM v6 assets from code: palettes, indexed BMPs, sprites, walkboxes.

Game asset scripts import this module (it is on PYTHONPATH when run by
`maniac build`). Everything here writes the plain files ScummC consumes, so
no GTK editor is needed.

SCUMM v6 conventions worth knowing:
- A room has one 256-colour palette, taken from its background BMP. Object
  images, the cursor and text all use indices into that palette.
- Room images and object images must have widths and heights that are
  multiples of 8.
- A costume BMP has its own small palette (16 or 32 entries). Pixel value i
  is drawn with room palette entry `first + i`, where `first` comes from
  `palette([first-last])` in the .scost file. Pixel 0 is transparent.
- Text is drawn with a charset; make one from a TrueType font with
  `make_charset` (see maniac.charset).
"""

from __future__ import annotations

import struct
from dataclasses import dataclass
from pathlib import Path

from PIL import Image

from .charset import font_path, make_charset  # noqa: F401  (re-exported for asset scripts)

# The 16 EGA colours. SCUMM games conventionally keep them at indices 0-15,
# and the stock charsets draw text with them (15 = white, 14 = yellow, ...).
EGA = [
    (0, 0, 0), (0, 0, 170), (0, 170, 0), (0, 170, 170),
    (170, 0, 0), (170, 0, 170), (170, 85, 0), (170, 170, 170),
    (85, 85, 85), (85, 85, 255), (85, 255, 85), (85, 255, 255),
    (255, 85, 85), (255, 85, 255), (255, 255, 85), (255, 255, 255),
]


class Palette:
    """A 256-entry room palette with named slots.

    >>> pal = Palette()                 # 0-15 are the EGA colours
    >>> sky = pal.add("sky", (20, 24, 60))
    >>> pal["sky"]
    16
    """

    def __init__(self, base: list[tuple[int, int, int]] | None = None):
        self.colors: list[tuple[int, int, int]] = list(EGA if base is None else base)
        self.names: dict[str, int] = {}
        self._next = len(self.colors)

    def add(self, name: str, rgb: tuple[int, int, int], index: int | None = None) -> int:
        """Name a colour; put it in the next free slot unless `index` is given."""
        if index is None:
            index = self._next
            self._next += 1
        if index > 255:
            raise ValueError("palette is full")
        while len(self.colors) <= index:
            self.colors.append((0, 0, 0))
        self.colors[index] = rgb
        self.names[name] = index
        return index

    def ramp(self, name: str, start: tuple[int, int, int], end: tuple[int, int, int],
             steps: int) -> list[int]:
        """Add `steps` colours fading from start to end, named name0..nameN."""
        out = []
        for i in range(steps):
            t = i / max(steps - 1, 1)
            rgb = tuple(round(a + (b - a) * t) for a, b in zip(start, end))
            out.append(self.add(f"{name}{i}", rgb))  # type: ignore[arg-type]
        return out

    def __getitem__(self, name: str) -> int:
        return self.names[name]

    def flat(self, size: int = 256) -> list[int]:
        cols = (self.colors + [(0, 0, 0)] * size)[:size]
        return [c for rgb in cols for c in rgb]


def save_bmp(img: Image.Image, path: str | Path, palette: Palette | list[tuple[int, int, int]],
             ncolors: int = 256) -> Path:
    """Write an 8-bit indexed BMP with exactly `ncolors` palette entries."""
    if img.mode != "P":
        raise ValueError("save_bmp needs a mode 'P' image whose pixels are palette indices")
    if isinstance(palette, Palette):
        flat = palette.flat(ncolors)
    else:
        flat = [c for rgb in (list(palette) + [(0, 0, 0)] * ncolors)[:ncolors] for c in rgb]
    out = img.copy()
    out.putpalette(flat)
    path = Path(path)
    out.save(path, format="BMP")
    return path


def check_size(img: Image.Image, what: str) -> None:
    w, h = img.size
    if w % 8 or h % 8:
        raise ValueError(f"{what} is {w}x{h}; SCUMM needs multiples of 8")


# -- pixel art from text ----------------------------------------------------------

def sprite(rows: list[str], key: dict[str, int], outline: int | None = None) -> Image.Image:
    """Turn ASCII art into a 'P' image.

    Each character of `rows` is looked up in `key` (character -> palette
    index); '.' and ' ' are index 0. With `outline`, a one-pixel border of
    that index is drawn around the shape and the image grows by 1 on each side.
    """
    h, w = len(rows), max(len(r) for r in rows)
    pad = 1 if outline is not None else 0
    img = Image.new("P", (w + 2 * pad, h + 2 * pad), 0)
    px = img.load()
    assert px is not None
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch in ". ":
                continue
            px[x + pad, y + pad] = key[ch]
    if outline is not None:
        src = img.copy().load()
        assert src is not None
        for y in range(img.height):
            for x in range(img.width):
                if src[x, y]:
                    continue
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < img.width and 0 <= ny < img.height and src[nx, ny]:
                        px[x, y] = outline
                        break
    return img


def paste(dst: Image.Image, src: Image.Image, xy: tuple[int, int]) -> None:
    """Copy `src` onto `dst` at `xy`, treating index 0 in `src` as transparent."""
    dst.paste(src, xy, mask=src.point(lambda v: 255 if v else 0, "1"))


# -- walkboxes ----------------------------------------------------------------------

@dataclass
class Box:
    """A walkbox: four corners, in any order around the box (they are stored
    clockwise from the top-left corner, as the engine expects).

    Boxes that share an edge (same x for vertical edges, same y for horizontal
    ones, overlapping span) are connected. `scale` 255 means no scaling.
    """
    points: list[tuple[int, int]]
    name: str = ""
    mask: int = 0
    flags: int = 0
    scale: int = 255

    @classmethod
    def rect(cls, x1: int, y1: int, x2: int, y2: int, **kw) -> "Box":
        return cls([(x1, y1), (x2, y1), (x2, y2), (x1, y2)], **kw)


INVISIBLE = 0x80


def _neighbors(a: Box, b: Box) -> bool:
    # Same rule as ScummC's scc_box_are_neighbors.
    if a.flags & INVISIBLE or b.flags & INVISIBLE:
        return False
    pa, pb = a.points, b.points
    for n in range(len(pa)):
        m = (n + 1) % len(pa)
        for axis in (0, 1):  # 0: vertical side (same x), 1: horizontal side (same y)
            if pa[n][axis] != pa[m][axis]:
                continue
            other = 1 - axis
            f, l = sorted((pa[n][other], pa[m][other]))
            for i in range(len(pb)):
                j = (i + 1) % len(pb)
                if pb[i][axis] != pa[n][axis] or pb[j][axis] != pa[n][axis]:
                    continue
                f2, l2 = sorted((pb[i][other], pb[j][other]))
                if l < f2 or f > l2:
                    continue
                return True
    return False


def box_matrix(boxes: list[Box]) -> list[list[int]]:
    """Next-hop matrix (box 0 is the engine's dummy box) via Floyd-Warshall."""
    num = len(boxes) + 1
    dist = [[255] * num for _ in range(num)]
    nxt = [[255] * num for _ in range(num)]
    for i in range(num):
        for j in range(num):
            if i == j:
                dist[i][j], nxt[i][j] = 0, j
            elif i and j and _neighbors(boxes[i - 1], boxes[j - 1]):
                dist[i][j], nxt[i][j] = 1, j
    for k in range(num):
        for i in range(num):
            for j in range(num):
                if i != j and dist[i][j] > dist[i][k] + dist[k][j]:
                    dist[i][j] = dist[i][k] + dist[k][j]
                    nxt[i][j] = nxt[i][k]
    return nxt


def write_boxes(path: str | Path, boxes: list[Box],
                scale_slots: list[tuple[int, int, int, int]] | None = None) -> Path:
    """Write a ScummC box file (boxd + BOXM + SCAL), usable as `boxd = "..."`.

    Named boxes become symbols in the room's namespace, so scripts can say
    `setBoxFlags([ myBox ], 0x80)`.
    """
    body = b""
    for b in boxes:
        if len(b.points) != 4:
            raise ValueError("a box needs exactly 4 points")
        # Clockwise on screen (y grows downwards) means a positive shoelace sum.
        pts = list(b.points)
        area = sum(pts[i][0] * pts[(i + 1) % 4][1] - pts[(i + 1) % 4][0] * pts[i][1] for i in range(4))
        if area < 0:
            pts.reverse()
        # Like ScummC's box editor: start at the top-most, then left-most, corner.
        up = min(range(4), key=lambda i: (pts[i][1], i))
        up2 = min((i for i in range(4) if i != up), key=lambda i: (pts[i][1], i))
        if pts[up2][0] < pts[up][0]:
            up = up2
        pts = [pts[(up + i) % 4] for i in range(4)]
        name = b.name.encode()
        body += struct.pack("B", len(name)) + name
        body += struct.pack("<8h", *[c for p in pts for c in p])
        body += struct.pack("<BBH", b.mask, b.flags, b.scale)
    out = b"boxd" + struct.pack(">I", 8 + len(body)) + body

    m = box_matrix(boxes)
    num = len(m)
    rle = b""
    for i in range(num):
        rle += b"\xff"
        j = 0
        while j < num:
            v = m[i][j]
            if v == 255:
                j += 1
                continue
            start = j
            while j + 1 < num and m[i][j + 1] == v:
                j += 1
            rle += bytes((start, j, v))
            j += 1
    rle += b"\xff"
    out += b"BOXM" + struct.pack(">I", 8 + len(rle)) + rle

    slots = list(scale_slots or []) + [(0, 0, 0, 0)] * 4
    out += b"SCAL" + struct.pack(">I", 40) + b"".join(struct.pack("<4H", *s) for s in slots[:4])

    path = Path(path)
    path.write_bytes(out)
    return path
