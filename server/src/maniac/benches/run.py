# SPDX-License-Identifier: GPL-3.0-or-later
"""Run a bench: build it with the engine, start it in a stepped session (so a
run plays the same frames every time), play its script with the capture
commands of its aspect (maniac.benches.captures), and keep its captures and
record (maniac.benches.records). A run replaces the bench's last captures
only once it is over, so what is there is always one whole run; a bench that
fails to build or whose script fails has a record saying why.

    python -m maniac.benches.run NAME PROJECT_DIR

runs the bench NAME of the project in PROJECT_DIR and prints its record as
JSON: how the Studio's server runs a bench, in a process of its own.
"""

from __future__ import annotations

import fcntl
import io
import json
import shutil
import sys
import time
from contextlib import redirect_stdout
from pathlib import Path

from ..engine.build import pipeline
from ..engine.build.pipeline import BuildError
from ..engine.runtime.bridge import BridgeError
from ..engine.runtime.driver import drive
from ..engine.runtime.playtest import play
from ..engine.runtime.session import start, stop
from .captures import Capturing
from .records import BUILD, RECORD, SCRIPT, Bench, inputs, sdk_digest

__all__ = ["run", "LOG"]

LOG = "run.log"     # what the run printed: the build's steps and the script's lines


def run(bench: Bench) -> dict:
    """Build and run `bench`, replacing its captures; its new record. Only one
    run at a time per project: another waits for it."""
    lock_dir = bench.project / BUILD
    lock_dir.mkdir(parents=True, exist_ok=True)
    with open(lock_dir / ".lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        return _run(bench)


def _run(bench: Bench) -> dict:
    staging = bench.out.with_name(bench.out.name + ".next")
    shutil.rmtree(staging, ignore_errors=True)
    staging.mkdir(parents=True)
    game = staging / "game"
    record = {"bench": bench.name, "aspect": bench.aspect, "subject": bench.subject,
              "taken": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "inputs": inputs(bench),
              "sdk": sdk_digest(), "problem": None, "captures": []}
    log = io.StringIO()
    try:
        pipeline.prepare(bench.folder, game)
        pipeline.run_assets(bench.folder, game)
        res = pipeline.build(bench.folder, game)
        log.write("built: " + ", ".join(res.steps) + "\n")
        for w in res.warnings:
            log.write(f"warning: {w}\n")
    except BuildError as e:
        record["problem"] = f"the bench doesn't build: {e}"
    if record["problem"] is None:
        record["problem"] = _play(bench, game, staging, record, log)
    (staging / LOG).write_text(log.getvalue())
    (staging / RECORD).write_text(json.dumps(record, indent=1) + "\n")
    shutil.rmtree(bench.out, ignore_errors=True)
    staging.rename(bench.out)
    return record


def _play(bench: Bench, game: Path, staging: Path, record: dict, log: io.StringIO) -> str | None:
    """Play the bench's script on the built game, capturing; the problem, if any."""
    try:
        s = start(game, staging / "runs")
    except (SystemExit, BridgeError) as e:
        return f"the bench's game doesn't start: {e}"
    try:
        with drive(s) as d:
            capturing = Capturing(d, staging, bench.aspect)
            with redirect_stdout(log):
                rc = play(d, bench.folder / SCRIPT, commands={"capture": capturing.command})
            record["captures"] = capturing.entries
    except BridgeError as e:
        return f"the bench's game stopped answering: {e}"
    finally:
        stop(s, quiet=True)
    if rc == 2:
        return "the engine crashed while playing the bench's script (see run.log)"
    if rc:
        failed = [ln.strip() for ln in log.getvalue().splitlines() if ": FAIL " in ln or ": ERROR " in ln]
        return "the bench's script failed: " + ("; ".join(failed[:3]) or "see run.log")
    return None


if __name__ == "__main__":
    print(json.dumps(run(Bench(Path(sys.argv[2]).resolve(), sys.argv[1]))))
