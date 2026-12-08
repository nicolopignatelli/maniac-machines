# SPDX-License-Identifier: GPL-3.0-or-later
"""One fixture from start to end, in a process of its own (tests/run.py starts
one per fixture, so every fixture's story and assets load afresh):

  fixture.py FIXTURE_DIR OUT_DIR

Builds the fixture into OUT_DIR, starts it and replays its playtest.txt, then
its check.py on the same session. For a story, it then starts the game afresh
and plays the solver's moves, one of each kind, comparing the engine with the
solver's model (maniac.check.replay). Prints what failed; exits 1 if anything
did.
"""

from __future__ import annotations

import io
import os
import subprocess
import sys
from collections.abc import Callable
from contextlib import redirect_stdout
from pathlib import Path

from maniac.build import solve
from maniac.build.pipeline import BuildError, build
from maniac.check.replay import Replay
from maniac.runtime.bridge import BridgeError
from maniac.runtime.driver import drive
from maniac.runtime.playtest import play
from maniac.runtime.session import RUNS, Session, start, stop_current
from maniac.sdk import story


def fail(what: str, detail: str = "") -> bool:
    print(f"  FAIL {what}")
    for line in detail.rstrip().splitlines():
        print(f"    {line}")
    return False


def built(fixture: Path, out: Path) -> bool:
    build_sh = fixture / "build.sh"
    if build_sh.is_file():  # games whose sources live elsewhere
        proc = subprocess.run(["bash", str(build_sh), str(out)], capture_output=True, text=True)
        return proc.returncode == 0 or fail("build.sh", proc.stdout + proc.stderr)
    try:
        build(fixture, out)
    except (BuildError, story.StoryError) as e:
        return fail("build", str(e))
    return True


def in_session(out: Path, what: str, steps: Callable[[], bool]) -> bool:
    """Start the built game, run `steps` on it, stop it."""
    try:
        start(out)
    except (SystemExit, BridgeError) as e:
        return fail(f"start ({what})", str(e))
    try:
        ok = steps()
    except BridgeError as e:
        ok = fail(what, f"{type(e).__name__}: {e}")
    finally:
        stop_current(quiet=True)
    return memory_ok() and ok


def memory_ok() -> bool:
    """False, with the report, when the AddressSanitizer engine found a memory error."""
    log = RUNS / "current" / "engine.log"
    text = log.read_text(errors="replace") if log.is_file() else ""
    i = text.find("ERROR: AddressSanitizer")
    if os.environ.get("MANIAC_ENGINE") and i >= 0:
        return fail("the engine made a memory error (AddressSanitizer):", "\n".join(text[i:i + 3000].splitlines()[:40]))
    return True


def played(fixture: Path) -> bool:
    """The playtest, then check.py, which may check more than a playtest can."""
    transcript = io.StringIO()
    with drive(Session.load()) as d, redirect_stdout(transcript):
        rc = play(d, fixture / "playtest.txt")
    if rc:
        return fail("playtest", transcript.getvalue())
    check = fixture / "check.py"
    if check.is_file():  # test code: may use the server's internals
        proc = subprocess.run([sys.executable, "-s", str(check)], capture_output=True, text=True)
        if proc.returncode:
            return fail("check.py", proc.stdout + proc.stderr)
    return True


def solved(fixture: Path) -> bool:
    """The solver's walkthrough and dead ends, and its moves played in the engine."""
    model = solve.Model(story.load(fixture / "story.py"))
    if model.errors:
        return fail("solve", "\n".join(f"error: {e}" for e in model.errors))
    sol = solve.solve(model)
    if sol.errors():
        return fail("solve", sol.report())
    log = io.StringIO()
    with drive(Session.load()) as d, redirect_stdout(log):
        rc = Replay(d, sol).run()
    return rc == 0 or fail("solve --check", log.getvalue())


def run(fixture: Path, out: Path) -> bool:
    if not built(fixture, out):
        return False
    ok = in_session(out, "playtest", lambda: played(fixture))
    if ok and (fixture / "story.py").is_file():
        ok = in_session(out, "solve --check", lambda: solved(fixture))
    return ok


if __name__ == "__main__":
    sys.exit(0 if run(Path(sys.argv[1]), Path(sys.argv[2])) else 1)
