# SPDX-License-Identifier: GPL-3.0-or-later
"""Draw a lawn with a path leading back to a pond, its walkboxes (the path's
with a scale), the player and the font. Run by the test suite as:
assets.py OUT_DIR"""

import sys
from pathlib import Path

from PIL import Image, ImageDraw

from maniac.engine.build.interface import write_header
from maniac.engine.resources.assets import Box, Palette, Scale, save_bmp, sprite, write_boxes, write_still_costume
from maniac.engine.resources.charset import make_charset

OUT = Path(sys.argv[1])
W, H = 320, 144

pal = Palette()
for name, rgb in {"sky": (150, 200, 230), "grass": (70, 140, 60), "soil": (96, 64, 40), "water": (36, 92, 176),
                  "skin": (230, 180, 140), "hair": (70, 50, 30), "shirt": (60, 90, 160)}.items():
    pal.add(name, rgb)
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
save_bmp(bg, OUT / "lawn.bmp", pal)

# Up the path, actors get smaller: full size where it leaves the lawn (row
# 104, as on the lawn, so nobody changes size crossing over), 170/255 at
# its far end (row 84). The engine computes 255 - 85 * (104 - y) / 20.
depth = Scale(far=(84, 170), near=(104, 255))
write_boxes(OUT / "lawn.box", [Box.rect(8, 104, W - 9, 140, name="lawn"), Box(PATH, name="path", scale=depth)])

make_charset(OUT / "text.char", "press-start-2p", 8, style="shadow", outline_color=0)
write_header(OUT, LAST_ACTION=2, VIEW_HEIGHT=H)
