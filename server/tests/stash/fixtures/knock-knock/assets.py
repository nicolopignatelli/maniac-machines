# SPDX-License-Identifier: GPL-3.0-or-later
"""Draw every image Knock Knock needs. Run by `maniac build` as: assets.py OUT_DIR"""

import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw

from maniac.engine.resources.assets import (
    Palette,
    Prop,
    layout_floor,
    make_charset,
    music,
    paste,
    save_bmp,
    sound,
    sprite,
)
from maniac.stash.scene import Scene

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
# The room is the top 176 rows of the screen; the verbs are below it. The
# scene is laid out from a few lines, so moving one moves everything on it;
# the story gets the places it needs by name from the scene (written below).
W, H = 320, 176
STREET = 136                     # top of the pavement: walls and the hedge stand on it
FLOOR = (8, STREET + 6, 312, H - 4)  # where actors walk (the pavement, but the curb)
WALL_TOP = 32                    # top of the house wall; the roof sits on it
DOOR_X, DOOR_W, DOOR_H = 208, 32, 56
DOOR_Y = STREET - DOOR_H         # the door stands on the street
LAMP_TOP = STREET - 102          # top of the street lamp's head
LAMP_BASE = (90, STREET + 24, 101, STREET + 29)  # where the lamp stands on the pavement


def street_lamp(draw: ImageDraw.ImageDraw, pole: int, light: int) -> None:
    """The street lamp, drawn into the background and into its z-plane."""
    draw.rectangle([94, LAMP_TOP + 12, 97, LAMP_BASE[3] - 3], fill=pole)
    draw.rectangle(LAMP_BASE, fill=pole)
    draw.polygon([(86, LAMP_TOP + 12), (105, LAMP_TOP + 12), (100, LAMP_TOP), (91, LAMP_TOP)], fill=pole)
    draw.rectangle([90, LAMP_TOP + 2, 101, LAMP_TOP + 11], fill=light)


bg = Image.new("P", (W, H), 0)
d = ImageDraw.Draw(bg)

for i, c in enumerate(SKY):  # sky in bands, darkest on top
    d.rectangle([0, i * 18, W, i * 18 + 17], fill=c)
rng = random.Random(7)
for _ in range(60):  # stars, above the hedge
    x, y = rng.randrange(0, 170), rng.randrange(0, STREET - 50)
    bg.putpixel((x, y), P["star"])
d.ellipse([46, 18, 74, 46], fill=P["moon"])
for y in range(14, 43):  # bite out a crescent, restoring the sky band
    for x in range(54, 83):
        if (x - 68) ** 2 + (y - 28) ** 2 <= 14 ** 2:
            bg.putpixel((x, y), SKY[y // 18])

for x0, w, h in [(0, 40, 34), (36, 30, 46), (62, 44, 28), (100, 34, 52), (130, 40, 38)]:
    d.rectangle([x0, STREET - h - 16, x0 + w, STREET], fill=P["far"])  # far rooftops, behind the hedge
for x in range(-8, 170, 14):  # hedge
    d.ellipse([x, STREET - 30, x + 22, STREET + 6], fill=P["hedge"])
    d.ellipse([x + 4, STREET - 26, x + 14, STREET - 16], fill=P["hedge_hi"])

d.rectangle([160, WALL_TOP, 319, STREET - 1], fill=P["brick"])  # house wall
for y in range(WALL_TOP, STREET, 6):
    d.line([160, y, 319, y], fill=P["mortar"])
    off = 0 if (y // 6) % 2 else 6
    for x in range(160 + off, 320, 12):
        d.line([x, y, x, y + 5], fill=P["mortar"])
EAVES = WALL_TOP + 4
d.polygon([(148, EAVES), (240, WALL_TOP - 42), (332, EAVES)], fill=P["roof"])  # its peak is out of view
for y in range(WALL_TOP - 34, EAVES, 6):  # shingle rows, inside the roof triangle only
    d.line([148 + (EAVES - y) * 2, y, 332 - (EAVES - y) * 2, y], fill=P["roof_dk"])

d.rectangle([262, STREET - 78, 306, STREET - 38], fill=P["frame"])  # lit window
d.rectangle([266, STREET - 74, 302, STREET - 42], fill=P["glow"])
d.line([284, STREET - 74, 284, STREET - 42], fill=P["frame"], width=2)
d.line([266, STREET - 58, 302, STREET - 58], fill=P["frame"], width=2)
d.rectangle([260, STREET - 38, 308, STREET - 35], fill=P["stone"])

d.rectangle([DOOR_X - 6, DOOR_Y - 6, DOOR_X + DOOR_W + 5, STREET - 1], fill=P["stone_dk"])  # door frame
d.rectangle([DOOR_X - 4, DOOR_Y - 4, DOOR_X + DOOR_W + 3, STREET - 1], fill=P["stone"])
d.rectangle([DOOR_X, DOOR_Y, DOOR_X + DOOR_W - 1, STREET - 1], fill=P["wood"])  # the closed door
for x in range(DOOR_X, DOOR_X + DOOR_W, 8):
    d.line([x, DOOR_Y, x, STREET - 1], fill=P["wood_dk"])
d.rectangle([DOOR_X + 25, DOOR_Y + 24, DOOR_X + 27, DOOR_Y + 27], fill=P["brass"])
d.ellipse([DOOR_X + 10, DOOR_Y - 20, DOOR_X + 22, DOOR_Y - 8], fill=P["glow_dk"])  # porch light
d.ellipse([DOOR_X + 13, DOOR_Y - 17, DOOR_X + 19, DOOR_Y - 11], fill=P["lamp"])

d.rectangle([0, STREET, W, H - 1], fill=P["pave"])  # pavement
for y in (STREET + 12, STREET + 24):
    d.line([0, y, W, y], fill=P["pave_dk"])
for y0 in (STREET, STREET + 12, STREET + 24):
    for x in range((y0 // 12) % 2 * 16, W, 32):
        d.line([x, y0, x, y0 + 11], fill=P["pave_dk"])
d.rectangle([0, H - 6, W, H - 1], fill=P["curb"])
d.rectangle([DOOR_X - 8, STREET, DOOR_X + DOOR_W + 7, STREET + 4], fill=P["stone"])  # doorstep

street_lamp(d, P["pole"], P["lamp"])

# -- the lamp's light: a translucent actor -----------------------------------------
# The cone is an actor in shadow mode: where it is drawn, each pixel becomes
# the shadow table's colour for what was there, so whatever stands in it,
# the hero included, is lit. The table scales colours by LIGHT/256 and picks
# the nearest among the colours Palette.shade adds for everything the cone
# can fall on: the scene under it and the hero.
LIGHT = (330, 300, 220)  # warm: more red, less blue
CONE = [(90, LAMP_TOP + 12), (101, LAMP_TOP + 12), (128, FLOOR[3]), (64, FLOOR[3])]
cone = Image.new("P", (W, H), 0)
ImageDraw.Draw(cone).polygon(CONE, fill=1)
under = {bg.getpixel((x, y)) for y in range(H) for x in range(W) if cone.getpixel((x, y))}
lit = pal.shade("lit", sorted(under) + [224 + i for i in range(1, len(HERO))], LIGHT)

# -- the street lamp's mask: what covers actors who walk behind it ------------
lamp = Image.new("P", (W, H), 0)
street_lamp(ImageDraw.Draw(lamp), 1, 1)

# -- the open door (object state 1) ---------------------------------------------
door = Image.new("P", (DOOR_W, DOOR_H), P["inside"])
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
# so one cycle covers two steps, 24 px; story.py picks the walk and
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

# -- the scene ---------------------------------------------------------------------
# The pavement, with the lamp standing on it: the hero walks around its base,
# behind it when further back and in front of it when nearer.
floor = layout_floor(FLOOR, [Prop(LAMP_BASE, lamp)])
scene = Scene("street", bg)
for plane in floor.zplanes:
    scene.zplane(plane)
scene.walkboxes(floor.boxes)
# What the story names: the things to click, where people stand, the light.
scene.area("door", (DOOR_X, DOOR_Y, DOOR_W, DOOR_H), hotspot=(DOOR_X + 22, FLOOR[1]),
           facing="north", pictures={"open": door})          # the hero stands there to knock
LAMP_Y = LAMP_TOP // 8 * 8
scene.area("lamp", (88, LAMP_Y, 16, -(-(LAMP_BASE[3] - LAMP_Y) // 8) * 8),
           hotspot=(96, FLOOR[3] - 2), facing="north")      # in front of its base
HERO_Y = FLOOR[1] + 12
scene.point("start", (30, HERO_Y))
scene.point("arrive", (120, HERO_Y))
scene.point("inside", (DOOR_X + 16, FLOOR[1]))              # where the hero walks in
scene.point("host", (DOOR_X + 16, DOOR_Y + 46))             # whoever answers, behind the door
scene.light("light", cone, feet=(96, H - 1), scale=LIGHT, colors=lit)  # drawn after anyone on the floor
scene.save(OUT, pal)

# -- text -----------------------------------------------------------------------
# Press Start 2P (OFL-1.1) at its 8px design size, outlined in black so it
# reads over any background.
make_charset(OUT / "text.char", "press-start-2p", 8, style="outline", line_gap=2,
             outline_color=0)

# -- sound -----------------------------------------------------------------------
# Two raps on wood: each a burst of muffled noise over a short falling thump.
def rap(seed: int) -> sound.Wave:
    body = sound.noise(0.05, seed=seed).lowpass(700).envelope(attack=0.002, release=0.045)
    thump = sound.sweep(160, 70, 0.05, volume=0.8).envelope(attack=0.002, release=0.045)
    return sound.mix(body, thump)


sound.save_voc((rap(1) + sound.silence(0.12) + rap(2)).normalize(0.9), OUT / "knock.voc")

# The lamp's hum: mains hum, a low buzz and its octave, swelling in and out.
hum = sound.mix(sound.tone(60, 3.0, shape="saw", volume=0.5).lowpass(400),
                sound.tone(120, 3.0, volume=0.3))
sound.save_voc(hum.envelope(attack=0.3, release=0.5).normalize(0.5), OUT / "hum.voc", rate=11025)

# -- music -----------------------------------------------------------------------
# The street at night: eight bars of slow jazz that loop. Dm7 G7 Cmaj7 A7,
# Dm7 G7 Em7-A7 Dm7-G7: a walking bass, piano chords on the off-beats, a
# vibraphone tune and a soft ride cymbal.
theme = music.Song(tempo=92)
theme.part("Acoustic Bass", volume=96).play(
    "D2:1 F2 A2 C3  G1 B1 D2 F2  C2 E2 G2 B2  A1 C#2 E2 G2 "
    "D2 F2 A2 C3  G1 B1 D2 F2  E2 G2 A1 C#2  D2 F2 G1 B1")
piano = theme.part("Electric Piano 1", volume=64)
for chord in ["F3+A3+C4", "F3+B3+D4", "E3+G3+B3", "E3+G3+C#4",
              "F3+A3+C4", "F3+B3+D4", "D3+G3+B3", "F3+A3+C4"]:
    piano.play(f"r:1 {chord}:1 r:1 {chord}:1")
theme.part("Vibraphone", volume=84).play(
    "F4:1 A4 C5:1.5 A4:0.5  B4:1 G4 F4:2  E4:1 G4 B4 C5  C#5:1.5 A4:0.5 E4:2 "
    "D4:1 F4 A4 C5  B4:1.5 A4:0.5 G4:1 F4  E4:1 G4 C#5 A4  D4:3 r:1")
drums = theme.drums(volume=48)
drums.play("ride:1 ride:0.67 ride:0.33 " * 16)          # a swung ride, bar after bar
drums.at(0).play("r:1 hat_pedal:1 " * 16, velocity=40)  # the hi-hat on 2 and 4
theme.save(OUT / "theme.mid")
