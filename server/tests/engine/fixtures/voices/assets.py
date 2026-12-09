# SPDX-License-Identifier: GPL-3.0-or-later
"""Draw a lawn with a sign, its walkbox, two people who open their mouths
to talk, and the font; hum the lines they say, as recordings, with their
mouth times (voices.sch) and names (lines.json). Run by the test suite as:
assets.py OUT_DIR"""

import sys
from pathlib import Path

from PIL import Image, ImageDraw

from maniac.engine.build.interface import write_header
from maniac.engine.build.lines import save as save_lines
from maniac.engine.resources import lipsync, sound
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
for name, rgb in {
    "sky": (150, 200, 230), "grass": (70, 140, 60), "wood": (120, 84, 52),
    "skin": (230, 180, 140), "hair": (70, 50, 30), "shirt": (60, 90, 160), "apron": (120, 90, 60),
}.items():
    pal.add(name, rgb)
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
save_bmp(bg, OUT / "lawn.bmp", pal)
write_boxes(OUT / "lawn.box", [Box.rect(8, 104, W - 9, 140, name="lawn")])
make_charset(OUT / "text.char", "press-start-2p", 8, style="shadow", outline_color=0)

# The lines, as recordings: a hummed syllable is 0.3 s, with 0.2 s between
# two, so the playtest knows when the mouth opens: the gardener's "Here.",
# two syllables, at ticks (1/60 s) 0-18 and 30-48.
syllable = sound.tone(140, 0.3, shape="triangle", volume=0.7).envelope(attack=0.005, release=0.005)
LINES = [("sign", "hero", "Keep off the grass.", 3), ("hello", "hero", "Hello.", 2),
         ("roses", "gardener", "Mind the roses!", 3), ("here", "gardener", "Here.", 2)]
defines, lines = {}, []
for name, speaker, text, syllables in LINES:
    w = syllable
    for _ in range(syllables - 1):
        w = w + sound.silence(0.2) + syllable
    sound.save_voc(w, OUT / f"{name}.voc")
    opens = lipsync.mouth(w)
    times = lipsync.sync_times(opens, round(w.seconds * lipsync.TICKS))
    defines[f"{name.upper()}_TIMES"] = ", ".join(map(str, times))
    lines.append({"id": name, "speaker": speaker, "text": text, "source": "recording",
                  "seconds": round(w.seconds, 3), "mouth": opens, "times": times})
(OUT / "voices.sch").write_text("".join(f"#define {k} {v}\n" for k, v in defines.items()))
save_lines(OUT, lines)
write_header(OUT, LAST_ACTION=3, VIEW_HEIGHT=H)
