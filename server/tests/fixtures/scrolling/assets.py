# SPDX-License-Identifier: GPL-3.0-or-later
"""Draw a garden wider than the screen. Run by `maniac build` as: assets.py OUT_DIR

Flat shapes: the playtest checks where the camera is and what is on screen."""

import sys
from pathlib import Path

from PIL import Image, ImageDraw

from maniac.sdk.assets import Box, Palette, Scene, make_charset, save_bmp, sprite, write_still_costume

OUT = Path(sys.argv[1])
W, H = 720, 144  # the verb grid leaves 144 rows for the room; the garden is wider than the screen

pal = Palette()
for name, rgb in {
    "sky": (150, 200, 230), "grass": (70, 140, 60), "grass_dk": (50, 110, 44),
    "soil": (96, 64, 40), "rose": (200, 40, 70), "leaf": (40, 100, 40), "can": (90, 150, 190),
    "skin": (230, 180, 140), "hair": (70, 50, 30), "shirt": (60, 90, 160), "apron": (120, 90, 60),
    "cursor_bg": (255, 0, 255),
}.items():
    pal.add(name, rgb, index=255 if name == "cursor_bg" else None)
P = pal.names

# Two people, the hero in room colours 224.., the gardener in 232...
PERSON = [
    "..HHHH..", ".HSSSSH.", "..SSSS..", "..SSSS..", ".CCCCCC.", "CCCCCCCC",
    "CCCCCCCC", "CCCCCCCC", ".CCCCCC.", ".CC..CC.", ".CC..CC.", ".CC..CC.",
]
for name, coat, first in (("hero", "shirt", 224), ("gardener", "apron", 232)):
    colors = [(0, 0, 0), pal.colors[P["hair"]], pal.colors[P["skin"]], pal.colors[P[coat]]]
    for i, rgb in enumerate(colors):
        pal.add(f"{name}{i}", rgb, index=first + i)
    img = sprite(PERSON, {"H": 1, "S": 2, "C": 3}).resize((16, 24), Image.Resampling.NEAREST)
    save_bmp(img, OUT / f"{name}.bmp", colors, ncolors=16)
    write_still_costume(OUT / f"{name}.scost", f"{name}.bmp", (-8, -24), colors=(first, first + 15))

# The lawn has diagonal stripes, so a pixel left behind by a scroll shows;
# a watering can lies near the left end, the roses grow at the right end.
bg = Image.new("P", (W, H), P["sky"])
d = ImageDraw.Draw(bg)
d.rectangle([0, 80, W, H], fill=P["grass"])
for x in range(0, W, 12):
    d.line([x, 80, x + 6, H], fill=P["grass_dk"])
d.rectangle([580, 92, 699, 115], fill=P["soil"])
for x in range(588, 696, 16):
    d.ellipse([x, 84, x + 8, 92], fill=P["rose"])
    d.line([x + 4, 92, x + 4, 100], fill=P["leaf"])
d.rectangle([122, 116, 133, 127], fill=P["can"])

garden = Scene("garden", bg)
garden.walkboxes([Box.rect(8, 104, W - 9, 140)])
garden.area("flowerbed", (580, 88, 120, 28), hotspot=(620, 120), facing="north")
garden.area("can", (120, 112, 16, 16), hotspot=(128, 132))
garden.point("start", (40, 116))
garden.point("gardener", (660, 130))
garden.save(OUT, pal)

cursor = Image.new("P", (16, 16), P["cursor_bg"])
cd = ImageDraw.Draw(cursor)
for line in ([7, 0, 7, 5], [7, 9, 7, 15], [0, 7, 5, 7], [9, 7, 15, 7]):
    cd.line(line, fill=15)
save_bmp(cursor, OUT / "cursor.bmp", pal)

make_charset(OUT / "text.char", "press-start-2p", 8, style="shadow", outline_color=0)
