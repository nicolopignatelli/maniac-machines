# SPDX-License-Identifier: GPL-3.0-or-later
"""Run by tools/test after the playtest, on the same session: the engine's
shadow table must be the one maniac.engine.resources.assets.shadow_table predicts, and every
stripe under the light must show its predicted colour. The cycling stripe's
colours have moved by then: the table follows them, but the engine doesn't
draw the light again for that, so its half of the stripe still shows the
lit first colour. That is why maniac.stash.scene refuses a light over colours
that cycle."""

import json
import sys
from pathlib import Path

from maniac.engine.resources.assets import shadow_table
from maniac.engine.runtime.driver import drive
from maniac.engine.runtime.session import Session

s = Session.load(Path(sys.argv[1]))
facts = json.loads((Path(s.game_dir) / "light.json").read_text())
colors = [tuple(c) for c in facts["colors"]]
drawn_with = shadow_table(colors, tuple(facts["scale"]), facts["first"], facts["last"])  # at the first draw
problems = []
with drive(s) as d:
    got = d.game.command("palette")
    # After `steps` forward steps, cycle entry i shows the colour entry i -
    # steps had, and the shadow table entry moved with it.
    a, b = facts["cycle"]
    steps = got["cycles"][0]["steps"]
    if steps % (b - a + 1) == 0:
        problems.append(f"the cycle took {steps} steps: its colours are back where they started, "
                        "so this check would not see whether the table followed them")
    def moved(i: int) -> int:
        return a + (i - a - steps) % (b - a + 1) if a <= i <= b else i
    want = [drawn_with[moved(i)] for i in range(256)]
    wrong = [i for i in range(256) if got["shadow"][i] != want[i]]
    if wrong:
        problems.append(f"shadow table differs at {len(wrong)} colours, e.g. {wrong[0]}: "
                        f"engine {got['shadow'][wrong[0]]}, maniac.engine.resources.assets {want[wrong[0]]}")
    for n, c in enumerate(facts["stripes"]):
        y = n * facts["stripe_height"] + 6
        lit = d.game.command(f"pixel 240 {y}")
        unlit = d.game.command(f"pixel 80 {y}")
        if lit["index"] != want[c] or unlit["index"] != c:
            problems.append(f"stripe {n} (colour {c}): lit {lit['index']} (want {want[c]}), "
                            f"unlit {unlit['index']} (want {c})")
    y = facts["cycle_row"]
    lit, unlit = d.game.command(f"pixel 240 {y}"), d.game.command(f"pixel 80 {y}")
    shown, drawn = colors[moved(a)], colors[drawn_with[a]]
    if tuple(unlit["rgb"]) != shown or tuple(lit["rgb"]) != drawn:
        problems.append(f"cycling stripe after {steps} steps: unlit {unlit['rgb']} (want {list(shown)}), "
                        f"lit {lit['rgb']} (want {list(drawn)}, as first drawn)")
for p in problems:
    print(p)
print("FAIL" if problems else f"ok: shadow table and {len(facts['stripes'])} lit stripes as predicted, "
      f"the table following the cycle after {steps} steps, the light's pixels as first drawn")
sys.exit(1 if problems else 0)
