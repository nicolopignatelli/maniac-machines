# SPDX-License-Identifier: GPL-3.0-or-later
"""The interface bench's assets: a room to show the interface over (the den,
its walkbox, the hero), the font (a glyph sheet), the mouse pointer, and
game.sch for its own presentation (ui.scc).
Run by the test suite as: assets.py OUT_DIR"""

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from maniac.engine.build.interface import write_header
from maniac.engine.resources.assets import (
    Box,
    Palette,
    font_path,
    make_charset_from_sheet,
    save_bmp,
    sprite,
    write_boxes,
    write_still_costume,
)

OUT = Path(sys.argv[1])
W, H = 320, 144

pal = Palette()
for name, rgb in {"wall": (180, 170, 150), "floor": (90, 70, 60), "lamp": (250, 220, 120),
                  "hair": (70, 50, 30), "skin": (230, 180, 140), "shirt": (60, 90, 160)}.items():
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

bg = Image.new("P", (W, H), P["wall"])
d = ImageDraw.Draw(bg)
d.rectangle([0, 100, W, H], fill=P["floor"])
d.ellipse([140, 20, 179, 59], fill=P["lamp"])
save_bmp(bg, OUT / "den.bmp", pal)
write_boxes(OUT / "den.box", [Box.rect(8, 104, 311, 140, name="floor")])

# The font comes as a glyph sheet: printable ASCII drawn into 8x8 cells, 16 to
# a row (here drawn from the toolchain's pixel font; a game draws its own).
CHARS = "".join(chr(c) for c in range(32, 127))
font = ImageFont.truetype(str(font_path("press-start-2p")), 8)
sheet = Image.new("RGB", (16 * 8, 6 * 8), (0, 0, 0))
draw = ImageDraw.Draw(sheet)
draw.fontmode = "1"
for i, c in enumerate(CHARS):
    draw.text(((i % 16) * 8, (i // 16) * 8), c, font=font, fill=(255, 255, 255))
sheet.save(OUT / "font.png")
make_charset_from_sheet(OUT / "text.char", OUT / "font.png", CHARS, (8, 8), style="shadow", space_width=8)
# The mouse pointer: an 8x8 square in the shirt's colour, its corner the hotspot.
save_bmp(Image.new("P", (8, 8), P["shirt"]), OUT / "pointer.bmp", pal)
# No default presentation: the game declares its own room Ui's verb (the
# sentence line, a number from UI_VERBS) and reads none of the default presentation's constants.
write_header(OUT, [
    "verb LookAt @ 2;",
    "verb Line @ 40;",
    "actor hero;",
    "room Den { script setupInterface(); script rightVerb(int obj); }",
    "room Pointers { object arrow; }",
], default_ui=False, LAST_ACTION=2)
