# SPDX-License-Identifier: GPL-3.0-or-later
"""Draw the lamp room, its walkbox, the hero, the keeper and the font. Run by
the test suite as: assets.py OUT_DIR"""

import sys
from pathlib import Path

from PIL import Image, ImageDraw

from maniac.engine.build.interface import write_header
from maniac.engine.resources.assets import (
    Box,
    Palette,
    make_charset,
    save_bmp,
    sprite,
    write_boxes,
    write_still_costume,
)

OUT = Path(sys.argv[1])
W, H = 320, 144

pal = Palette()
for name, rgb in {
    "wall": (200, 200, 190), "floor": (90, 80, 70), "lamp": (250, 220, 120),
    "skin": (230, 180, 140), "hair": (70, 50, 30), "shirt": (60, 90, 160), "coat": (40, 40, 60),
}.items():
    pal.add(name, rgb)
P = pal.names

PERSON = [
    "..HHHH..", ".HSSSSH.", "..SSSS..", "..SSSS..", ".CCCCCC.", "CCCCCCCC",
    "CCCCCCCC", "CCCCCCCC", ".CCCCCC.", ".CC..CC.", ".CC..CC.", ".CC..CC.",
]
for name, coat, first in (("hero", "shirt", 224), ("keeper", "coat", 232)):
    colors = [(0, 0, 0), pal.colors[P["hair"]], pal.colors[P["skin"]], pal.colors[P[coat]]]
    for i, rgb in enumerate(colors):
        pal.add(f"{name}{i}", rgb, index=first + i)
    img = sprite(PERSON, {"H": 1, "S": 2, "C": 3}).resize((16, 24), Image.Resampling.NEAREST)
    save_bmp(img, OUT / f"{name}.bmp", colors, ncolors=16)
    write_still_costume(OUT / f"{name}.scost", f"{name}.bmp", (-8, -24), colors=(first, first + 15))

bg = Image.new("P", (W, H), P["wall"])
d = ImageDraw.Draw(bg)
d.rectangle([0, 100, W, H], fill=P["floor"])
d.ellipse([140, 20, 179, 59], fill=P["lamp"])
save_bmp(bg, OUT / "lamp_room.bmp", pal)
write_boxes(OUT / "lamp_room.box", [Box.rect(8, 104, 311, 140, name="floor")])

make_charset(OUT / "text.char", "press-start-2p", 8, style="shadow", outline_color=0)
write_header(OUT, [
    "verb TalkTo @ 2;",
    "actor hero, keeper;",
    "bit saidOnce;",
    "room LampRoom { script chat(); }",
], LAST_ACTION=2, VIEW_HEIGHT=144)
