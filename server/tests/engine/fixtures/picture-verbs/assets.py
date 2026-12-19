# SPDX-License-Identifier: GPL-3.0-or-later
"""Draw the den, its walkbox, the hero, the font and a picture a verb shows
(and its lit version), and write game.sch for a game whose presentation has a
picture verb.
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

# The font: the toolchain's pixel font, which draws every character game
# text can hold.
make_charset(OUT / "text.char", "press-start-2p", 8, style="shadow")
# No default presentation: the game declares its own room Ui's verb (the
# sentence line, a number from UI_VERBS) and reads none of the default presentation's constants.
# The pictures a verb shows, 16 pixels square, in the den's colours: one
# whole square each, so any column drawn in the wrong place shows.
for name, colour in (("star", "lamp"), ("star_lit", "shirt")):
    save_bmp(Image.new("P", (16, 16), P[colour]), OUT / f"{name}.bmp", pal)
# No default presentation: the game's own (ui.scc) has the sentence line and
# a picture verb, Star, both from UI_VERBS.
write_header(OUT, [
    "verb LookAt @ 2;",
    "verb Line @ 40, Star @ 41;",
    "actor hero;",
    "room Den { script setupInterface(); script rightVerb(int obj); }",
    "room Pictures { object star; object starLit; }",
], default_ui=False, LAST_ACTION=2)
