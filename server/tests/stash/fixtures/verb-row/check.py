# SPDX-License-Identifier: GPL-3.0-or-later
"""Run by tools/test after the playtest, on the same session: every text the
interface shows (verbs, the sentence line, the inventory arrow) is where
VerbRow puts it and as large as the build measures it with the game's
charset, which is what its checks for overlapping labels rely on."""

import sys
from pathlib import Path

from maniac.engine.resources.charset import read_charset
from maniac.engine.runtime.driver import drive
from maniac.engine.runtime.session import Session
from maniac.stash import story

s = Session.load(Path(sys.argv[1]))
game = story.load(Path(__file__).parent / "story.py")
layout = game.interface.layout(has_items=True)
font = read_charset(Path(s.game_dir) / f"{game.font}.char")   # the session plays the build
where = {b.verb.label: (b.x, b.y) for b in layout.buttons}
where.update(zip(layout.arrow_labels, layout.arrows, strict=True))
problems, seen = [], []
with drive(s) as d:
    d.game.command("mouse 160 60")              # the sentence line says something: "Walk to"
    d.game.command("step 2")
    for v in d.game.state()["verbs"]:
        if v["mode"] != "visible" or v["image"]:
            continue
        name = v["name"]
        x, y, w, h = v["rect"]
        want = (*where.get(name, (x, y)), font.width(name), font.bottom(name))
        seen.append(name)
        if (x, y, w, h) != want:
            problems.append(f"verb {name!r}: the engine draws it at {[x, y, w, h]}, the build expects {list(want)}")
for name in ("Walk to", "Look at", "Pick up", "Use", ">"):
    if name not in seen:
        problems.append(f"verb {name!r} isn't on screen to compare")
for p in problems:
    print(p)
print("FAIL" if problems else f"ok: {len(seen)} texts drawn as measured: {seen}")
sys.exit(1 if problems else 0)
