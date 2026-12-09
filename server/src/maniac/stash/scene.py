# SPDX-License-Identifier: GPL-3.0-or-later
"""What a room looks like and where things are in it: the scene contract.

An asset script draws a room and describes it with a `Scene`; `save` writes
the images and a scene file, NAME.scene.json, that the story compiler reads
(see maniac.stash.story). The story never holds coordinates: it names the scene's
areas and points, and the build fails when a name has no match.

    scene = Scene("street", background)          # the room's picture
    scene.zplane(lamp_mask)                      # scenery actors walk behind
    scene.walkboxes(floor.boxes)                 # where actors can walk (and how big they are)
    scene.area("door", (208, 80, 32, 56), hotspot=(230, 142), facing="north",
               pictures={"open": door_open})     # something to click on
    scene.point("arrive", (120, 154))            # a spot actors walk to
    scene.light("light", cone, feet=(96, 175), scale=LIGHT, colors=(first, last))
    scene.cycle("water", palette.cycle("water", BLUES), delay=8)  # colours that move
    scene.save(OUT, palette)

All coordinates are room coordinates. A room as wide as the screen (320)
stays put; a wider one (up to MAX_WIDTH) scrolls, the camera following the
player (see maniac.stash.story's pan_to and follow). An area is the rectangle the pointer
finds the object in; its hotspot is where actors stand to use it and its
facing the direction they then face. Pictures are what the object shows in a
state other than its first: each is the size of the area, and the area's left
edge and width must be multiples of 8 (the engine draws objects in 8-pixel
columns).

Walkboxes may make actors smaller further back: a box's `scale` is a size
(1-255, 255 as drawn) or a maniac.engine.resources.assets.Scale, a size by row; up to 4
different Scales a room, and connected boxes must agree on the size where
they meet. A colour cycle moves the colours of a palette range (see
Palette.cycle) one place every `delay` ticks of 1/60 s: water, fire,
blinking lights. The story can stop and start it (maniac.stash.story's
Room.cycle).
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from PIL import Image

from ..engine.resources.assets import (
    Box,
    Palette,
    check_color,
    check_size,
    coverage,
    save_bmp,
    save_zplane,
    scale_slots,
    write_boxes,
    write_still_costume,
)

FORMAT = 2
SUFFIX = ".scene.json"
FACINGS = ("north", "south", "east", "west")
# The engine keeps 410 columns of 8 pixels per room (gfxUsageBits), and draws
# one column past the screen's right edge while it scrolls by pixels: at the
# far end of the room, column room_width / 8, which must still be one of them.
MAX_WIDTH = 409 * 8
# Colour cycles a room can have: ScummC numbers them 1-15 (the engine would take 16).
MAX_CYCLES = 15
# Ticks of 1/60 s; the game runs at 30 frames a second and a cycle steps at most once a frame.
MIN_CYCLE_DELAY = 2


class SceneError(ValueError):
    pass


@dataclass
class Area:
    rect: tuple[int, int, int, int]       # x, y, w, h
    hotspot: tuple[int, int]
    facing: str
    pictures: dict[str, Image.Image] = field(default_factory=dict)


@dataclass
class Cycle:
    colors: tuple[int, int]               # first, last palette index
    delay: int                            # ticks of 1/60 s between steps
    backward: bool


def cycle_delay(delay: int) -> int:
    """The delay the engine ends up with: the room stores a frequency,
    16384 / delay, and the engine divides back (both in whole numbers)."""
    return 16384 // (16384 // delay)


@dataclass
class Light:
    picture: Image.Image                  # non-zero where the light falls, room coordinates
    feet: tuple[int, int]
    scale: tuple[int, int, int]
    colors: tuple[int, int]


def _name(kind: str, name: str) -> str:
    if not name.isidentifier():
        raise SceneError(f"{kind} name {name!r} must be an identifier (letters, digits, _)")
    return name


class Scene:
    """A room's pictures and named geometry. See the module docstring."""

    def __init__(self, name: str, background: Image.Image):
        self.name = _name("scene", name)
        check_size(background, f"scene {name}: background")
        if background.mode != "P":
            raise SceneError(f"scene {name}: the background must be a mode 'P' image")
        if background.width > MAX_WIDTH:
            raise SceneError(f"scene {name}: the background is {background.width} wide; "
                             f"the engine draws rooms up to {MAX_WIDTH}")
        self.background = background
        self.zplanes: list[Image.Image] = []
        self.boxes: list[Box] = []
        self.areas: dict[str, Area] = {}
        self.points: dict[str, tuple[int, int]] = {}
        self.lights: dict[str, Light] = {}
        self.cycles: dict[str, Cycle] = {}

    @property
    def size(self) -> tuple[int, int]:
        return self.background.size

    def _inside(self, what: str, x: int, y: int) -> None:
        w, h = self.size
        if not (0 <= x < w and 0 <= y < h):
            raise SceneError(f"scene {self.name}: {what} ({x}, {y}) is outside the room ({w}x{h})")

    def _unique(self, name: str) -> str:
        if name in self.areas or name in self.points or name in self.lights or name in self.cycles:
            raise SceneError(f"scene {self.name}: {name!r} is already used")
        return name

    def zplane(self, mask: Image.Image) -> int:
        """Add a z-plane (see maniac.engine.resources.assets.save_zplane); returns its number,
        the `mask` walkboxes use to put actors behind it."""
        if mask.size != self.size:
            raise SceneError(f"scene {self.name}: a z-plane must be the size of the room {self.size}")
        self.zplanes.append(mask)
        return len(self.zplanes)

    def walkboxes(self, boxes: list[Box]) -> None:
        for b in boxes:
            if b.mask > len(self.zplanes):
                raise SceneError(f"scene {self.name}: a walkbox uses z-plane {b.mask}, "
                                 f"but the scene has {len(self.zplanes)}")
        try:
            scale_slots(boxes)
        except ValueError as e:
            raise SceneError(f"scene {self.name}: {e}") from None
        self.boxes = list(boxes)

    def area(self, name: str, rect: tuple[int, int, int, int], hotspot: tuple[int, int],
             facing: str = "south", pictures: dict[str, Image.Image] | None = None) -> None:
        name = self._unique(_name("area", name))
        x, y, w, h = rect
        if w <= 0 or h <= 0:
            raise SceneError(f"scene {self.name}: area {name} has no size")
        self._inside(f"area {name}'s corner", x, y)
        self._inside(f"area {name}'s far corner", x + w - 1, y + h - 1)
        self._inside(f"area {name}'s hotspot", *hotspot)
        if facing not in FACINGS:
            raise SceneError(f"scene {self.name}: area {name} faces {facing!r}; use one of {', '.join(FACINGS)}")
        pictures = dict(pictures or {})
        if pictures:
            if x % 8 or w % 8 or h % 8:
                raise SceneError(f"scene {self.name}: area {name} has pictures, so its x ({x}), "
                                 f"width ({w}) and height ({h}) must be multiples of 8")
            for state, img in pictures.items():
                _name("picture", state)
                if img.size != (w, h):
                    raise SceneError(f"scene {self.name}: area {name}'s picture {state!r} is "
                                     f"{img.size[0]}x{img.size[1]}, the area {w}x{h}")
                if img.mode != "P":
                    raise SceneError(f"scene {self.name}: area {name}'s picture {state!r} must be a mode 'P' image")
        self.areas[name] = Area((x, y, w, h), hotspot, facing, pictures)

    def point(self, name: str, xy: tuple[int, int]) -> None:
        name = self._unique(_name("point", name))
        self._inside(f"point {name}", *xy)
        self.points[name] = xy

    def light(self, name: str, picture: Image.Image, feet: tuple[int, int],
              scale: tuple[int, int, int], colors: tuple[int, int]) -> None:
        """A translucent actor that recolours what is under it (see
        Palette.shade): `picture` is room-sized, non-zero where the light (or
        shadow) falls; `feet` is the actor's position (it is drawn after
        actors standing above it); `scale` and `colors` are what
        setRoomShadow gets: the colour scale and the palette range of the
        shaded colours."""
        name = self._unique(_name("light", name))
        if picture.size != self.size:
            raise SceneError(f"scene {self.name}: light {name}'s picture must be the size of the room")
        if coverage(picture).getbbox() is None:
            raise SceneError(f"scene {self.name}: light {name}'s picture is empty")
        self._inside(f"light {name}'s feet", *feet)
        self.lights[name] = Light(picture, feet, scale, colors)

    def cycle(self, name: str, colors: tuple[int, int], delay: int, backward: bool = False) -> None:
        """A colour cycle: every `delay` ticks of 1/60 s the colours of
        palette entries first..last (`colors`, see Palette.cycle) move one
        place towards `last`, the last one coming back at `first`; with
        `backward`, the other way. It runs from when the room is entered."""
        name = self._unique(_name("cycle", name))
        first, last = colors
        if not 0 <= first < last <= 255:
            raise SceneError(f"scene {self.name}: cycle {name}'s colours {first}-{last} must be a range "
                             f"of at least 2 palette entries")
        for other, c in self.cycles.items():
            if first <= c.colors[1] and c.colors[0] <= last:
                raise SceneError(f"scene {self.name}: cycle {name}'s colours {first}-{last} overlap "
                                 f"cycle {other}'s ({c.colors[0]}-{c.colors[1]})")
        if len(self.cycles) == MAX_CYCLES:
            raise SceneError(f"scene {self.name}: a room has at most {MAX_CYCLES} colour cycles")
        if not MIN_CYCLE_DELAY <= delay <= 16384:
            raise SceneError(f"scene {self.name}: cycle {name}'s delay {delay} is not in {MIN_CYCLE_DELAY}-16384 "
                             f"ticks (the game runs 30 frames a second; a cycle steps at most once a frame)")
        if cycle_delay(delay) != delay:
            near = sorted({cycle_delay(d) for d in range(max(delay - 20, 2), delay + 20)}, key=lambda d: abs(d - delay))
            raise SceneError(f"scene {self.name}: cycle {name}'s delay {delay} can't be stored exactly "
                             f"(the engine would use {cycle_delay(delay)}); nearest that can: "
                             f"{', '.join(map(str, sorted(near[:2])))}")
        self.cycles[name] = Cycle((first, last), delay, backward)

    def _cycling_under(self, light: Light, cycle: Cycle) -> tuple[int, int] | None:
        """A room point where the light falls on the cycle's colours, in the
        background or an area's picture; None if there is none."""
        first, last = cycle.colors
        under = coverage(light.picture)
        pictures = [(self.background, (0, 0))] + [(img, area.rect[:2]) for area in self.areas.values()
                                                  for img in area.pictures.values()]
        for img, (x0, y0) in pictures:
            lit = under.crop((x0, y0, x0 + img.width, y0 + img.height))
            indices = Image.frombytes("L", img.size, img.tobytes())   # palette indices, not colours
            cycling = indices.point(lambda v: 255 if first <= v <= last else 0)
            hit = Image.new("L", img.size, 0)
            hit.paste(cycling, mask=lit.point(lambda v: 255 if v else 0))
            box = hit.getbbox()
            if box:
                return x0 + box[0], y0 + box[1]
        return None

    def save(self, out: str | Path, palette: Palette | list[tuple[int, int, int]]) -> Path:
        """Write the scene's images and NAME.scene.json into `out`."""
        out = Path(out)
        n = self.name
        colors = palette.colors if isinstance(palette, Palette) else palette
        size = len(colors)
        for i, rgb in enumerate(colors):
            try:
                check_color(i, tuple(rgb))
            except ValueError as e:
                raise SceneError(f"scene {n}: {e}") from None
        for name, c in self.cycles.items():
            if c.colors[1] >= size:
                raise SceneError(f"scene {n}: cycle {name}'s colours {c.colors[0]}-{c.colors[1]} "
                                 f"go past the palette's {size}")
            for lname, light in self.lights.items():
                lo, hi = light.colors
                if lo <= c.colors[1] and c.colors[0] <= hi:
                    raise SceneError(f"scene {n}: cycle {name}'s colours {c.colors[0]}-{c.colors[1]} overlap "
                                     f"the colours light {lname} shades to ({lo}-{hi})")
                at = self._cycling_under(light, c)
                if at:
                    raise SceneError(f"scene {n}: light {lname} falls on colours of cycle {name} (at {at}): "
                                     "the engine doesn't draw a light again when the colours under it move, "
                                     "so they would stand still in the light")
        save_bmp(self.background, out / f"{n}.bmp", palette)
        zplanes = []
        for i, mask in enumerate(self.zplanes, 1):
            zplanes.append(save_zplane(mask, out / f"{n}_z{i}.bmp").name)
        boxes = write_boxes(out / f"{n}.box", self.boxes).name if self.boxes else None
        areas = {}
        for a, area in self.areas.items():
            pics = {}
            for state, img in area.pictures.items():
                pics[state] = save_bmp(img, out / f"{n}_{a}_{state}.bmp", palette).name
            areas[a] = {"rect": list(area.rect), "hotspot": list(area.hotspot),
                        "facing": area.facing, "pictures": pics}
        lights = {}
        for name, light in self.lights.items():
            x0, y0, x1, y1 = coverage(light.picture).getbbox()
            crop = light.picture.crop((x0, y0, x1, y1))
            bits = Image.frombytes("P", crop.size, coverage(crop).point(lambda v: v and 1).tobytes())
            save_bmp(bits, out / f"{n}_{name}.bmp", [(0, 0, 0), (255, 255, 255)], ncolors=16)
            write_still_costume(out / f"{n}_{name}.scost", f"{n}_{name}.bmp",
                                (x0 - light.feet[0], y0 - light.feet[1]))
            lights[name] = {"costume": f"{n}_{name}", "feet": list(light.feet),
                            "scale": list(light.scale), "colors": list(light.colors)}
        data = {"format": FORMAT, "name": n, "size": list(self.size), "image": f"{n}.bmp",
                "zplanes": zplanes, "boxes": boxes, "areas": areas,
                "points": {k: list(v) for k, v in self.points.items()}, "lights": lights,
                "cycles": {k: {"colors": list(c.colors), "delay": c.delay, "backward": c.backward}
                           for k, c in self.cycles.items()}}
        path = out / f"{n}{SUFFIX}"
        path.write_text(json.dumps(data, indent=1) + "\n")
        return path


def load(path: str | Path) -> dict:
    """Read a scene file written by Scene.save."""
    path = Path(path)
    data = json.loads(path.read_text())
    if data.get("format") != FORMAT:
        raise SceneError(f"{path.name}: scene format {data.get('format')}, expected {FORMAT}; rebuild the assets")
    return data
