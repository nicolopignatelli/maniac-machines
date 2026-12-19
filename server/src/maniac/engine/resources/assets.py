# SPDX-License-Identifier: GPL-3.0-or-later
"""Generate SCUMM v6 assets from code: palettes, indexed BMPs, sprites, walkboxes.

Game asset scripts import this module (it is on PYTHONPATH when run by
`maniac build`). Everything here writes the plain files ScummC consumes, so
no GTK editor is needed.

SCUMM v6 conventions worth knowing:
- A room has one 256-colour palette, taken from its background BMP. Object
  images, the cursor and text all use indices into that palette.
- Room images and object images must have widths and heights that are
  multiples of 8; so must the pictures a verb or the cursor shows, which
  are object images too.
- A costume BMP has its own small palette (16 or 32 entries). Pixel value i
  is drawn with room palette entry `first + i`, where `first` comes from
  `palette([first-last])` in the .scost file. Pixel 0 is transparent.
- Scenery that actors walk behind goes in z-planes (`save_zplane`); the
  walkbox an actor stands in picks the plane that covers it (`Box.mask`).
  `layout_floor` builds both for props standing on a floor.
- Text is drawn with a charset; make one from a TrueType font with
  `make_charset`, or from glyphs drawn in a picture with
  `make_charset_from_sheet` (see maniac.engine.resources.charset).
- Sound effects are VOC files; make them with `maniac.engine.resources.sound`
  (synthesised, or read from WAV files) and declare them in the story
  (`game.sound`). Music is MIDI files: `maniac.engine.resources.music` writes them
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

from . import music, sound  # noqa: F401  (maniac.engine.resources.music and .sound, for asset scripts)
from .charset import font_path, make_charset, make_charset_from_sheet  # noqa: F401  (re-exported for asset scripts)

# The 16 EGA colours. SCUMM games conventionally keep them at indices 0-15,
# and the stock charsets draw text with them (15 = white, 14 = yellow, ...).
EGA = [
    (0, 0, 0), (0, 0, 170), (0, 170, 0), (0, 170, 170),
    (170, 0, 0), (170, 0, 170), (170, 85, 0), (170, 170, 170),
    (85, 85, 85), (85, 85, 255), (85, 255, 85), (85, 255, 255),
    (255, 85, 85), (255, 85, 255), (255, 255, 85), (255, 255, 255),
]


# SCUMM v6 keeps for itself the palette entries past the first 16 whose red,
# green and blue are all 252 or more: loading a room's palette leaves them as
# they were (ScummEngine::setPaletteFromPtr), so a room can't have them.
RESERVED_LEVEL = 252


def reserved_color(index: int, rgb: tuple[int, int, int]) -> bool:
    """Whether the engine would not load colour `rgb` at palette entry `index`."""
    return index >= 16 and all(c >= RESERVED_LEVEL for c in rgb)


def check_color(index: int, rgb: tuple[int, int, int]) -> None:
    """Raise ValueError if the engine would not load colour `rgb` at entry `index`."""
    if reserved_color(index, rgb):
        raise ValueError(f"palette entry {index} is {tuple(rgb)}: past entry 15, the engine doesn't load a colour "
                         f"whose red, green and blue are all {RESERVED_LEVEL} or more (it keeps them for "
                         f"itself); make one of them at most {RESERVED_LEVEL - 1}")


class Palette:
    """A 256-entry room palette with named slots, starting from `base` (by
    default the 16 EGA colours in entries 0-15).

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
        """Add the colour `rgb` under `name`, in the next free slot unless
        `index` is given; returns its palette index."""
        if index is None:
            index = self._next
            self._next += 1
        if index > 255:
            raise ValueError("palette is full")
        check_color(index, rgb)
        while len(self.colors) <= index:
            self.colors.append((0, 0, 0))
        self.colors[index] = rgb
        self.names[name] = index
        return index

    def ramp(self, name: str, start: tuple[int, int, int], end: tuple[int, int, int],
             steps: int) -> list[int]:
        """Add `steps` colours fading from `start` to `end`, named after
        `name`: name0..nameN; returns their indices."""
        out = []
        for i in range(steps):
            t = i / max(steps - 1, 1)
            rgb = tuple(round(a + (b - a) * t) for a, b in zip(start, end, strict=True))
            out.append(self.add(f"{name}{i}", rgb))  # type: ignore[arg-type]
        return out

    def __getitem__(self, name: str) -> int:
        return self.names[name]

    def cycle(self, name: str, colors: list[tuple[int, int, int]]) -> tuple[int, int]:
        """Add `colors`, the colours of a colour cycle, in a row, named after
        `name`: name0, name1...;
        returns (first, last), the range to give Scene.cycle. Draw with them
        as they are here: the engine moves them along the range as the game
        runs (towards `last`, the colour at `last` coming back at `first`)."""
        if len(colors) < 2:
            raise ValueError(f"colour cycle {name!r} needs at least 2 colours")
        first = self._next
        for k, rgb in enumerate(colors):
            self.add(f"{name}{k}", rgb)
        return first, self._next - 1

    def shade(self, name: str, sources, scale: tuple[int, int, int]) -> tuple[int, int]:
        """Add the colours a translucent actor turns `sources` into.

        A shadow-mode actor recolours each pixel under it through the room's
        shadow table, which the engine builds when a script calls
        `setRoomShadow(r, g, b, first, last)`: every colour, its red, green and
        blue scaled by r/256, g/256 and b/256, is matched to the nearest colour
        among palette entries first..last. So for a light (scale > 256) or a
        shadow (< 256) to keep the hues of what it falls on, that range must
        hold the scaled colour of everything under it. This adds them, named
        after `name`: name0, name1..., and returns (first, last) to pass to setRoomShadow
        along with the same scale. (A scaled colour of full white, which a
        room can't have, is added a step less blue: see reserved_color.)
        """
        targets: list[tuple[int, int, int]] = []
        for i in sources:
            t = _shaded(self.colors[i], scale)
            if reserved_color(16, t):
                # Full white at 6 bits, which the engine doesn't load past
                # entry 15: the nearest it does, a step less blue.
                t = (t[0], t[1], RESERVED_LEVEL - 1)
            if t not in targets:
                targets.append(t)
        first = self._next
        for k, rgb in enumerate(targets):
            self.add(f"{name}{k}", rgb)
        return first, self._next - 1

    def flat(self, size: int = 256) -> list[int]:
        """The first `size` colours as one list of components (r, g, b, r, g,
        b...), black past the colours added, as a BMP's palette wants."""
        cols = (self.colors + [(0, 0, 0)] * size)[:size]
        return [c for rgb in cols for c in rgb]


def _shaded(rgb: tuple[int, int, int], scale: tuple[int, int, int]) -> tuple[int, int, int]:
    """The colour the engine looks for: 6-bit components scaled by scale/256."""
    return tuple(min(((c >> 2) * k) >> 8, 63) << 2 for c, k in zip(rgb, scale, strict=True))  # type: ignore[return-value]


def shadow_table(colors: list[tuple[int, int, int]], scale: tuple[int, int, int],
                 first: int, last: int) -> list[int]:
    """The shadow table setRoomShadow(r, g, b, first, last) builds (SCUMM v6)
    for the palette `colors`: `scale` is (r, g, b), the colours searched are
    entries `first` to `last`.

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
    """Write `img`, a mode "P" image whose pixels are palette indices, to
    `path` as an 8-bit indexed BMP with exactly `ncolors` entries of
    `palette` (a Palette or a list of RGB colours)."""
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
    """Write to `path` a costume (.scost) of one `picture` that never moves: a
    prop, a light, a person who slides when walking. `maniac build` compiles
    costumes assets.py writes, so the picture's position can come from the
    same numbers that drew it.

    position: where the picture's top left corner is, relative to the actor's
    position (its feet). colors: the room colours its pixels use (first, last).
    talk: a picture of the same size with the mouth open, shown while the
    actor talks (its talkStart animation; talkStop shows `picture` again).
    With a voice, the engine switches between the two as the mouth opens and
    closes (see maniac.stash.voice).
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
    """Write to `path` a ScummC header of #defines (`defines`: name -> number,
    under a `comment`), to hand numbers computed here (palette ranges,
    positions...) to the scripts: #include "NAME.sch"."""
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
    """Raise ValueError unless `img`, a room's `what` (background, z-plane...),
    is a multiple of 8 pixels wide and high, as SCUMM needs."""
    w, h = img.size
    if w % 8 or h % 8:
        raise ValueError(f"{what} is {w}x{h}; SCUMM needs multiples of 8")


def save_zplane(mask: Image.Image, path: str | Path) -> Path:
    """Write to `path` a z-plane: the scenery drawn in front of actors.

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

FULL_SIZE = 255
# The engine keeps 4 scale slots a room (SCAL), and so many Scales its boxes can use.
SCALE_SLOTS = 4
# How far connected boxes may disagree on the scale where they meet: about a
# pixel on a figure 100 high.
SCALE_SEAM = 2


@dataclass(frozen=True)
class Scale:
    """Actors' size by depth, for walkboxes: at room row `far[0]` actors
    are drawn at `far[1]`/255 of their costume's size, at row `near[0]` at
    `near[1]`/255 (255: as drawn), in between and beyond as the line through
    the two goes. They walk slower by as much. The engine works it out from
    the row an actor stands on, in whole numbers (see `at`).

        depth = Scale(far=(100, 150), near=(140, 255))
        Box.rect(8, 100, 300, 140, scale=depth)
    """
    far: tuple[int, int]
    near: tuple[int, int]

    def __post_init__(self):
        for what, (y, s) in (("far", self.far), ("near", self.near)):
            if not 0 <= y < 0x8000:
                raise ValueError(f"Scale {what}: row {y} is not in the room")
            if not 1 <= s <= FULL_SIZE:
                raise ValueError(f"Scale {what}: scale {s} is not in 1-{FULL_SIZE}")
        if self.far[0] == self.near[0]:
            raise ValueError(f"Scale: far and near are the same row ({self.far[0]})")

    def exact(self, y: int) -> int:
        """The scale on row y before the engine keeps it within 1-255
        (ScummEngine::getScaleFromSlot: C integer division)."""
        (y1, s1), (y2, s2) = self.far, self.near
        num, den = (s2 - s1) * (max(y, 0) - y1), y2 - y1
        q = abs(num) // abs(den)
        return (q if (num < 0) == (den < 0) else -q) + s1

    def at(self, y: int) -> int:
        """The scale the engine gives an actor standing on row y."""
        return min(max(self.exact(y), 1), FULL_SIZE)

    def slot(self) -> tuple[int, int, int, int]:
        """The room's SCAL entry: scale1, y1, scale2, y2."""
        return self.far[1], self.far[0], self.near[1], self.near[0]


@dataclass
class Box:
    """A walkbox: four corners (`points`), in any order around the box (they
    are stored clockwise from the top-left corner, as the engine expects),
    and a `name` scripts can use (a symbol in the room's namespace).

    Boxes that share an edge (same x for vertical edges, same y for horizontal
    ones, overlapping span) are connected. `mask` n hides actors standing in
    the box behind z-plane n (see save_zplane); 0 keeps them in front of all
    scenery. `scale` is the size actors are drawn at in the box: 1-255 (255,
    the default: as drawn), or a Scale, smaller further back. `flags` are
    the engine's box flags (INVISIBLE: actors don't walk there, and it
    connects to no box).
    """
    points: list[tuple[int, int]]
    name: str = ""
    mask: int = 0
    flags: int = 0
    scale: int | Scale = FULL_SIZE

    def __post_init__(self):
        if isinstance(self.scale, bool) or not isinstance(self.scale, (int, Scale)):
            raise ValueError(f"box {self.name or '?'}: scale must be 1-{FULL_SIZE} or a Scale")
        if isinstance(self.scale, int) and not 1 <= self.scale <= FULL_SIZE:
            raise ValueError(f"box {self.name or '?'}: scale {self.scale} is not in 1-{FULL_SIZE}")

    def scale_at(self, y: int) -> int:
        """The size actors are drawn at (1-255) standing at row `y` of the box."""
        return self.scale.at(y) if isinstance(self.scale, Scale) else self.scale

    def rows(self) -> tuple[int, int]:
        """The box's top and bottom rows."""
        ys = [p[1] for p in self.points]
        return min(ys), max(ys)

    @classmethod
    def rect(cls, x1: int, y1: int, x2: int, y2: int, **kw) -> Box:
        """An upright box from (`x1`, `y1`) to (`x2`, `y2`); `kw` as Box takes
        them (name, mask, flags, scale)."""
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


def _seams(a: Box, b: Box) -> list[int]:
    """The rows where two connected boxes meet: a shared horizontal edge's
    row, or the ends of the stretch two vertical edges share."""
    rows: list[int] = []
    pa, pb = a.points, b.points
    for n in range(len(pa)):
        m = (n + 1) % len(pa)
        for axis in (0, 1):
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
                rows += [pa[n][1]] if axis == 1 else [max(lo, lo2), min(hi, hi2)]
    return rows


def scale_slots(boxes: list[Box]) -> list[Scale]:
    """The Scales the boxes use, in the order the room's slots get them.

    Checks that actors' size changes smoothly: within each box the scale
    stays in 1-255 (the engine would cut it off there, and the size would
    stop changing), and connected boxes agree on it where they meet (else
    actors jump in size crossing over)."""
    slots: list[Scale] = []
    for i, b in enumerate(boxes):
        label = b.name or f"#{i + 1}"
        if isinstance(b.scale, Scale):
            if b.scale not in slots:
                slots.append(b.scale)
            top, bottom = b.rows()
            for y in (top, bottom):
                if not 1 <= b.scale.exact(y) <= FULL_SIZE:
                    raise ValueError(f"box {label}: its Scale gives {b.scale.exact(y)} on row {y}, "
                                     f"outside 1-{FULL_SIZE}")
    if len(slots) > SCALE_SLOTS:
        raise ValueError(f"the boxes use {len(slots)} different Scales; a room has {SCALE_SLOTS} scale slots")
    for i, a in enumerate(boxes):
        for j in range(i + 1, len(boxes)):
            b = boxes[j]
            if not _neighbors(a, b):
                continue
            for y in _seams(a, b):
                if abs(a.scale_at(y) - b.scale_at(y)) > SCALE_SEAM:
                    raise ValueError(f"boxes {a.name or f'#{i + 1}'} and {b.name or f'#{j + 1}'} meet on row "
                                     f"{y} at scales {a.scale_at(y)} and {b.scale_at(y)}: actors would jump "
                                     f"in size crossing over")
    return slots


def box_matrix(boxes: list[Box]) -> list[list[int]]:
    """The next-hop matrix of `boxes` (box 0 is the engine's dummy box), by
    Floyd-Warshall: entry [i][j] is the box to go to next from box i to
    reach box j."""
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


def write_boxes(path: str | Path, boxes: list[Box]) -> Path:
    """Write `boxes` to `path` as a ScummC box file (boxd + BOXM + SCAL),
    usable as `boxd = "..."`.

    Named boxes become symbols in the room's namespace, so scripts can say
    `setBoxFlags([ myBox ], 0x80)`. The Scales the boxes use go into the
    room's scale slots (see scale_slots).
    """
    slots = scale_slots(boxes)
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
        # A scale slot is 0x8000 + its number from 0 (ScummEngine::getScale).
        scale = 0x8000 | slots.index(b.scale) if isinstance(b.scale, Scale) else b.scale
        body += struct.pack("<BBH", b.mask, b.flags, scale)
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

    entries = [s.slot() for s in slots] + [(0, 0, 0, 0)] * (SCALE_SLOTS - len(slots))
    out += b"SCAL" + struct.pack(">I", 8 + 8 * SCALE_SLOTS) + b"".join(struct.pack("<4H", *e) for e in entries)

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
# colour through the shadow table (see docs/stash/making-games.md, Pitfalls).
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

