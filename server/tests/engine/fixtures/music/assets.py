# SPDX-License-Identifier: GPL-3.0-or-later
"""Draw a shed and a garden, their walkboxes, the player and the font;
compose a tune for each, and say where each loops (music.sch). The game's
settings choose General MIDI. Run by the test suite as: assets.py OUT_DIR"""

import sys
from pathlib import Path

from PIL import Image, ImageDraw

from maniac.engine.build.interface import write_header
from maniac.engine.build.settings import save as save_settings
from maniac.engine.resources import music
from maniac.engine.resources.assets import (
    Box,
    Palette,
    make_charset,
    save_bmp,
    sprite,
    write_boxes,
    write_defines,
    write_still_costume,
)

OUT = Path(sys.argv[1])
W, H = 320, 144

pal = Palette()
for name, rgb in {
    "plank": (120, 84, 52), "floor": (70, 56, 44), "door": (60, 110, 70),
    "sky": (150, 200, 230), "grass": (70, 140, 60),
    "skin": (230, 180, 140), "hair": (70, 50, 30), "shirt": (60, 90, 160),
}.items():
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

bg = Image.new("P", (W, H), P["plank"])
d = ImageDraw.Draw(bg)
d.rectangle([0, 100, W, H], fill=P["floor"])
d.rectangle([248, 32, 287, 99], fill=P["door"])
save_bmp(bg, OUT / "shed.bmp", pal)
write_boxes(OUT / "shed.box", [Box.rect(8, 104, 311, 140, name="floor")])

bg = Image.new("P", (W, H), P["sky"])
d = ImageDraw.Draw(bg)
d.rectangle([0, 80, W, H], fill=P["grass"])
d.rectangle([12, 52, 35, 99], fill=P["door"])
save_bmp(bg, OUT / "garden.bmp", pal)
write_boxes(OUT / "garden.box", [Box.rect(8, 104, 311, 140, name="lawn")])

make_charset(OUT / "text.char", "press-start-2p", 8, style="shadow", outline_color=0)

# -- music: General MIDI, the game's settings say -------------------------------------------
# The shed: a slow music box over a cello, four bars in A minor.
song = music.Song(tempo=72, beats_per_bar=3)
song.part("Cello", volume=70).play("A2:3 F2 C3 E2")
song.part("Music Box", volume=90).play("E5:1 C5 A4  F5:1.5 E5:0.5 C5:1  G5:1 E5 C5  B4:2 r:1")
song.save(OUT / "shed_theme.mid")

# The garden: a light flute and pizzicato strings, four bars in G.
song = music.Song(tempo=112)
song.part("Pizzicato Strings", volume=80).play("G2:1 D3 B2 D3  C3 G3 E3 G3  D3 A3 F#3 A3  G2 D3 G3:2")
song.part("Flute", volume=96).play("B4:0.5 C5 D5:1 G5:2  E5:1 C5 G4:2  F#4:0.5 G4 A4:1 D5 C5  B4:4")
song.save(OUT / "garden_theme.mid")

# Where each tune loops back to its start: its end, as iMUSE counts (beat, tick).
loops = {}
for name in ("shed", "garden"):
    beat, tick = music.prepare((OUT / f"{name}_theme.mid").read_bytes()).loop_point
    loops[f"{name.upper()}_LOOP_BEAT"], loops[f"{name.upper()}_LOOP_TICK"] = beat, tick
write_defines(OUT / "music.sch", {"IMUSE_SET_LOOP": 265, "LOOPS": 32767, **loops})
save_settings(OUT, {"music": "gm"})
write_header(OUT, [
    "actor hero;",
    "room Shed { object door; }",
    "room Garden { object shed_door; }",
    "room Sounds { sound shed_theme; sound garden_theme; }",
], VIEW_HEIGHT=H)
