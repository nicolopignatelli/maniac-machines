# SPDX-License-Identifier: GPL-3.0-or-later
"""Run by tools/test after the playtest: its save outlives the session. A new
session of the same build loads it by name and is back at the start."""

import sys
from pathlib import Path

from maniac.runtime import saves
from maniac.runtime.driver import drive
from maniac.runtime.playtest import ExpectationFailed, check_expect
from maniac.runtime.session import Session, start

game_dir = Path(Session.load().game_dir)
problems = []
names = [s.name for s in saves.list_saves(saves.saves_dir(game_dir))]
if "start" not in names:
    problems.append(f"no save 'start' in {saves.saves_dir(game_dir)}: {names}")

s = start(game_dir)  # stops the playtest's session first
with drive(s) as d:
    d.game.command("wait_idle 300")
    d.run("load start")
    d.game.command("wait_idle 100")
    for expectation in (["room", "Shed"], ["has", "note"], ["lacks", "can"]):
        try:
            check_expect(d.game, expectation, [], [])
        except ExpectationFailed as e:
            problems.append(f"after loading in a new session: {e}")
for p in problems:
    print(p)
print("FAIL" if problems else "ok: a new session loads the playtest's save")
sys.exit(1 if problems else 0)
