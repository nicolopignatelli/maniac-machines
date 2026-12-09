# SPDX-License-Identifier: GPL-3.0-or-later
"""Draw everything Greenhouse needs. Run by `maniac build` as: assets.py OUT_DIR

Flat shapes on purpose: this fixture tests behaviour (inventory, dialogue,
rooms), so its art only has to be legible."""

import sys
from pathlib import Path

from PIL import Image, ImageDraw

from maniac.engine.resources.assets import Box, Palette, make_charset, save_bmp, sprite, write_still_costume
from maniac.stash.scene import Scene

OUT = Path(sys.argv[1])
W, H = 320, 144  # the classic interface leaves 144 rows for the room

pal = Palette()
for name, rgb in {
    "plank": (120, 84, 52), "plank_dk": (90, 60, 36), "floor": (70, 56, 44),
    "metal": (120, 130, 140), "metal_dk": (80, 88, 98), "door": (60, 110, 70),
    "sky": (150, 200, 230), "grass": (70, 140, 60), "grass_dk": (50, 110, 44),
    "soil": (96, 64, 40), "rose": (200, 40, 70), "leaf": (40, 100, 40),
    "brass": (220, 180, 70), "glove": (200, 150, 60), "paper": (236, 230, 210),
    "can": (90, 150, 190), "skin": (230, 180, 140), "shirt": (60, 90, 160),
    "apron": (120, 90, 60), "hair": (70, 50, 30), "cursor_bg": (255, 0, 255),
}.items():
    pal.add(name, rgb, index=255 if name == "cursor_bg" else None)
P = pal.names

# -- actors: a standing picture each (they slide when they walk) -----------------------
# Costume pixel i is drawn with room colour first + i: the hero's colours are
# 224.., the gardener's 232.. (added to the palette before the scenes are saved).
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

# -- the shed ---------------------------------------------------------------------------
shed_bg = Image.new("P", (W, H), P["plank"])
d = ImageDraw.Draw(shed_bg)
for x in range(0, W, 16):
    d.line([x, 0, x, 100], fill=P["plank_dk"])
d.rectangle([0, 100, W, H], fill=P["floor"])
d.rectangle([40, 24, 103, 99], fill=P["metal"])                 # the cabinet, closed
d.line([72, 24, 72, 99], fill=P["metal_dk"])
d.rectangle([66, 56, 70, 62], fill=P["brass"])                   # its lock
d.rectangle([248, 32, 287, 99], fill=P["door"])                  # the door to the garden
cabinet_open = Image.new("P", (64, 80), P["metal_dk"])
ImageDraw.Draw(cabinet_open).rectangle([4, 4, 59, 75], fill=P["floor"])

shed = Scene("shed", shed_bg)
shed.walkboxes([Box.rect(8, 104, 311, 140)])
shed.area("cabinet", (40, 24, 64, 80), hotspot=(72, 112), facing="north",
          pictures={"open": cabinet_open})
shed.area("door", (248, 32, 40, 68), hotspot=(268, 108), facing="north")
shed.point("start", (150, 124))
shed.point("from_garden", (268, 110))
shed.save(OUT, pal)

# -- the garden: the shed at its left end, the roses at its right -------------------------
garden_bg = Image.new("P", (W, H), P["sky"])
d = ImageDraw.Draw(garden_bg)
d.rectangle([0, 80, W, H], fill=P["grass"])
for x in range(0, W, 12):
    d.line([x, 80, x + 6, H], fill=P["grass_dk"])
d.rectangle([180, 92, 259, 115], fill=P["soil"])                 # the flowerbed
for x in range(188, 256, 16):
    d.ellipse([x, 84, x + 8, 92], fill=P["rose"])
    d.line([x + 4, 92, x + 4, 100], fill=P["leaf"])
d.rectangle([0, 30, 39, 99], fill=P["plank"])                    # the shed, at the edge
d.rectangle([12, 52, 35, 99], fill=P["door"])
can_here = Image.new("P", (16, 16), 0)
ImageDraw.Draw(can_here).rectangle([2, 4, 13, 15], fill=P["can"])
garden_bg.paste(P["grass"], (120, 112, 136, 128))

garden = Scene("garden", garden_bg)
garden.walkboxes([Box.rect(8, 104, 311, 140)])
garden.area("shed_door", (8, 52, 32, 48), hotspot=(28, 108), facing="west")
garden.area("flowerbed", (180, 88, 80, 28), hotspot=(220, 120), facing="north")
garden.area("can", (120, 112, 16, 16), hotspot=(128, 132), pictures={"here": can_here})
garden.point("from_shed", (40, 116))
garden.point("gardener", (290, 130))
garden.save(OUT, pal)

# -- inventory icons --------------------------------------------------------------------
for name, color in (("note", "paper"), ("key", "brass"), ("gloves", "glove"), ("can", "can")):
    icon = Image.new("P", (24, 16), 0)
    ImageDraw.Draw(icon).rectangle([4, 2, 19, 13], fill=P[color])
    save_bmp(icon, OUT / f"icon_{name}.bmp", pal)

# -- the cursor -----------------------------------------------------------------------------
cursor = Image.new("P", (16, 16), P["cursor_bg"])
cd = ImageDraw.Draw(cursor)
for line in ([7, 0, 7, 5], [7, 9, 7, 15], [0, 7, 5, 7], [9, 7, 15, 7]):
    cd.line(line, fill=15)
save_bmp(cursor, OUT / "cursor.bmp", pal)

make_charset(OUT / "text.char", "press-start-2p", 8, style="shadow", outline_color=0)
