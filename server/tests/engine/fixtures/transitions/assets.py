# SPDX-License-Identifier: GPL-3.0-or-later
"""Draw a shed with a light switch and a garden with a bench, their
walkboxes, the player and the font. Run by the test suite as:
assets.py OUT_DIR"""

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
    "plank": (120, 84, 52), "plank_dk": (90, 60, 36), "floor": (70, 56, 44), "metal": (120, 130, 140),
    "door": (60, 110, 70), "sky": (150, 200, 230), "grass": (70, 140, 60), "grass_dk": (50, 110, 44),
    "wood": (140, 100, 60),
    "skin": (230, 180, 140), "hair": (70, 50, 30), "shirt": (60, 90, 160),
}.items():
    pal.add(name, rgb)
P = pal.names

# The player, in room colours 224-227: 264 pixels, 192 of them the shirt (227).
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

# -- the shed: planks (palette entry 16 is the wall), the light switch, the door ------
bg = Image.new("P", (W, H), P["plank"])
d = ImageDraw.Draw(bg)
for x in range(0, W, 16):
    d.line([x, 0, x, 100], fill=P["plank_dk"])
d.rectangle([0, 100, W, H], fill=P["floor"])
d.rectangle([248, 32, 287, 99], fill=P["door"])                  # the door to the garden
d.rectangle([230, 60, 237, 71], fill=P["metal"])                 # the light switch
save_bmp(bg, OUT / "shed.bmp", pal)
write_boxes(OUT / "shed.box", [Box.rect(8, 104, 311, 140, name="floor")])

# -- the garden: the shed at its left end, a bench -----------------------------------------
bg = Image.new("P", (W, H), P["sky"])
d = ImageDraw.Draw(bg)
d.rectangle([0, 80, W, H], fill=P["grass"])
for x in range(0, W, 12):
    d.line([x, 80, x + 6, H], fill=P["grass_dk"])
d.rectangle([0, 30, 39, 99], fill=P["plank"])
d.rectangle([12, 52, 35, 99], fill=P["door"])                    # the shed's door
d.rectangle([200, 90, 263, 97], fill=P["wood"])                  # the bench
save_bmp(bg, OUT / "garden.bmp", pal)
write_boxes(OUT / "garden.box", [Box.rect(8, 104, 311, 140, name="lawn")])

make_charset(OUT / "text.char", "press-start-2p", 8, style="shadow", outline_color=0)
write_header(OUT, [
    "verb Use @ 2;",
    "actor hero;",
    "bit shedDark;",
    "// The shed's brightness with its light off, of 255.",
    "#define DARK 96",
    "room Shed { object door; object light_switch; }",
    "room Garden { object shed_door; object bench; }",
], LAST_ACTION=2, VIEW_HEIGHT=H)
