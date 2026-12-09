# SPDX-License-Identifier: GPL-3.0-or-later
"""The depth fixture: a floor with two posts at different depths, laid out by
maniac.engine.resources.assets.layout_floor, and a figure the playtest moves around them."""

import sys
from pathlib import Path

from PIL import Image, ImageDraw

from maniac.engine.build.interface import write_header
from maniac.engine.resources.assets import (
    Palette,
    Prop,
    check_size,
    layout_floor,
    make_charset,
    save_bmp,
    save_zplane,
    sprite,
    write_boxes,
)

OUT = Path(sys.argv[1])
W, H = 320, 200
pal = Palette()
for name, rgb in {"wall": (60, 60, 80), "floor": (120, 110, 90), "post": (30, 30, 30)}.items():
    pal.add(name, rgb)
P = pal.names
FIGURE = [(0, 0, 0), (20, 20, 20), (220, 60, 60)]
for i, rgb in enumerate(FIGURE):
    pal.add(f"figure{i}", rgb, index=224 + i)

FAR = (98, 150, 108, 155)    # post A's footprint: further back
NEAR = (198, 175, 208, 180)  # post B's footprint: nearer


def post(draw: ImageDraw.ImageDraw, base: tuple[int, int, int, int], color: int) -> None:
    x0, y0, x1, y1 = base
    draw.rectangle([x0 + 3, 60, x1 - 3, y1], fill=color)  # the pole, up to above the figure's head
    draw.rectangle(base, fill=color)


room = Image.new("P", (W, H), P["wall"])
d = ImageDraw.Draw(room)
d.rectangle([0, 130, W - 1, H - 1], fill=P["floor"])
masks = []
for base in (FAR, NEAR):
    post(d, base, P["post"])
    m = Image.new("P", (W, H), 0)
    post(ImageDraw.Draw(m), base, 1)
    masks.append(m)
check_size(room, "room")
save_bmp(room, OUT / "floor.bmp", pal)

floor = layout_floor((8, 140, 312, 190), [Prop(FAR, masks[0]), Prop(NEAR, masks[1])])
write_boxes(OUT / "floor.box", floor.boxes)
for n, plane in enumerate(floor.zplanes, 1):
    save_zplane(plane, OUT / f"floor_z{n}.bmp")

figure = sprite(["KRRRRRRRRK"] * 40, {"K": 1, "R": 2})  # 10x40, outlined red
save_bmp(figure, OUT / "figure.bmp", FIGURE + [(0, 0, 0)] * 13, ncolors=16)
make_charset(OUT / "text.char", "press-start-2p", 8)
write_header(OUT)  # the interface with its defaults: no buttons, the whole screen for the room
