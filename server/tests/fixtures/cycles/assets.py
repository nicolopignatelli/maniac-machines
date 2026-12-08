# SPDX-License-Identifier: GPL-3.0-or-later
"""Draw a shed with a pulsing lamp and a garden with a flowing pond. Run by
`maniac build` as: assets.py OUT_DIR"""

import sys
from pathlib import Path

from PIL import Image, ImageDraw

from maniac.sdk.assets import Box, Palette, Scene, make_charset, save_bmp, sprite, write_still_costume

OUT = Path(sys.argv[1])
W, H = 320, 144

pal = Palette()
for name, rgb in {
    "plank": (120, 84, 52), "floor": (70, 56, 44), "metal": (120, 130, 140), "door": (60, 110, 70),
    "sky": (150, 200, 230), "grass": (70, 140, 60),
    "skin": (230, 180, 140), "hair": (70, 50, 30), "shirt": (60, 90, 160),
    "cursor_bg": (255, 0, 255),
}.items():
    pal.add(name, rgb, index=255 if name == "cursor_bg" else None)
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
shed = Scene("shed", bg)
shed.walkboxes([Box.rect(8, 104, 311, 140)])
shed.area("door", (248, 32, 40, 68), hotspot=(268, 108), facing="north")
shed.area("switch", (230, 60, 8, 12), hotspot=(234, 106), facing="north")
shed.point("start", (150, 124))
shed.point("from_garden", (268, 110))
# Backward: each step, every lamp colour takes the next one's, so the lamp
# (drawn in lamp0) shows LAMP[steps % 3]. 30 ticks: a step every 15 frames.
shed.cycle("lamp", lamp, delay=30, backward=True)
shed.save(OUT, pal)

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
garden = Scene("garden", bg)
garden.walkboxes([Box.rect(8, 104, 311, 140)])
garden.area("shed_door", (8, 52, 32, 48), hotspot=(28, 108), facing="west")
garden.point("from_shed", (40, 116))
garden.cycle("water", water, delay=8)                             # a step every 4 frames
garden.save(OUT, pal)

cursor = Image.new("P", (16, 16), P["cursor_bg"])
cd = ImageDraw.Draw(cursor)
for line in ([7, 0, 7, 5], [7, 9, 7, 15], [0, 7, 5, 7], [9, 7, 15, 7]):
    cd.line(line, fill=15)
save_bmp(cursor, OUT / "cursor.bmp", pal)

make_charset(OUT / "text.char", "press-start-2p", 8, style="shadow", outline_color=0)
