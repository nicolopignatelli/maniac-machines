# SPDX-License-Identifier: GPL-3.0-or-later
"""The light fixture: stripes of colours, half of them under a translucent
actor. light.json records the palette and the light so check.py can compare
the engine's shadow table with maniac.assets.shadow_table."""

import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

from maniac.assets import Palette, make_charset, save_bmp, write_defines, write_still_costume

OUT = Path(sys.argv[1])
W, H = 320, 200
LIGHT = (330, 300, 220)

# Colours that test the table's corners: dark and bright, saturated and grey,
# ones that scale past the brightest value, near-duplicates.
STRIPES = [
    (0, 0, 0), (8, 8, 8), (34, 36, 42), (66, 66, 76), (88, 88, 98), (120, 40, 40),
    (40, 120, 40), (40, 40, 120), (200, 146, 112), (236, 188, 150), (250, 250, 250),
    (255, 0, 255), (90, 91, 92), (91, 90, 92), (180, 60, 200), (16, 200, 220),
]
pal = Palette()
idx = [pal.add(f"stripe{i}", rgb) for i, rgb in enumerate(STRIPES)]
first, last = pal.shade("lit", idx, LIGHT)

room = Image.new("P", (W, H), 0)
d = ImageDraw.Draw(room)
for i, c in enumerate(idx):  # horizontal stripes, 12 rows each
    d.rectangle([0, i * 12, W - 1, i * 12 + 11], fill=c)
save_bmp(room, OUT / "stripes.bmp", pal)

# The light covers the right half of the room.
save_bmp(Image.new("P", (W // 2, H), 1), OUT / "light_half.bmp", [(0, 0, 0), (255, 255, 255)], ncolors=16)
write_still_costume(OUT / "light.scost", "light_half.bmp", (0, -(H - 1)))  # the actor stands at (160, 199)
write_defines(OUT / "light.sch", {"LIGHT_RED": LIGHT[0], "LIGHT_GREEN": LIGHT[1], "LIGHT_BLUE": LIGHT[2],
                                  "LIGHT_FIRST": first, "LIGHT_LAST": last})
(OUT / "light.json").write_text(json.dumps({
    "colors": pal.colors, "scale": LIGHT, "first": first, "last": last,
    "stripes": idx, "stripe_height": 12,
}))
make_charset(OUT / "text.char", "press-start-2p", 8)
