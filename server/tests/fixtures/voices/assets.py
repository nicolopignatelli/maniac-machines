# SPDX-License-Identifier: GPL-3.0-or-later
"""Draw a lawn and two people, and record the gardener's "Here.". Run by
`maniac build` as: assets.py OUT_DIR"""

import sys
from pathlib import Path

from PIL import Image, ImageDraw

from maniac.sdk.assets import Box, Palette, Scene, make_charset, save_bmp, sound, sprite, write_still_costume

OUT = Path(sys.argv[1])
W, H = 320, 144

pal = Palette()
for name, rgb in {
    "sky": (150, 200, 230), "grass": (70, 140, 60), "wood": (120, 84, 52),
    "skin": (230, 180, 140), "hair": (70, 50, 30), "shirt": (60, 90, 160), "apron": (120, 90, 60),
    "cursor_bg": (255, 0, 255),
}.items():
    pal.add(name, rgb, index=255 if name == "cursor_bg" else None)
P = pal.names

# Two people, standing and talking (the mouth open), the hero in room
# colours 224.., the gardener in 232...
PERSON = [
    "..HHHH..", ".HSSSSH.", "..SSSS..", "..SSSS..", ".CCCCCC.", "CCCCCCCC",
    "CCCCCCCC", "CCCCCCCC", ".CCCCCC.", ".CC..CC.", ".CC..CC.", ".CC..CC.",
]
TALKING = PERSON[:3] + ["..SHHS.."] + PERSON[4:]
for name, coat, first in (("hero", "shirt", 224), ("gardener", "apron", 232)):
    colors = [(0, 0, 0), pal.colors[P["hair"]], pal.colors[P["skin"]], pal.colors[P[coat]]]
    for i, rgb in enumerate(colors):
        pal.add(f"{name}{i}", rgb, index=first + i)
    for suffix, rows in (("", PERSON), ("_talk", TALKING)):
        img = sprite(rows, {"H": 1, "S": 2, "C": 3}).resize((16, 24), Image.Resampling.NEAREST)
        save_bmp(img, OUT / f"{name}{suffix}.bmp", colors, ncolors=16)
    write_still_costume(OUT / f"{name}.scost", f"{name}.bmp", (-8, -24), colors=(first, first + 15),
                        talk=f"{name}_talk.bmp")

bg = Image.new("P", (W, H), P["sky"])
d = ImageDraw.Draw(bg)
d.rectangle([0, 80, W, H], fill=P["grass"])
d.rectangle([60, 60, 99, 79], fill=P["wood"])     # a sign
d.rectangle([78, 80, 81, 99], fill=P["wood"])
lawn = Scene("lawn", bg)
lawn.walkboxes([Box.rect(8, 104, W - 9, 140)])
lawn.area("sign", (60, 60, 40, 40), hotspot=(80, 110), facing="north")
lawn.point("start", (120, 124))
lawn.point("gardener", (240, 124))
lawn.save(OUT, pal)

cursor = Image.new("P", (16, 16), P["cursor_bg"])
cd = ImageDraw.Draw(cursor)
for line in ([7, 0, 7, 5], [7, 9, 7, 15], [0, 7, 5, 7], [9, 7, 15, 7]):
    cd.line(line, fill=15)
save_bmp(cursor, OUT / "cursor.bmp", pal)

make_charset(OUT / "text.char", "press-start-2p", 8, style="shadow", outline_color=0)

# The gardener's "Here." is spoken from a recording instead of by eSpeak NG:
# voices/LINE.wav, named as `tools/maniac voices` lists the line. A real game
# ships what an actor recorded; this one hums two syllables, 0.3 s each with
# 0.2 s between, so the playtest knows when the mouth opens: ticks (1/60 s)
# 0-18 and 30-48.
syllable = sound.tone(140, 0.3, shape="triangle", volume=0.7).envelope(attack=0.005, release=0.005)
sound.save_wav(syllable + sound.silence(0.2) + syllable, OUT / "voices" / "gardener_here_f17d.wav")
