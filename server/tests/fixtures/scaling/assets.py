# SPDX-License-Identifier: GPL-3.0-or-later
"""Draw a lawn with a path leading back to a pond. Run by `maniac build` as:
assets.py OUT_DIR"""

import sys
from pathlib import Path

from PIL import Image, ImageDraw

from maniac.sdk.assets import Box, Palette, Scale, Scene, make_charset, save_bmp, sprite, write_still_costume

OUT = Path(sys.argv[1])
W, H = 320, 144

pal = Palette()
for name, rgb in {
    "sky": (150, 200, 230), "grass": (70, 140, 60), "soil": (96, 64, 40), "water": (36, 92, 176),
    "skin": (230, 180, 140), "hair": (70, 50, 30), "shirt": (60, 90, 160),
    "cursor_bg": (255, 0, 255),
}.items():
    pal.add(name, rgb, index=255 if name == "cursor_bg" else None)
P = pal.names

PERSON = [
    "..HHHH..", ".HSSSSH.", "..SSSS..", "..SSSS..", ".CCCCCC.", "CCCCCCCC",
    "CCCCCCCC", "CCCCCCCC", ".CCCCCC.", ".CC..CC.", ".CC..CC.", ".CC..CC.",
]
colors = [(0, 0, 0), pal.colors[P["hair"]], pal.colors[P["skin"]], pal.colors[P["shirt"]]]
for i, rgb in enumerate(colors):
    pal.add(f"hero{i}", rgb, index=224 + i)
img = sprite(PERSON, {"H": 1, "S": 2, "C": 3}).resize((16, 24), Image.Resampling.NEAREST)
save_bmp(img, OUT / "hero.bmp", colors, ncolors=16)
write_still_costume(OUT / "hero.scost", "hero.bmp", (-8, -24), colors=(224, 239))

# A path leads back from the lawn to the pond, narrowing into the distance.
PATH = [(140, 104), (220, 104), (195, 84), (165, 84)]
bg = Image.new("P", (W, H), P["sky"])
d = ImageDraw.Draw(bg)
d.rectangle([0, 80, W, H], fill=P["grass"])
d.polygon(PATH, fill=P["soil"])
d.rectangle([200, 84, 263, 99], fill=P["water"])

lawn = Scene("lawn", bg)
# Up the path, actors get smaller: full size where it leaves the lawn (row
# 104, as on the lawn, so nobody changes size crossing over), 170/255 at
# its far end (row 84). The engine computes 255 - 85 * (104 - y) / 20.
depth = Scale(far=(84, 170), near=(104, 255))
lawn.walkboxes([Box.rect(8, 104, W - 9, 140), Box(PATH, name="path", scale=depth)])
lawn.area("pond", (200, 84, 64, 16), hotspot=(190, 88), facing="east")
lawn.point("start", (60, 124))
lawn.save(OUT, pal)

cursor = Image.new("P", (16, 16), P["cursor_bg"])
cd = ImageDraw.Draw(cursor)
for line in ([7, 0, 7, 5], [7, 9, 7, 15], [0, 7, 5, 7], [9, 7, 15, 7]):
    cd.line(line, fill=15)
save_bmp(cursor, OUT / "cursor.bmp", pal)

make_charset(OUT / "text.char", "press-start-2p", 8, style="shadow", outline_color=0)
