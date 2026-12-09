# SPDX-License-Identifier: GPL-3.0-or-later
"""Draw a quay and a ticket hut. Run by `maniac build` as: assets.py OUT_DIR"""

import sys
from pathlib import Path

from PIL import Image, ImageDraw

from maniac.engine.resources.assets import Box, Palette, make_charset, save_bmp, sprite, write_still_costume
from maniac.stash.scene import Scene

OUT = Path(sys.argv[1])
W, H = 320, 144

pal = Palette()
for name, rgb in {
    "sea": (40, 80, 140), "stone": (130, 125, 115), "post": (90, 70, 50), "bell": (210, 170, 60),
    "hut": (150, 110, 80), "planks": (110, 80, 55), "door": (70, 50, 35), "drawer": (170, 130, 90),
    "drawer_dk": (60, 40, 25), "paper": (235, 225, 190), "ink": (60, 60, 90),
    "skin": (225, 175, 135), "hair": (60, 45, 30), "coat": (170, 60, 50), "oilskin": (220, 190, 40),
    "cursor_bg": (255, 0, 255),
}.items():
    pal.add(name, rgb, index=255 if name == "cursor_bg" else None)
P = pal.names

PERSON = [
    "..HHHH..", ".HSSSSH.", "..SSSS..", "..SSSS..", ".CCCCCC.", "CCCCCCCC",
    "CCCCCCCC", "CCCCCCCC", ".CCCCCC.", ".CC..CC.", ".CC..CC.", ".CC..CC.",
]
for name, coat, first in (("hero", "coat", 224), ("ferryman", "oilskin", 232)):
    colors = [(0, 0, 0), pal.colors[P["hair"]], pal.colors[P["skin"]], pal.colors[P[coat]]]
    for i, rgb in enumerate(colors):
        pal.add(f"{name}{i}", rgb, index=first + i)
    img = sprite(PERSON, {"H": 1, "S": 2, "C": 3}).resize((16, 24), Image.Resampling.NEAREST)
    save_bmp(img, OUT / f"{name}.bmp", colors, ncolors=16)
    write_still_costume(OUT / f"{name}.scost", f"{name}.bmp", (-8, -24), colors=(first, first + 15))

# The quay: the sea behind, a bell on a post, the hut's door on the left.
bg = Image.new("P", (W, H), P["sea"])
d = ImageDraw.Draw(bg)
d.rectangle([0, 96, W, H], fill=P["stone"])
d.rectangle([0, 40, 63, 99], fill=P["hut"])
d.rectangle([20, 60, 43, 99], fill=P["door"])
d.rectangle([206, 50, 209, 99], fill=P["post"])
d.ellipse([200, 40, 215, 55], fill=P["bell"])
quay = Scene("quay", bg)
quay.walkboxes([Box.rect(8, 104, 311, 140)])
quay.area("bell", (200, 40, 16, 16), hotspot=(208, 112), facing="north")
quay.area("hut_door", (16, 56, 32, 44), hotspot=(32, 108), facing="west")
quay.point("start", (120, 124))
quay.point("ferryman", (280, 120))
quay.point("from_hut", (48, 116))
quay.save(OUT, pal)

# The hut: a drawer that opens, half a ticket on the floor.
bg = Image.new("P", (W, H), P["hut"])
d = ImageDraw.Draw(bg)
d.rectangle([0, 100, W, H], fill=P["planks"])
d.rectangle([272, 40, 303, 99], fill=P["door"])
d.rectangle([120, 72, 167, 87], fill=P["drawer"])
open_drawer = Image.new("P", (48, 16), P["drawer_dk"])
half = Image.new("P", (16, 8), P["planks"])
ImageDraw.Draw(half).rectangle([2, 1, 12, 6], fill=P["paper"])
hut = Scene("hut", bg)
hut.walkboxes([Box.rect(8, 104, 311, 140)])
hut.area("door", (272, 40, 32, 60), hotspot=(288, 108), facing="east")
hut.area("drawer", (120, 72, 48, 16), hotspot=(144, 110), facing="north", pictures={"open": open_drawer})
hut.area("left_half", (64, 120, 16, 8), hotspot=(72, 126), pictures={"here": half})
hut.point("from_quay", (264, 116))
hut.save(OUT, pal)

for name, marks in (("left_half", [4, 2, 11, 13]), ("right_half", [12, 2, 19, 13]), ("ticket", [4, 2, 19, 13])):
    icon = Image.new("P", (24, 16), 0)
    ImageDraw.Draw(icon).rectangle(marks, fill=P["paper"])
    ImageDraw.Draw(icon).line([marks[0] + 2, 7, marks[2] - 2, 7], fill=P["ink"])
    save_bmp(icon, OUT / f"icon_{name}.bmp", pal)

cursor = Image.new("P", (16, 16), P["cursor_bg"])
cd = ImageDraw.Draw(cursor)
for line in ([7, 0, 7, 5], [7, 9, 7, 15], [0, 7, 5, 7], [9, 7, 15, 7]):
    cd.line(line, fill=15)
save_bmp(cursor, OUT / "cursor.bmp", pal)

make_charset(OUT / "text.char", "press-start-2p", 8, style="shadow", outline_color=0)
