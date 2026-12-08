# SPDX-License-Identifier: GPL-3.0-or-later
"""Draw a lighthouse room and two people. Run by `maniac build` as: assets.py OUT_DIR"""

import sys
from pathlib import Path

from PIL import Image, ImageDraw

from maniac.sdk.assets import Box, Palette, Scene, make_charset, save_bmp, sprite, write_still_costume

OUT = Path(sys.argv[1])
W, H = 320, 144

pal = Palette()
for name, rgb in {
    "wall": (200, 200, 190), "floor": (90, 80, 70), "lamp": (250, 220, 120),
    "skin": (230, 180, 140), "hair": (70, 50, 30), "shirt": (60, 90, 160), "coat": (40, 40, 60),
    "cursor_bg": (255, 0, 255),
}.items():
    pal.add(name, rgb, index=255 if name == "cursor_bg" else None)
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
room = Scene("lamp_room", bg)
room.walkboxes([Box.rect(8, 104, 311, 140)])
room.point("start", (100, 124))
room.point("keeper", (220, 128))
room.save(OUT, pal)

cursor = Image.new("P", (16, 16), P["cursor_bg"])
cd = ImageDraw.Draw(cursor)
for line in ([7, 0, 7, 5], [7, 9, 7, 15], [0, 7, 5, 7], [9, 7, 15, 7]):
    cd.line(line, fill=15)
save_bmp(cursor, OUT / "cursor.bmp", pal)

make_charset(OUT / "text.char", "press-start-2p", 8, style="shadow", outline_color=0)
