# SPDX-License-Identifier: GPL-3.0-or-later
"""Draw every image Knock Knock needs. Run by `maniac build` as: assets.py OUT_DIR"""

import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw

from maniac.assets import (Palette, Prop, check_size, layout_floor, make_charset, paste,
                           save_bmp, save_zplane, sprite, write_boxes)

OUT = Path(sys.argv[1])

# -- palette ------------------------------------------------------------------
# 0-15 EGA (text colours), scene colours from 16, the hero at 224-239,
# 255 is the cursor's transparent colour.
pal = Palette()
SKY = pal.ramp("sky", (8, 10, 34), (58, 40, 84), 8)
for name, rgb in {
    "star": (230, 230, 200), "moon": (240, 236, 200),
    "far": (22, 20, 44), "hedge": (20, 52, 36), "hedge_hi": (34, 76, 50),
    "brick": (122, 52, 44), "mortar": (70, 40, 40),
    "roof": (44, 46, 62), "roof_dk": (30, 32, 44),
    "stone": (150, 140, 128), "stone_dk": (104, 96, 90),
    "wood": (104, 64, 34), "wood_dk": (74, 44, 24), "brass": (220, 180, 70),
    "glow": (255, 214, 120), "glow_dk": (210, 150, 70), "frame": (60, 44, 36),
    "pave": (88, 88, 98), "pave_dk": (66, 66, 76), "curb": (54, 54, 62),
    "pole": (34, 36, 42), "lamp": (255, 240, 170),
    "inside": (250, 196, 110), "inside_dk": (196, 128, 64), "mat": (120, 40, 40),
    "shadow": (40, 22, 18),
}.items():
    pal.add(name, rgb)
P = pal.names

HERO = [  # costume colours, slot i -> room index 224 + i (slot 0 is transparent)
    (0, 0, 0), (24, 20, 28), (236, 188, 150), (200, 146, 112),
    (92, 52, 30), (64, 150, 110), (42, 104, 76), (58, 70, 120),
    (40, 48, 86), (40, 30, 26),
]
for i, rgb in enumerate(HERO):
    pal.add(f"hero{i}", rgb, index=224 + i)
pal.add("cursor_bg", (255, 0, 255), index=255)

# -- background: a street at night --------------------------------------------
W, H = 320, 200
LAMP_BASE = (90, 184, 101, 189)  # where the street lamp stands on the pavement


def street_lamp(draw: ImageDraw.ImageDraw, pole: int, light: int) -> None:
    """The street lamp, drawn into the background and into its z-plane."""
    draw.rectangle([94, 70, 97, 186], fill=pole)
    draw.rectangle(LAMP_BASE, fill=pole)
    draw.polygon([(86, 70), (105, 70), (100, 58), (91, 58)], fill=pole)
    draw.rectangle([90, 60, 101, 69], fill=light)


bg = Image.new("P", (W, H), 0)
d = ImageDraw.Draw(bg)

for i, c in enumerate(SKY):  # sky in bands, darkest on top
    d.rectangle([0, i * 18, W, i * 18 + 17], fill=c)
rng = random.Random(7)
for _ in range(60):
    x, y = rng.randrange(0, 170), rng.randrange(0, 110)
    bg.putpixel((x, y), P["star"])
d.ellipse([46, 18, 74, 46], fill=P["moon"])
for y in range(14, 43):  # bite out a crescent, restoring the sky band
    for x in range(54, 83):
        if (x - 68) ** 2 + (y - 28) ** 2 <= 14 ** 2:
            bg.putpixel((x, y), SKY[y // 18])

for x0, w, h in [(0, 40, 34), (36, 30, 46), (62, 44, 28), (100, 34, 52), (130, 40, 38)]:
    d.rectangle([x0, 160 - h - 16, x0 + w, 160], fill=P["far"])  # far rooftops
for x in range(-8, 170, 14):  # hedge
    d.ellipse([x, 130, x + 22, 166], fill=P["hedge"])
    d.ellipse([x + 4, 134, x + 14, 144], fill=P["hedge_hi"])

d.rectangle([160, 56, 319, 159], fill=P["brick"])  # house wall
for y in range(56, 160, 6):
    d.line([160, y, 319, y], fill=P["mortar"])
    off = 0 if (y // 6) % 2 else 6
    for x in range(160 + off, 320, 12):
        d.line([x, y, x, y + 5], fill=P["mortar"])
d.polygon([(148, 60), (240, 14), (332, 60)], fill=P["roof"])
for y in range(22, 60, 6):  # shingle rows, inside the roof triangle only
    d.line([148 + (60 - y) * 2, y, 332 - (60 - y) * 2, y], fill=P["roof_dk"])

d.rectangle([262, 82, 306, 122], fill=P["frame"])  # lit window
d.rectangle([266, 86, 302, 118], fill=P["glow"])
d.line([284, 86, 284, 118], fill=P["frame"], width=2)
d.line([266, 102, 302, 102], fill=P["frame"], width=2)
d.rectangle([260, 122, 308, 125], fill=P["stone"])

d.rectangle([202, 98, 245, 159], fill=P["stone_dk"])  # door frame
d.rectangle([204, 100, 243, 159], fill=P["stone"])
d.rectangle([208, 104, 239, 159], fill=P["wood"])  # the closed door
for x in range(208, 240, 8):
    d.line([x, 104, x, 159], fill=P["wood_dk"])
d.rectangle([233, 128, 235, 131], fill=P["brass"])
d.ellipse([218, 84, 230, 96], fill=P["glow_dk"])  # porch light
d.ellipse([221, 87, 227, 93], fill=P["lamp"])

d.rectangle([0, 160, W, 199], fill=P["pave"])  # pavement
for y in (172, 184):
    d.line([0, y, W, y], fill=P["pave_dk"])
for y0 in (160, 172, 184):
    for x in range((y0 // 12) % 2 * 16, W, 32):
        d.line([x, y0, x, y0 + 11], fill=P["pave_dk"])
d.rectangle([0, 194, W, 199], fill=P["curb"])
d.rectangle([200, 160, 247, 164], fill=P["stone"])  # doorstep

street_lamp(d, P["pole"], P["lamp"])

check_size(bg, "background")
save_bmp(bg, OUT / "street.bmp", pal)

# -- the street lamp's mask: what covers actors who walk behind it ------------
lamp = Image.new("P", (W, H), 0)
street_lamp(ImageDraw.Draw(lamp), 1, 1)

# -- the open door (object state 1) ---------------------------------------------
door = Image.new("P", (32, 56), P["inside"])
dd = ImageDraw.Draw(door)
for y in range(0, 24):
    dd.line([0, y, 31, y], fill=P["inside_dk"] if y < 12 else P["inside"])
dd.rectangle([0, 50, 31, 55], fill=P["mat"])
host = sprite([  # whoever opens the door, seen against the light
    "...SSS...",
    "..SSSSS..",
    "..SSSSS..",
    "...SSS...",
    "..SSSSS..",
    ".SSSSSSS.",
    ".SSSSSSS.",
    "SSSSSSSSS",
    "SSSSSSSSS",
    "SSSSSSSSS",
    "SSSSSSSSS",
    ".SSSSSSS.",
    ".SSSSSSS.",
    ".SSSSSSS.",
    "SSSSSSSSS",
    "SSSSSSSSS",
    "SSSSSSSSS",
    "SSSSSSSSS",
    "SSSSSSSSS",
    "SSSSSSSSS",
    "SSSSSSSSS",
    ".SS...SS.",
], {"S": P["shadow"]})
paste(door, host, (2, 28))
save_bmp(door, OUT / "door_open.bmp", pal)

# -- the cursor -----------------------------------------------------------------
cursor = Image.new("P", (16, 16), P["cursor_bg"])
cd = ImageDraw.Draw(cursor)
for color, width in ((0, 3), (15, 1)):  # black outline, then white cross
    for line in ([7, 0, 7, 5], [7, 9, 7, 15], [0, 7, 5, 7], [9, 7, 15, 7]):
        cd.line(line, fill=color, width=width)
save_bmp(cursor, OUT / "cursor.bmp", pal)

# -- the hero (a costume, facing east; the engine mirrors it for west) ---------
# K outline, S/s skin, H hair, G/g shirt, B/b trousers, W shoes
KEY = {"K": 1, "S": 2, "s": 3, "H": 4, "G": 5, "g": 6, "B": 7, "b": 8, "W": 9}
HEAD = [
    "......HHHH......",
    ".....HHHHHH.....",
    "....HHHHHHHH....",
    "....HHHHSSSS....",
    "....HHHSSSKS....",
    "....HHHSSSSSS...",
    "....HHsSSSSS....",
    ".....sSSSSSS....",
    "......SSSS......",
    ".......ss.......",
]
TALK_HEAD = HEAD[:7] + [".....sSSSSKS....", "......SSSS......", ".......ss......."]
BODY = [
    ".....GGGGGG.....",
    "....GGGGGGGG....",
    "....GGGGgGGG....",
    "....GGGGgGGG....",
    "....GGGGgGGG....",
    "....GGGGgGGG....",
    "....GGGGgGGG....",
    "....GGGGSGGG....",
    "....BBBBBBBB....",
    "....BBBBBBBB....",
]
LEGS_TOGETHER = [
    "....BBBBBBBB....",
    ".....BBBBBB.....",
    ".....BBBBBB.....",
    ".....BBbBBB.....",
    ".....BBbBBB.....",
    ".....BBbBBB.....",
    ".....BBbBBB.....",
    ".....BBbBBB.....",
    ".....BBbBBB.....",
    ".....BBbBBB.....",
    ".....WWWWWWWW...",
    ".....WWWWWWWW...",
]
# The walk cycle: four poses, one stride per leg. B is the near leg, b the far
# one (darker, drawn behind). In the contact poses the feet are 12 px apart,
# so one cycle covers two steps, 24 px; knockknock.scc picks the walk and
# animation speeds that make the feet keep pace with the ground.
NEAR_LEG_FORWARD = [  # contact: near foot lands in front
    "....BBBBBBBB....",
    "....bbbBBBBBB...",
    "...bbb..BBBBB...",
    "...bbb...BBBB...",
    "..bbb.....BBB...",
    "..bbb.....BBBB..",
    ".bbb.......BBB..",
    ".bbb.......BBB..",
    ".bbb........BBB.",
    ".bbb........BBB.",
    "WWW.........WWWW",
    "WW..........WWWW",
]
FAR_LEG_PASSING = [  # passing: near leg carries the weight, far leg swings through
    "....BBBBBBBB....",
    ".....BBBBBB.....",
    ".....BBBBBBb....",
    ".....BBBBBBbb...",
    ".....BBBBBBbb...",
    ".....BBBBBBb....",
    ".....BBBBBB.....",
    "....bBBBBBB.....",
    "...bbBBBBBB.....",
    ".WWWbBBBBBB.....",
    ".....WWWWWWWW...",
    ".....WWWWWWWW...",
]
FAR_LEG_FORWARD = [  # contact: far foot lands in front
    "....BBBBBBBB....",
    "....BBBBBBbbb...",
    "...BBBB..bbbb...",
    "...BBB....bbb...",
    "..BBB......bbb..",
    "..BBB......bbb..",
    ".BBB........bbb.",
    ".BBB........bbb.",
    ".BBB........bbb.",
    ".BBB........bbb.",
    "WWWW........WWWW",
    "WWW.........WWWW",
]
NEAR_LEG_PASSING = [  # passing: far leg carries the weight, near leg swings through
    "....BBBBBBBB....",
    ".....bBBBBBB....",
    ".....bbBBBBBB...",
    ".....bbbBBBBB...",
    ".....bbbBBBBB...",
    ".....bbBBBBB....",
    ".....bBBBBb.....",
    "....BBBBbbb.....",
    "...BBBbbbbb.....",
    ".WWW.bbbbbb.....",
    ".....WWWWWWWW...",
    ".....WWWWWWWW...",
]
frames = {
    "stand": HEAD + BODY + LEGS_TOGETHER,
    "talk": TALK_HEAD + BODY + LEGS_TOGETHER,
    "walk_00": HEAD + BODY + NEAR_LEG_FORWARD,
    "walk_01": HEAD + BODY + FAR_LEG_PASSING,
    "walk_02": HEAD + BODY + FAR_LEG_FORWARD,
    "walk_03": HEAD + BODY + NEAR_LEG_PASSING,
}
hero_pal = HERO + [(0, 0, 0)] * (16 - len(HERO))
for name, rows in frames.items():
    save_bmp(sprite(rows, KEY, outline=1), OUT / f"hero_{name}.bmp", hero_pal, ncolors=16)

# -- walkboxes and z-planes -------------------------------------------------------
# The pavement, with the lamp standing on it: the hero walks around its base,
# behind it when further back and in front of it when nearer.
floor = layout_floor((8, 166, 312, 196), [Prop(LAMP_BASE, lamp)])
write_boxes(OUT / "street.box", floor.boxes)
for n, plane in enumerate(floor.zplanes, 1):  # the room lists them in this order
    save_zplane(plane, OUT / f"street_z{n}.bmp")

# -- text -----------------------------------------------------------------------
# Press Start 2P (OFL-1.1) at its 8px design size, outlined in black so it
# reads over any background.
make_charset(OUT / "text.char", "press-start-2p", 8, style="outline", line_gap=2,
             outline_color=0)
