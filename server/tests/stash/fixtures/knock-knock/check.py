# SPDX-License-Identifier: GPL-3.0-or-later
"""Run by tools/test after the playtest: the knock sounds the same on every
run. Two new sessions knock on the door, recording what is heard; the two
recordings are the same samples, as long as the frames they cover."""

import sys
import tempfile
import wave
from pathlib import Path

from maniac.engine.runtime.driver import drive
from maniac.engine.runtime.session import Session, start, stop

game_dir = Path(Session.load(Path(sys.argv[1])).game_dir)
problems = []


def knock(wav: Path) -> int:
    """Record from the click on the door until the line after the knock; the frames it took."""
    s = start(game_dir, Path(sys.argv[1]).parent)
    try:
        return record_knock(s, wav)
    finally:
        stop(s, quiet=True)


def record_knock(s: Session, wav: Path) -> int:
    with drive(s) as d:
        d.game.command("wait_idle 3000")
        first = d.run(f"record start {wav}")["frame"]
        d.run("click_verb Use")
        d.run("click_object door")
        for _ in range(600):
            d.game.command("step")
            if any(e["type"] == "talk" and e["text"] == "Knock knock." for e in d.game.command("events")["events"]):
                break
        else:
            problems.append("no 'Knock knock.' within 600 frames")
        reply = d.run("record stop")
        return reply["frame"] - first


with tempfile.TemporaryDirectory() as tmp:
    a, b = Path(tmp) / "a.wav", Path(tmp) / "b.wav"
    frames_a, frames_b = knock(a), knock(b)
    with wave.open(str(a)) as f:
        rate, channels, width, n = f.getframerate(), f.getnchannels(), f.getsampwidth(), f.getnframes()
        samples = f.readframes(n)
    if (channels, width) != (2, 2):
        problems.append(f"expected 16-bit stereo, got {channels} channels of {width * 8} bits")
    if frames_a != frames_b:
        problems.append(f"the runs took {frames_a} and {frames_b} frames")
    # 30 frames a second (VAR_TIMER_NEXT 2): the recording is as long as the frames.
    if n != frames_a * rate // 30:
        problems.append(f"{n} samples for {frames_a} frames at {rate} Hz")
    if not any(samples):
        problems.append("the recording is silent")
    if a.read_bytes() != b.read_bytes():
        problems.append("the two recordings differ")
for p in problems:
    print(p)
print("FAIL" if problems else f"ok: two runs knock alike ({frames_a} frames, {n} samples)")
sys.exit(1 if problems else 0)
