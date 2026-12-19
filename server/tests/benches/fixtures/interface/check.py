# SPDX-License-Identifier: GPL-3.0-or-later
"""The interface bench's record: run as check.py PROJECT_DIR after the bench
ran once in that project. Checks what it captured, then runs it again and
checks the run gives the same pictures (stepped sessions are reproducible)."""

import json
import sys
from pathlib import Path

from PIL import Image

from maniac.benches.records import Bench
from maniac.benches.run import run

project = Path(sys.argv[1])
bench = Bench(project, "interface")
record = json.loads((bench.out / "captures.json").read_text())
assert record["problem"] is None, record["problem"]
assert (record["bench"], record["aspect"], record["subject"]) == ("interface", "interface", None)
assert record["inputs"] and record["sdk"]
names = [c["name"] for c in record["captures"]]
assert names == ["Idle", "Pointing at the lamp", "Pointing at the sentence"], names
idle, pointing, at_line = record["captures"]
for c in record["captures"]:
    assert c["type"] == "state"
    assert c["screen"] == {"w": 320, "h": 200, "main_top": 0, "main_h": 144}, c["screen"]
    img = Image.open(bench.out / c["image"])
    assert img.size == (320, 200), img.size
slot = {s["symbol"]: s for s in idle["slots"]}
assert slot["Line"]["name"].strip() == "Walk to" and slot["Line"]["rect"] == [133, 150, 54, 8], slot["Line"]
assert slot["LookAt"]["color"] == 7 and "WalkTo" not in slot, sorted(slot)
assert {s["symbol"]: s for s in pointing["slots"]}["LookAt"]["color"] == 11
# The pointer is in the picture where the player sees it, and the record says where.
assert pointing["pointer"] == {"x": 160, "y": 40}, pointing["pointer"]
shot = Image.open(bench.out / pointing["image"]).convert("RGB")
assert shot.getpixel((160, 40)) == shot.getpixel((167, 47)) == (60, 90, 160), shot.getpixel((160, 40))
assert shot.getpixel((168, 40)) == (250, 220, 120)   # the lamp, past the pointer
# The slot under it is the one pointed at.
assert [s["symbol"] for s in at_line["slots"] if s["pointed"]] == ["Line"], at_line["slots"]
assert not any(s["pointed"] for s in idle["slots"] + pointing["slots"])

before = {c["image"]: (bench.out / c["image"]).read_bytes() for c in record["captures"]}
again = run(bench)
assert again["problem"] is None, again["problem"]
after = {c["image"]: (bench.out / c["image"]).read_bytes() for c in again["captures"]}
assert before == after, "a second run captured different pictures"
print("ok")
