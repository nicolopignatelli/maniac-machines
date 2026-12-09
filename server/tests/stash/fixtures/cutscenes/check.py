# SPDX-License-Identifier: GPL-3.0-or-later
"""Run by tools/test after the playtest, on the same session: the captain's
cutscene played through, then skipped (Esc) at points along the way, each
time from the same save. Every skip must leave the game as the whole
cutscene does: the same items, flags, counter, object states, actors where
they stand and face, the camera, the music, the colour cycle, the screen's
brightness, the player back in control."""

import sys
from pathlib import Path

from maniac.engine.runtime.driver import drive
from maniac.engine.runtime.playtest import Transcript, wait_until
from maniac.engine.runtime.session import Session

# Where to skip: a description, and what to wait for first.
SKIPS = [
    ("during the first line", "game flags.talking true"),
    ("inside the condition's branch", "var cutStep 8"),
    ("while the camera pans", "game camera.mode pan"),
    ("while walking to the gangway", "actor you moving > 0"),
    ("during the pause", "var cutStep 20"),
    ("during the last line", "var cutStep 25"),
]


def snapshot(d) -> dict:
    st = d.game.state()
    actors = {a["symbol"]: (a["x"], a["y"], a["facing"], a["in_room"]) for a in st["actors"] if a.get("symbol")}
    cam = st["camera"]
    return {
        "room": st["room"],
        "actors": actors,
        "carried": sorted(i["name"] for i in st["inventory"] if i["ego"]),
        "objects": {o["symbol"]: o["state"] for o in st["objects"]},
        "waves": d.run("var waves")["value"],
        "boarded": d.run("bitvar boarded")["value"],
        "camera": (cam["x"], cam["mode"], cam.get("follows_symbol")),
        "cycles": {c["symbol"]: c["running"] for c in st["cycles"]},
        "sounds": sorted(s.get("symbol") or str(s["id"]) for s in st["sounds"]),
        "plank": d.game.command("pixel 300 120 room")["rgb"],
        "flags": {k: st["flags"][k] for k in ("idle", "userput", "cutscene", "talking")},
        "text": st["text"]["pixels"] if st.get("text") else 0,
    }


def play(d, skip_when: str | None) -> dict:
    d.run("load before")
    d.game.command("wait_idle 100")
    d.run("click_verb TalkTo")
    d.run("click_object captain")
    if skip_when:
        wait_until(Transcript(d.game), 3000, skip_when.split())
        d.run("key esc")
    d.game.command("wait_idle 3000")
    return snapshot(d)


problems = []
with drive(Session.load(Path(sys.argv[1]))) as d:
    whole = play(d, None)
    print("played through:", whole)
    for what, when in SKIPS:
        got = play(d, when)
        diff = {k: (whole[k], got[k]) for k in whole if whole[k] != got[k]}
        if diff:
            problems.append(f"skipped {what}: differs from playing it through: "
                            + "; ".join(f"{k}: through {a}, skipped {b}" for k, (a, b) in diff.items()))
for p in problems:
    print(p)
print("FAIL" if problems else f"ok: skipped at {len(SKIPS)} points, each as if played through")
sys.exit(1 if problems else 0)
