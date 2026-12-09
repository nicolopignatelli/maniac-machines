# SPDX-License-Identifier: GPL-3.0-or-later
"""Draw a shed with a pulsing lamp and a garden with a flowing pond, their
walkboxes, the player and the font; cycles.sch says which colours cycle.
Run by the test suite as: assets.py OUT_DIR"""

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
    write_defines,
    write_still_costume,
)

OUT = Path(sys.argv[1])
W, H = 320, 144

pal = Palette()
for name, rgb in {
    "plank": (120, 84, 52), "floor": (70, 56, 44), "metal": (120, 130, 140), "door": (60, 110, 70),
    "sky": (150, 200, 230), "grass": (70, 140, 60),
    "skin": (230, 180, 140), "hair": (70, 50, 30), "shirt": (60, 90, 160),
}.items():
    pal.add(name, rgb)
# Colour cycles: the shed's lamp pulses (bright, dim, off), the garden's pond
# flows. The playtest checks the colours shown against these.
LAMP = [(255, 232, 120), (168, 140, 64), (64, 52, 28)]
WATER = [(24, 64, 140), (36, 92, 176), (60, 124, 208), (120, 176, 232)]
lamp = pal.cycle("lamp", LAMP)
water = pal.cycle("water", WATER)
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

# -- the shed: the lamp on the wall, its switch, the door out ------------------------
bg = Image.new("P", (W, H), P["plank"])
d = ImageDraw.Draw(bg)
d.rectangle([0, 100, W, H], fill=P["floor"])
d.rectangle([248, 32, 287, 99], fill=P["door"])
d.rectangle([150, 30, 165, 45], fill=P["lamp0"])                 # the lamp, all in the cycle's first colour
d.rectangle([230, 60, 237, 71], fill=P["metal"])                 # its switch
save_bmp(bg, OUT / "shed.bmp", pal)
write_boxes(OUT / "shed.box", [Box.rect(8, 104, 311, 140, name="floor")])

# -- the garden: the shed's door at its left end, a pond -------------------------------
bg = Image.new("P", (W, H), P["sky"])
d = ImageDraw.Draw(bg)
d.rectangle([0, 80, W, H], fill=P["grass"])
d.rectangle([0, 30, 39, 99], fill=P["plank"])
d.rectangle([12, 52, 35, 99], fill=P["door"])
# The pond: stripes of the water colours, in order, so the forward cycle
# seems to flow left to right.
for i, x in enumerate(range(184, 248, 4)):
    d.rectangle([x, 84, x + 3, 99], fill=water[0] + i % 4)
save_bmp(bg, OUT / "garden.bmp", pal)
write_boxes(OUT / "garden.box", [Box.rect(8, 104, 311, 140, name="lawn")])

# The lamp's cycle runs backward: each step, every lamp colour takes the
# next one's, so the lamp (drawn in lamp0) shows LAMP[steps % 3].
write_defines(OUT / "cycles.sch", {"LAMP_FIRST": lamp[0], "LAMP_LAST": lamp[1],
                                   "WATER_FIRST": water[0], "WATER_LAST": water[1]})
make_charset(OUT / "text.char", "press-start-2p", 8, style="shadow", outline_color=0)
write_header(OUT, [
    "verb Use @ 2;",
    "actor hero;",
    "bit lampOn;   // the switch's choice: the engine starts a room's cycles afresh on entering",
    "room Shed { object door; object lamp_switch; }",
    "room Garden { object shed_door; }",
], LAST_ACTION=2, VIEW_HEIGHT=H)
