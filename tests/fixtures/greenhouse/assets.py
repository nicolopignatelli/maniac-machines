# SPDX-License-Identifier: GPL-3.0-or-later
"""Draw everything Greenhouse needs. Run by `maniac build` as: assets.py OUT_DIR

Flat shapes on purpose: this fixture tests behaviour (inventory, dialogue,
rooms), so its art only has to be legible."""

import sys
from pathlib import Path

from PIL import Image, ImageDraw

from maniac.assets import (
    Box,
    Palette,
    Scale,
    Scene,
    make_charset,
    music,
    save_bmp,
    sound,
    sprite,
    write_still_costume,
)

OUT = Path(sys.argv[1])
W, H = 320, 144  # the classic interface leaves 144 rows for the room
GW = 720         # the garden is wider than the screen: it scrolls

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
# Colour cycles: the shed's lamp pulses (bright, dim, off), the garden's pond
# flows. The playtest checks the colours shown against these.
LAMP = [(255, 232, 120), (168, 140, 64), (64, 52, 28)]
WATER = [(24, 64, 140), (36, 92, 176), (60, 124, 208), (120, 176, 232)]
lamp = pal.cycle("lamp", LAMP)
water = pal.cycle("water", WATER)
P = pal.names

# -- actors: a standing picture and a talking one each (they slide when they walk) ---
# Costume pixel i is drawn with room colour first + i: the hero's colours are
# 224.., the gardener's 232.. (added to the palette before the scenes are saved).
PERSON = [
    "..HHHH..",
    ".HSSSSH.",
    "..SSSS..",
    "..SSSS..",
    ".CCCCCC.",
    "CCCCCCCC",
    "CCCCCCCC",
    "CCCCCCCC",
    ".CCCCCC.",
    ".CC..CC.",
    ".CC..CC.",
    ".CC..CC.",
]
PERSON_TALKING = PERSON[:3] + ["..SHHS.."] + PERSON[4:]   # the mouth open (in the hair colour)
for name, coat, first in (("hero", "shirt", 224), ("gardener", "apron", 232)):
    colors = [(0, 0, 0), pal.colors[P["hair"]], pal.colors[P["skin"]], pal.colors[P[coat]]]
    for i, rgb in enumerate(colors):
        pal.add(f"{name}{i}", rgb, index=first + i)
    img = sprite(PERSON, {"H": 1, "S": 2, "C": 3}).resize((16, 24), Image.Resampling.NEAREST)
    save_bmp(img, OUT / f"{name}.bmp", colors, ncolors=16)
    talk = sprite(PERSON_TALKING, {"H": 1, "S": 2, "C": 3}).resize((16, 24), Image.Resampling.NEAREST)
    save_bmp(talk, OUT / f"{name}_talk.bmp", colors, ncolors=16)
    write_still_costume(OUT / f"{name}.scost", f"{name}.bmp", (-8, -24), colors=(first, first + 15),
                        talk=f"{name}_talk.bmp")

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
d.rectangle([150, 30, 165, 45], fill=P["lamp0"])                 # the lamp, all in the cycle's first colour
d.rectangle([230, 60, 237, 71], fill=P["metal"])                 # its switch
d.rectangle([232, 62, 235, 65], fill=P["metal_dk"])
cabinet_open = Image.new("P", (64, 80), P["metal_dk"])
ImageDraw.Draw(cabinet_open).rectangle([4, 4, 59, 75], fill=P["floor"])

shed = Scene("shed", shed_bg)
shed.walkboxes([Box.rect(8, 104, 311, 140)])
shed.area("cabinet", (40, 24, 64, 80), hotspot=(72, 112), facing="north",
          pictures={"open": cabinet_open})
shed.area("door", (248, 32, 40, 68), hotspot=(268, 108), facing="north")
shed.point("start", (150, 124))
shed.point("from_garden", (268, 110))
shed.area("switch", (230, 60, 8, 12), hotspot=(234, 106), facing="north")
# Backward: each step, every lamp colour takes the next one's, so the lamp
# (drawn in lamp0) shows LAMP[steps % 3]. 30 ticks: a step every 15 frames.
shed.cycle("lamp", lamp, delay=30, backward=True)
shed.save(OUT, pal)

# -- the garden: 720 wide, the shed at its left end, the roses at its right -----------------
garden_bg = Image.new("P", (GW, H), P["sky"])
d = ImageDraw.Draw(garden_bg)
d.rectangle([0, 80, GW, H], fill=P["grass"])
for x in range(0, GW, 12):
    d.line([x, 80, x + 6, H], fill=P["grass_dk"])
d.rectangle([580, 92, 699, 115], fill=P["soil"])                 # the flowerbed
for x in range(588, 696, 16):
    d.ellipse([x, 84, x + 8, 92], fill=P["rose"])
    d.line([x + 4, 92, x + 4, 100], fill=P["leaf"])
d.rectangle([0, 30, 39, 99], fill=P["plank"])                    # the shed, at the edge
d.rectangle([12, 52, 35, 99], fill=P["door"])
can_here = Image.new("P", (16, 16), 0)
ImageDraw.Draw(can_here).rectangle([2, 4, 13, 15], fill=P["can"])
garden_bg.paste(P["grass"], (120, 112, 136, 128))
# A path leads back from the lawn to the pond, narrowing into the distance.
PATH = [(300, 104), (380, 104), (355, 84), (325, 84)]
d.polygon(PATH, fill=P["soil"])
# The pond: stripes of the water colours, in order, so the forward cycle
# seems to flow left to right; its first stripe shows WATER[-steps % 4].
for i, x in enumerate(range(384, 448, 4)):
    d.rectangle([x, 84, x + 3, 99], fill=water[0] + i % 4)

garden = Scene("garden", garden_bg)
# Up the path, actors get smaller: full size where it leaves the lawn (row
# 104, as on the lawn, so nobody changes size crossing over), 170/255 at
# its far end (row 84). The engine computes 255 - 85 * (104 - y) / 20.
depth = Scale(far=(84, 170), near=(104, 255))
garden.walkboxes([Box.rect(8, 104, GW - 9, 140), Box(PATH, name="path", scale=depth)])
garden.area("shed_door", (8, 52, 32, 48), hotspot=(28, 108), facing="west")
garden.area("flowerbed", (580, 88, 120, 28), hotspot=(620, 120), facing="north")
garden.area("can", (120, 112, 16, 16), hotspot=(128, 132), pictures={"here": can_here})
garden.point("from_shed", (40, 116))
garden.point("gardener", (660, 130))
garden.area("pond", (384, 84, 64, 16), hotspot=(350, 88), facing="east")
garden.cycle("water", water, delay=8)                             # a step every 4 frames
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

# -- music (General MIDI: the story sets music="gm") ---------------------------------------
# The shed: a slow music box over a cello, four bars in A minor.
shed = music.Song(tempo=72, beats_per_bar=3)
shed.part("Cello", volume=70).play("A2:3 F2 C3 E2")
shed.part("Music Box", volume=90).play("E5:1 C5 A4  F5:1.5 E5:0.5 C5:1  G5:1 E5 C5  B4:2 r:1")
shed.save(OUT / "shed_theme.mid")

# The garden: a light flute and pizzicato strings, four bars in G.
garden = music.Song(tempo=112)
garden.part("Pizzicato Strings", volume=80).play("G2:1 D3 B2 D3  C3 G3 E3 G3  D3 A3 F#3 A3  G2 D3 G3:2")
garden.part("Flute", volume=96).play("B4:0.5 C5 D5:1 G5:2  E5:1 C5 G4:2  F#4:0.5 G4 A4:1 D5 C5  B4:4")
garden.save(OUT / "garden_theme.mid")

# -- a recording ---------------------------------------------------------------------------
# The gardener's "Here." is spoken from a recording instead of by eSpeak NG:
# voices/LINE.wav, named as `tools/maniac voices` lists the line. A real game
# ships what an actor recorded; this one hums two syllables, 0.3 s each with
# 0.2 s between, so the playtest knows when the mouth opens: ticks (1/60 s)
# 0-18 and 30-48.
syllable = sound.tone(140, 0.3, shape="triangle", volume=0.7).envelope(attack=0.005, release=0.005)
sound.save_wav(syllable + sound.silence(0.2) + syllable, OUT / "voices" / "gardener_here_f17d.wav")
