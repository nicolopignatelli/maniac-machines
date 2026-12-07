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
- Scenery that actors walk behind goes in z-planes (`save_zplane`); the
  walkbox an actor stands in picks the plane that covers it (`Box.mask`).
  `layout_floor` builds both for props standing on a floor.
- Text is drawn with a charset; make one from a TrueType font with
  `make_charset` (see maniac.charset).
- Sound effects are VOC files; make them with `maniac.assets.sound`
  (synthesised, or read from WAV files) and declare them in the story
  (`game.sound`). Music is MIDI files: `maniac.assets.music` writes them
  from notes (`game.music`).
- Translucency (light, shadows) is an actor in shadow mode: its pixels don't
  paint their own colour but recolour what is under them through the room's
  shadow table, which `setRoomShadow(r, g, b, first, last)` builds from the
  room palette. `Palette.shade` adds the colours that table needs and
  `shadow_table` predicts it.
"""

from __future__ import annotations

import re
import struct
from dataclasses import dataclass
from itertools import pairwise
from pathlib import Path

from PIL import Image

from . import music, sound  # noqa: F401  (maniac.assets.music and .sound, for asset scripts)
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
            rgb = tuple(round(a + (b - a) * t) for a, b in zip(start, end, strict=True))
            out.append(self.add(f"{name}{i}", rgb))  # type: ignore[arg-type]
        return out

    def __getitem__(self, name: str) -> int:
        return self.names[name]

    def shade(self, name: str, sources, scale: tuple[int, int, int]) -> tuple[int, int]:
        """Add the colours a translucent actor turns `sources` into.

        A shadow-mode actor recolours each pixel under it through the room's
        shadow table, which the engine builds when a script calls
        `setRoomShadow(r, g, b, first, last)`: every colour, its red, green and
        blue scaled by r/256, g/256 and b/256, is matched to the nearest colour
        among palette entries first..last. So for a light (scale > 256) or a
        shadow (< 256) to keep the hues of what it falls on, that range must
        hold the scaled colour of everything under it. This adds them, named
        name0, name1..., and returns (first, last) to pass to setRoomShadow
        along with the same scale.
        """
        targets: list[tuple[int, int, int]] = []
        for i in sources:
            t = _shaded(self.colors[i], scale)
            if t not in targets:
                targets.append(t)
        first = self._next
        for k, rgb in enumerate(targets):
            self.add(f"{name}{k}", rgb)
        return first, self._next - 1

    def flat(self, size: int = 256) -> list[int]:
        cols = (self.colors + [(0, 0, 0)] * size)[:size]
        return [c for rgb in cols for c in rgb]


def _shaded(rgb: tuple[int, int, int], scale: tuple[int, int, int]) -> tuple[int, int, int]:
    """The colour the engine looks for: 6-bit components scaled by scale/256."""
    return tuple(min(((c >> 2) * k) >> 8, 63) << 2 for c, k in zip(rgb, scale, strict=True))  # type: ignore[return-value]


def shadow_table(colors: list[tuple[int, int, int]], scale: tuple[int, int, int],
                 first: int, last: int) -> list[int]:
    """The shadow table setRoomShadow(r, g, b, first, last) builds (SCUMM v6).

    Entry i is the palette index a translucent actor turns colour i into.
    Mirrors ScummVM's ScummEngine::setShadowPalette: components are compared
    at 6 bits, by the sum of absolute differences, and the first best match
    wins. Use it to check a palette made with Palette.shade before building.
    """
    pal = (list(colors) + [(0, 0, 0)] * 256)[:256]
    table = []
    for rgb in pal:
        want = [((c >> 2) * k) >> 8 for c, k in zip(rgb, scale, strict=True)]
        best, best_sum = 0, 32000
        for j in range(first, last + 1):
            d = sum(abs((c >> 2) - w) for c, w in zip(pal[j], want, strict=True))
            if d < best_sum:
                best, best_sum = j, d
        table.append(best)
    return table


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


def write_still_costume(path: str | Path, picture: str, position: tuple[int, int],
                        colors: tuple[int, int] = (224, 239), talk: str | None = None) -> Path:
    """Write a costume (.scost) of one picture that never moves: a prop, a
    light, a person who slides when walking. `maniac build` compiles
    costumes assets.py writes, so the picture's position can come from the
    same numbers that drew it.

    position: where the picture's top left corner is, relative to the actor's
    position (its feet). colors: the room colours its pixels use (first, last).
    talk: a picture of the same size with the mouth open, shown while the
    actor talks (its talkStart animation; talkStop shows `picture` again).
    With a voice, the engine switches between the two as the mouth opens and
    closes (see maniac.voice).
    """
    path = Path(path)
    shown = {"init": "still", "stand": "still"}
    pictures = f'picture still = {{ path = "{picture}", position = {{ {position[0]}, {position[1]} }} }};\n'
    if talk is not None:
        shown.update(talkStart="talk", talkStop="still")
        pictures += f'picture talk = {{ path = "{talk}", position = {{ {position[0]}, {position[1]} }} }};\n'
    anims = "\n".join(f"anim {a} = {{ E = {{ main({p}) }}; W = {{ main({p}) }}; "
                      f"N = {{ main({p}) }}; S = {{ main({p}) }}; }};" for a, p in shown.items())
    path.write_text(
        "// SPDX-License-Identifier: GPL-3.0-or-later\n"
        f"// Generated by assets.py ({path.name}). Do not edit.\n"
        f"palette([{colors[0]}-{colors[1]}]);\n"
        + pictures + "limb main;\n" + anims + "\n")
    return path


def write_defines(path: str | Path, defines: dict[str, int], comment: str = "") -> Path:
    """Write a ScummC header of #defines, to hand numbers computed here
    (palette ranges, positions...) to the scripts: #include "NAME.sch"."""
    path = Path(path)
    lines = ["// SPDX-License-Identifier: GPL-3.0-or-later",
             f"// Generated by assets.py{': ' + comment if comment else ''}. Do not edit.", ""]
    for name, value in defines.items():
        if not name.isidentifier():
            raise ValueError(f"{name!r} is not a valid #define name")
        lines.append(f"#define {name} {int(value)}")
    path.write_text("\n".join(lines) + "\n")
    return path


def check_size(img: Image.Image, what: str) -> None:
    w, h = img.size
    if w % 8 or h % 8:
        raise ValueError(f"{what} is {w}x{h}; SCUMM needs multiples of 8")


def save_zplane(mask: Image.Image, path: str | Path) -> Path:
    """Write a z-plane: the scenery drawn in front of actors.

    `mask` is a mode "1", "L" or "P" image the size of the room's background
    (ScummC rejects any other size); every non-zero pixel is in front. Rooms
    list their planes in `zplane = { "plane1.bmp", ... }`. An actor is hidden
    behind the pixels of plane n while it stands in a walkbox whose `mask` is
    n; mask 0 keeps it in front of everything (see Box).
    """
    check_size(mask, "z-plane")
    bits = Image.frombytes("P", mask.size, coverage(mask).point(lambda v: v and 1).tobytes())
    return save_bmp(bits, path, [(0, 0, 0), (255, 255, 255)], ncolors=2)


def coverage(img: Image.Image) -> Image.Image:
    """A mode "L" mask, 255 where `img` is non-zero and 0 elsewhere.

    For mode "P" images this goes by palette index, not by the colour the
    index stands for, so index 0 is empty whatever colour the palette gives it.
    """
    if img.mode == "1":
        img = img.convert("L")
    if img.mode not in ("L", "P"):
        raise ValueError(f"expected a mode '1', 'L' or 'P' image, not {img.mode!r}")
    return Image.frombytes("L", img.size, bytes(255 if v else 0 for v in img.tobytes()))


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
    ones, overlapping span) are connected. `mask` n hides actors standing in
    the box behind z-plane n (see save_zplane); 0 keeps them in front of all
    scenery. `scale` 255 means no scaling.
    """
    points: list[tuple[int, int]]
    name: str = ""
    mask: int = 0
    flags: int = 0
    scale: int = 255

    @classmethod
    def rect(cls, x1: int, y1: int, x2: int, y2: int, **kw) -> Box:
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
            lo, hi = sorted((pa[n][other], pa[m][other]))
            for i in range(len(pb)):
                j = (i + 1) % len(pb)
                if pb[i][axis] != pa[n][axis] or pb[j][axis] != pa[n][axis]:
                    continue
                lo2, hi2 = sorted((pb[i][other], pb[j][other]))
                if hi < lo2 or lo > hi2:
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


# -- floors with props: walkboxes and z-planes together ---------------------------

MAX_ZPLANES = 7  # ScummVM accepts at most 8 z-buffers per room, the first being none


@dataclass
class Prop:
    """Scenery standing on the floor: a lamp post, a pillar, a table.

    `footprint` (x1, y1, x2, y2, inclusive, room coordinates) is where it
    stands: actors walk around it, are drawn behind the prop while their feet
    are further back than its front edge (y < y2) and in front of it from
    there on. `mask` is a room-sized image, non-zero where the prop is drawn;
    draw it with the same code that paints the prop into the background.
    """
    footprint: tuple[int, int, int, int]
    mask: Image.Image


@dataclass
class Floor:
    boxes: list[Box]
    zplanes: list[Image.Image]  # plane 1 first; save each with save_zplane


def layout_floor(area: tuple[int, int, int, int], props: list[Prop]) -> Floor:
    """Walkboxes and z-planes for a rectangular floor with props standing on it.

    The floor `area` (x1, y1, x2, y2) is cut into bands at every footprint's
    top and front edge; footprints are left out of their bands, so actors go
    around them. An actor is clipped by one z-plane only, the one named by its
    box's mask, so the planes are nested: plane k holds every prop at the k
    nearest depths, and a band gets the plane of all the props in front of it
    (0 when there are none). Props at the same depth share a plane.
    """
    ax1, ay1, ax2, ay2 = area
    for p in props:
        x1, y1, x2, y2 = p.footprint
        if not (ax1 <= x1 <= x2 <= ax2 and ay1 <= y1 < y2 <= ay2):
            raise ValueError(f"footprint {p.footprint} is not inside the floor {area}")
        if props[0].mask.size != p.mask.size:
            raise ValueError("prop masks must all be the size of the room")

    depths = sorted({p.footprint[3] for p in props}, reverse=True)  # nearest first
    if len(depths) > MAX_ZPLANES:
        raise ValueError(f"props at {len(depths)} depths need {len(depths)} z-planes; "
                         f"the engine supports {MAX_ZPLANES}")
    zplanes = []
    for d in depths:
        plane = Image.new("L", props[0].mask.size, 0)
        for p in props:
            if p.footprint[3] >= d:
                plane.paste(255, mask=coverage(p.mask))
        zplanes.append(plane)

    ys = sorted({ay1, ay2} | {y for p in props for y in (p.footprint[1], p.footprint[3])})
    boxes = []
    for top, bottom in pairwise(ys):
        mask = sum(1 for d in depths if d >= bottom)  # props in front of this band
        x = ax1
        for bx1, bx2 in sorted((p.footprint[0], p.footprint[2]) for p in props
                               if p.footprint[1] <= top and bottom <= p.footprint[3]):
            if bx1 - 1 >= x:
                boxes.append(Box.rect(x, top, bx1 - 1, bottom, mask=mask))
            x = max(x, bx2 + 1)
        if x <= ax2:
            boxes.append(Box.rect(x, top, ax2, bottom, mask=mask))
    return Floor(boxes, zplanes)


# -- checks ---------------------------------------------------------------------

# Room colour 13: the classic costume renderer draws costume pixels of that
# colour through the shadow table (see docs/making-games.md, Pitfalls).
SHADOW_COLOR = 13


def check_costume(scost: str | Path) -> list[str]:
    """Things in a .scost that compile but rarely do what was meant
    (`maniac build` reports them as warnings)."""
    scost = Path(scost)
    out = []
    text = re.sub(r"/\*.*?\*/|//[^\n]*", "", scost.read_text(), flags=re.S)
    for m in re.finditer(r"palette\(\s*\[([^\]]*)\]\s*\)", text):
        for part in m.group(1).split(","):
            lo, _, hi = part.strip().partition("-")
            if lo.strip().isdigit() and int(lo) <= SHADOW_COLOR <= int(hi or lo):
                out.append(f"{scost.name}: its palette includes room colour {SHADOW_COLOR}, which the engine "
                           "draws through the shadow table: those pixels show what is behind the actor "
                           "(or its tint). Use other palette entries unless that is the intent.")
    return out


# -- scenes ---------------------------------------------------------------------
# A room's pictures with its named areas and points, for stories (maniac.scene).
# Imported last: maniac.scene builds on the helpers above.
from .scene import Scene, SceneError  # noqa: E402,F401
