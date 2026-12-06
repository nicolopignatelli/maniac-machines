# SPDX-License-Identifier: GPL-3.0-or-later
"""Run by tools/test after the playtest, on the same session: the engine's
shadow table must be the one maniac.assets.shadow_table predicts, and every
stripe under the light must show its predicted colour."""

import json
import sys
from pathlib import Path

from maniac.assets import shadow_table
from maniac.driver import drive
from maniac.session import Session

s = Session.load()
facts = json.loads((Path(s.game_dir) / "light.json").read_text())
colors = [tuple(c) for c in facts["colors"]]
want = shadow_table(colors, tuple(facts["scale"]), facts["first"], facts["last"])
problems = []
with drive(s) as d:
    got = d.game.command("palette")
    wrong = [i for i in range(256) if got["shadow"][i] != want[i]]
    if wrong:
        problems.append(f"shadow table differs at {len(wrong)} colours, e.g. {wrong[0]}: "
                        f"engine {got['shadow'][wrong[0]]}, maniac.assets {want[wrong[0]]}")
    for n, c in enumerate(facts["stripes"]):
        y = n * facts["stripe_height"] + 6
        lit = d.game.command(f"pixel 240 {y}")
        unlit = d.game.command(f"pixel 80 {y}")
        if lit["index"] != want[c] or unlit["index"] != c:
            problems.append(f"stripe {n} (colour {c}): lit {lit['index']} (want {want[c]}), "
                            f"unlit {unlit['index']} (want {c})")
for p in problems:
    print(p)
print("FAIL" if problems else f"ok: shadow table and {len(facts['stripes'])} lit stripes as predicted")
sys.exit(1 if problems else 0)
