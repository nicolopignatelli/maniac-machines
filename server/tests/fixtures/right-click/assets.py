# SPDX-License-Identifier: GPL-3.0-or-later
"""Draw a workshop and a yard. Run by `maniac build` as: assets.py OUT_DIR"""

import sys
from pathlib import Path

from PIL import Image, ImageDraw

from maniac.sdk.assets import Box, Palette, Scene, make_charset, save_bmp, sprite, write_still_costume

OUT = Path(sys.argv[1])
W, H = 320, 144

pal = Palette()
for name, rgb in {
    "wall": (110, 100, 90), "floor": (70, 60, 50), "door": (60, 110, 70), "box": (180, 40, 40),
    "box_dk": (90, 20, 20), "poster": (230, 220, 160), "nail": (200, 200, 210), "wrench": (150, 150, 160),
    "note": (236, 230, 210), "sky": (150, 200, 230), "grass": (70, 140, 60),
    "skin": (230, 180, 140), "hair": (70, 50, 30), "shirt": (60, 90, 160), "metal": (120, 130, 140),
    "cursor_bg": (255, 0, 255),
}.items():
    pal.add(name, rgb, index=255 if name == "cursor_bg" else None)
P = pal.names

PERSON = [
    "..HHHH..", ".HSSSSH.", "..SSSS..", "..SSSS..", ".CCCCCC.", "CCCCCCCC",
    "CCCCCCCC", "CCCCCCCC", ".CCCCCC.", ".CC..CC.", ".CC..CC.", ".CC..CC.",
]
for name, coat, skin, first in (("hero", "shirt", "skin", 224), ("robot", "metal", "metal", 232)):
    colors = [(0, 0, 0), pal.colors[P["hair"]], pal.colors[P[skin]], pal.colors[P[coat]]]
    for i, rgb in enumerate(colors):
        pal.add(f"{name}{i}", rgb, index=first + i)
    img = sprite(PERSON, {"H": 1, "S": 2, "C": 3}).resize((16, 24), Image.Resampling.NEAREST)
    save_bmp(img, OUT / f"{name}.bmp", colors, ncolors=16)
    write_still_costume(OUT / f"{name}.scost", f"{name}.bmp", (-8, -24), colors=(first, first + 15))

# The workshop: a door out, a toolbox that opens, a poster, a nail on the floor.
bg = Image.new("P", (W, H), P["wall"])
d = ImageDraw.Draw(bg)
d.rectangle([0, 100, W, H], fill=P["floor"])
d.rectangle([248, 32, 287, 99], fill=P["door"])
d.rectangle([40, 80, 87, 99], fill=P["box"])
d.rectangle([120, 30, 159, 69], fill=P["poster"])
open_box = Image.new("P", (48, 24), P["box_dk"])
nail = Image.new("P", (8, 8), P["floor"])
ImageDraw.Draw(nail).line([1, 6, 6, 1], fill=P["nail"])
workshop = Scene("workshop", bg)
workshop.walkboxes([Box.rect(8, 104, 311, 140)])
workshop.area("door", (248, 32, 40, 68), hotspot=(268, 108), facing="north")
workshop.area("toolbox", (40, 80, 48, 24), hotspot=(64, 110), facing="north", pictures={"open": open_box})
workshop.area("poster", (120, 30, 40, 40), hotspot=(140, 110), facing="north")
workshop.area("nail", (192, 120, 8, 8), hotspot=(196, 130), pictures={"here": nail})
workshop.point("start", (100, 124))
workshop.point("robot", (220, 128))
workshop.point("from_yard", (268, 110))
workshop.save(OUT, pal)

bg = Image.new("P", (W, H), P["sky"])
d = ImageDraw.Draw(bg)
d.rectangle([0, 80, W, H], fill=P["grass"])
d.rectangle([12, 52, 35, 99], fill=P["door"])
yard = Scene("yard", bg)
yard.walkboxes([Box.rect(8, 104, 311, 140)])
yard.area("workshop_door", (8, 52, 32, 48), hotspot=(28, 108), facing="west")
yard.point("from_workshop", (40, 116))
yard.save(OUT, pal)

for name in ("nail", "wrench", "note"):
    icon = Image.new("P", (24, 16), 0)
    ImageDraw.Draw(icon).rectangle([4, 2, 19, 13], fill=P[name])
    save_bmp(icon, OUT / f"icon_{name}.bmp", pal)

cursor = Image.new("P", (16, 16), P["cursor_bg"])
cd = ImageDraw.Draw(cursor)
for line in ([7, 0, 7, 5], [7, 9, 7, 15], [0, 7, 5, 7], [9, 7, 15, 7]):
    cd.line(line, fill=15)
save_bmp(cursor, OUT / "cursor.bmp", pal)

make_charset(OUT / "text.char", "press-start-2p", 8, style="shadow", outline_color=0)
