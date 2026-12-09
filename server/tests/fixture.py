# SPDX-License-Identifier: GPL-3.0-or-later
"""One fixture from start to end, in a process of its own (tests/run.py starts
one per fixture, so every fixture's story and assets load afresh):

  fixture.py FIXTURE_DIR OUT_DIR

Builds the fixture into OUT_DIR: an engine game (ScummC, resources, and an
assets.py that writes more of them) by the engine alone; a game with a
story.py by the stash's compiler (maniac.stash.compile). Then starts it,
replays its playtest.txt and runs its check.py on the same session, with the
session's run directory as argument. For a story, it then starts the game
afresh and plays the solver's moves, one of each kind, comparing the engine
with the solver's model (maniac.stash.replay). Sessions run in
OUT_DIR/../runs. Prints what failed; exits 1 if anything did.
"""

from __future__ import annotations

import io
import os
import subprocess
import sys
from collections.abc import Callable
from contextlib import redirect_stdout
from pathlib import Path

from maniac.engine.build import pipeline
from maniac.engine.build.pipeline import BuildError
from maniac.engine.runtime.bridge import BridgeError
from maniac.engine.runtime.driver import drive
from maniac.engine.runtime.playtest import play
from maniac.engine.runtime.session import Session, start, stop
from maniac.stash import solve, story
from maniac.stash.compile import compile_game
from maniac.stash.replay import Replay
from maniac.toolchain import SRC


def fail(what: str, detail: str = "") -> bool:
    print(f"  FAIL {what}")
    for line in detail.rstrip().splitlines():
        print(f"    {line}")
    return False


def built(fixture: Path, out: Path) -> bool:
    try:
        if (fixture / "story.py").is_file():
            compile_game(fixture, out)
            return True
        pipeline.prepare(fixture, out)
        if (fixture / "assets.py").is_file():
            proc = subprocess.run([sys.executable, "-s", str(fixture / "assets.py"), str(out)], cwd=fixture,
                                  env=dict(os.environ, PYTHONPATH=str(SRC)), capture_output=True, text=True)
            if proc.returncode:
                return fail("assets.py", proc.stdout + proc.stderr)
        pipeline.build(fixture, out)
    except (BuildError, story.StoryError) as e:
        return fail("build", str(e))
    return True


def in_session(out: Path, what: str, steps: Callable[[Session], bool]) -> bool:
    """Start the built game, run `steps` on it, stop it."""
    try:
        s = start(out, out.parent / "runs")
    except (SystemExit, BridgeError) as e:
        return fail(f"start ({what})", str(e))
    try:
        ok = steps(s)
    except BridgeError as e:
        ok = fail(what, f"{type(e).__name__}: {e}")
    finally:
        stop(s, quiet=True)
    return memory_ok(s) and ok


def memory_ok(s: Session) -> bool:
    """False, with the report, when the AddressSanitizer engine found a memory error."""
    log = s.run / "engine.log"
    text = log.read_text(errors="replace") if log.is_file() else ""
    i = text.find("ERROR: AddressSanitizer")
    if os.environ.get("MANIAC_ENGINE") and i >= 0:
        return fail("the engine made a memory error (AddressSanitizer):", "\n".join(text[i:i + 3000].splitlines()[:40]))
    return True


def played(fixture: Path, s: Session) -> bool:
    """The playtest, then check.py, which may check more than a playtest can."""
    transcript = io.StringIO()
    with drive(s) as d, redirect_stdout(transcript):
        rc = play(d, fixture / "playtest.txt")
    if rc:
        return fail("playtest", transcript.getvalue())
    check = fixture / "check.py"
    if check.is_file():  # test code: may use the server's internals
        proc = subprocess.run([sys.executable, "-s", str(check), str(s.run)], capture_output=True, text=True)
        if proc.returncode:
            return fail("check.py", proc.stdout + proc.stderr)
    return True


def solved(fixture: Path, s: Session) -> bool:
    """The solver's walkthrough and dead ends, and its moves played in the engine."""
    model = solve.Model(story.load(fixture / "story.py"))
    if model.errors:
        return fail("solve", "\n".join(f"error: {e}" for e in model.errors))
    sol = solve.solve(model)
    if sol.errors():
        return fail("solve", sol.report())
    log = io.StringIO()
    with drive(s) as d, redirect_stdout(log):
        rc = Replay(d, sol).run()
    return rc == 0 or fail("solve --check", log.getvalue())


def run(fixture: Path, out: Path) -> bool:
    if not built(fixture, out):
        return False
    ok = in_session(out, "playtest", lambda s: played(fixture, s))
    if ok and (fixture / "story.py").is_file():
        ok = in_session(out, "solve --check", lambda s: solved(fixture, s))
    return ok


if __name__ == "__main__":
    sys.exit(0 if run(Path(sys.argv[1]), Path(sys.argv[2])) else 1)
