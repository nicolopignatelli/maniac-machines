# SPDX-License-Identifier: GPL-3.0-or-later
"""Draw a pier wider than the screen, a captain and a boat; make a horn and
a sea shanty. Run by `maniac build` as: assets.py OUT_DIR"""

import sys
from pathlib import Path

from PIL import Image, ImageDraw

from maniac.engine.resources.assets import (
    Box,
    Palette,
    make_charset,
    music,
    save_bmp,
    sound,
    sprite,
    write_still_costume,
)
from maniac.stash.scene import Scene

OUT = Path(sys.argv[1])
W, H = 640, 144

pal = Palette()
for name, rgb in {
    "sky": (150, 200, 230), "plank": (140, 100, 60), "plank_dk": (100, 70, 40), "hull": (180, 40, 40),
    "rail": (90, 60, 30), "ticket": (240, 200, 80), "coin": (220, 180, 70),
    "skin": (230, 180, 140), "hair": (70, 50, 30), "shirt": (60, 90, 160), "coat": (30, 30, 70),
    "cursor_bg": (255, 0, 255),
}.items():
    pal.add(name, rgb, index=255 if name == "cursor_bg" else None)
WATER = [(24, 64, 140), (36, 92, 176), (60, 124, 208)]
water = pal.cycle("water", WATER)
P = pal.names

PERSON = [
    "..HHHH..", ".HSSSSH.", "..SSSS..", "..SSSS..", ".CCCCCC.", "CCCCCCCC",
    "CCCCCCCC", "CCCCCCCC", ".CCCCCC.", ".CC..CC.", ".CC..CC.", ".CC..CC.",
]
for name, coat, first in (("hero", "shirt", 224), ("captain", "coat", 232)):
    colors = [(0, 0, 0), pal.colors[P["hair"]], pal.colors[P["skin"]], pal.colors[P[coat]]]
    for i, rgb in enumerate(colors):
        pal.add(f"{name}{i}", rgb, index=first + i)
    img = sprite(PERSON, {"H": 1, "S": 2, "C": 3}).resize((16, 24), Image.Resampling.NEAREST)
    save_bmp(img, OUT / f"{name}.bmp", colors, ncolors=16)
    write_still_costume(OUT / f"{name}.scost", f"{name}.bmp", (-8, -24), colors=(first, first + 15))

# The pier runs out over the water to a boat at its far end; a gangway
# leans against the pier until it is let down.
bg = Image.new("P", (W, H), P["sky"])
d = ImageDraw.Draw(bg)
for i, y in enumerate(range(60, H, 4)):
    d.rectangle([0, y, W, y + 3], fill=water[0] + i % 3)
d.rectangle([0, 100, 600, H], fill=P["plank"])
for x in range(0, 600, 16):
    d.line([x, 100, x, H], fill=P["plank_dk"])
d.polygon([(560, 40), (636, 40), (628, 96), (568, 96)], fill=P["hull"])
d.rectangle([536, 64, 543, 99], fill=P["rail"])                  # the gangway, up
down = Image.new("P", (32, 8), P["sky"])
ImageDraw.Draw(down).rectangle([0, 2, 31, 5], fill=P["rail"])
pier = Scene("pier", bg)
pier.walkboxes([Box.rect(8, 104, 591, 140)])
pier.area("boat", (560, 40, 80, 56), hotspot=(580, 110), facing="east")
pier.area("gangway", (528, 64, 32, 40), hotspot=(540, 112), facing="north", pictures={"down": down.resize((32, 40))})
pier.point("start", (60, 124))
pier.point("captain", (280, 128))
pier.point("deck", (500, 120))
pier.cycle("water", water, delay=16)
pier.save(OUT, pal)

for name in ("ticket", "coin"):
    icon = Image.new("P", (24, 16), 0)
    ImageDraw.Draw(icon).rectangle([4, 2, 19, 13], fill=P[name])
    save_bmp(icon, OUT / f"icon_{name}.bmp", pal)

cursor = Image.new("P", (16, 16), P["cursor_bg"])
cd = ImageDraw.Draw(cursor)
for line in ([7, 0, 7, 5], [7, 9, 7, 15], [0, 7, 5, 7], [9, 7, 15, 7]):
    cd.line(line, fill=15)
save_bmp(cursor, OUT / "cursor.bmp", pal)

make_charset(OUT / "text.char", "press-start-2p", 8, style="shadow", outline_color=0)

# The ship's horn, once; the shanty, looping.
horn = sound.mix(sound.tone(110, 1.5, shape="saw", volume=0.5), sound.tone(165, 1.5, volume=0.3))
sound.save_voc(horn.lowpass(900).envelope(attack=0.05, release=0.3).normalize(0.8), OUT / "horn.voc")
shanty = music.Song(tempo=120, beats_per_bar=3)
shanty.part("Accordion", volume=90).play("D4:1 F#4 A4  D5:2 A4:1  G4:1 B4 D5  F#4:3")
shanty.save(OUT / "shanty.mid")
