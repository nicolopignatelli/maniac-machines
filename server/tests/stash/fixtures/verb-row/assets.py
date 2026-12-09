# SPDX-License-Identifier: GPL-3.0-or-later
"""Draw a beach, a boat and seven things to carry. Run by `maniac build` as:
assets.py OUT_DIR"""

import sys
from pathlib import Path

from PIL import Image, ImageDraw

from maniac.engine.resources.assets import Box, Palette, make_charset, save_bmp, sprite, write_still_costume
from maniac.stash.scene import Scene

OUT = Path(sys.argv[1])
W, H = 320, 144  # the verb row with an inventory row under it leaves 144 rows for the room

pal = Palette()
for name, rgb in {
    "sky": (150, 200, 230), "sea": (40, 90, 160), "sand": (220, 200, 140), "boat": (140, 80, 40),
    "shell": (240, 220, 210), "pebble": (120, 120, 120), "starfish": (230, 120, 60),
    "feather": (250, 250, 240), "bottle": (60, 150, 90), "rope": (180, 150, 90), "bucket": (200, 40, 40),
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

# The beach: the sea, a boat pulled up on the sand, a rope and a bucket lying.
bg = Image.new("P", (W, H), P["sky"])
d = ImageDraw.Draw(bg)
d.rectangle([0, 50, W, 79], fill=P["sea"])
d.rectangle([0, 80, W, H], fill=P["sand"])
d.polygon([(200, 70), (300, 70), (285, 95), (215, 95)], fill=P["boat"])
here = {}
for name, area in (("rope", (64, 112, 16, 16)), ("bucket", (120, 112, 16, 16))):
    pic = Image.new("P", (16, 16), P["sand"])
    ImageDraw.Draw(pic).rectangle([2, 4, 13, 15], fill=P[name])
    here[name] = (area, pic)
beach = Scene("beach", bg)
beach.walkboxes([Box.rect(8, 104, 311, 140)])
beach.area("boat", (200, 64, 104, 32), hotspot=(250, 108), facing="north")
for name, (area, pic) in here.items():
    beach.area(name, area, hotspot=(area[0] + 8, area[1] + 20), pictures={"here": pic})
beach.point("start", (30, 124))
beach.save(OUT, pal)

# The icons: one colour each, so a playtest can tell them apart.
for name in ("shell", "pebble", "starfish", "feather", "bottle", "rope", "bucket"):
    icon = Image.new("P", (24, 16), 0)
    ImageDraw.Draw(icon).rectangle([4, 2, 19, 13], fill=P[name])
    save_bmp(icon, OUT / f"icon_{name}.bmp", pal)

cursor = Image.new("P", (16, 16), P["cursor_bg"])
cd = ImageDraw.Draw(cursor)
for line in ([7, 0, 7, 5], [7, 9, 7, 15], [0, 7, 5, 7], [9, 7, 15, 7]):
    cd.line(line, fill=15)
save_bmp(cursor, OUT / "cursor.bmp", pal)

make_charset(OUT / "text.char", "press-start-2p", 8, style="shadow", outline_color=0)
