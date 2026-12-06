# SPDX-License-Identifier: GPL-3.0-or-later
"""What a room looks like and where things are in it: the scene contract.

An asset script draws a room and describes it with a `Scene`; `save` writes
the images and a scene file, NAME.scene.json, that the story compiler reads
(see maniac.story). The story never holds coordinates: it names the scene's
areas and points, and the build fails when a name has no match.

    scene = Scene("street", background)          # the room's picture
    scene.zplane(lamp_mask)                      # scenery actors walk behind
    scene.walkboxes(floor.boxes)                 # where actors can walk
    scene.area("door", (208, 80, 32, 56), hotspot=(230, 142), facing="north",
               pictures={"open": door_open})     # something to click on
    scene.point("arrive", (120, 154))            # a spot actors walk to
    scene.light("light", cone, feet=(96, 175), scale=LIGHT, colors=(first, last))
    scene.save(OUT, palette)

All coordinates are room coordinates. A room as wide as the screen (320)
stays put; a wider one (up to MAX_WIDTH) scrolls, the camera following the
player (see maniac.story's pan_to and follow). An area is the rectangle the pointer
finds the object in; its hotspot is where actors stand to use it and its
facing the direction they then face. Pictures are what the object shows in a
state other than its first: each is the size of the area, and the area's left
edge and width must be multiples of 8 (the engine draws objects in 8-pixel
columns).
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from PIL import Image

from .assets import Box, Palette, check_size, coverage, save_bmp, save_zplane, write_boxes, write_still_costume

FORMAT = 1
SUFFIX = ".scene.json"
FACINGS = ("north", "south", "east", "west")
# The engine keeps 410 columns of 8 pixels per room (gfxUsageBits), and draws
# one column past the screen's right edge while it scrolls by pixels: at the
# far end of the room, column room_width / 8, which must still be one of them.
MAX_WIDTH = 409 * 8


class SceneError(ValueError):
    pass


@dataclass
class Area:
    rect: tuple[int, int, int, int]       # x, y, w, h
    hotspot: tuple[int, int]
    facing: str
    pictures: dict[str, Image.Image] = field(default_factory=dict)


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

    @property
    def size(self) -> tuple[int, int]:
        return self.background.size

    def _inside(self, what: str, x: int, y: int) -> None:
        w, h = self.size
        if not (0 <= x < w and 0 <= y < h):
            raise SceneError(f"scene {self.name}: {what} ({x}, {y}) is outside the room ({w}x{h})")

    def _unique(self, name: str) -> str:
        if name in self.areas or name in self.points or name in self.lights:
            raise SceneError(f"scene {self.name}: {name!r} is already used")
        return name

    def zplane(self, mask: Image.Image) -> int:
        """Add a z-plane (see maniac.assets.save_zplane); returns its number,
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

    def save(self, out: str | Path, palette: Palette | list[tuple[int, int, int]]) -> Path:
        """Write the scene's images and NAME.scene.json into `out`."""
        out = Path(out)
        n = self.name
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
                "points": {k: list(v) for k, v in self.points.items()}, "lights": lights}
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
