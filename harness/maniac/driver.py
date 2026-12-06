# SPDX-License-Identifier: GPL-3.0-or-later
"""Drive a running game session: connect to it and run bridge commands with
the harness's conveniences (names instead of numbers, upscaled screenshots).

The CLI (`maniac do`, `look`, `play`) and playtests both go through here:

    with drive(Session.load()) as d:
        d.run("click_object door")
        d.game.state()
"""

from __future__ import annotations

import shlex
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

from .bridge import Bridge, BridgeError
from .game import Game, declare_idle, translate
from .session import Session
from .symbols import Symbols

SHOT_SCALE = 3


def _upscale(raw: Path, out: Path, scale: int) -> None:
    from PIL import Image

    img = Image.open(raw)
    img.resize((img.width * scale, img.height * scale), Image.Resampling.NEAREST).save(out)


@dataclass
class Driver:
    session: Session
    bridge: Bridge
    game: Game
    scale: int = SHOT_SCALE

    def run(self, line: str) -> dict:
        """Execute one command line: names become numbers (maniac.game), and
        `screenshot [PATH]` also writes an upscaled copy; `choose TEXT`
        clicks the dialogue line (any visible verb) showing TEXT."""
        toks = shlex.split(line)
        if toks and toks[0] == "choose":
            return self.choose(" ".join(toks[1:]))
        toks = translate(self.game, toks)
        if toks and toks[0] == "screenshot":
            return self.screenshot(Path(toks[1]) if len(toks) > 1 else None)
        return self.game.command(shlex.join(toks))

    def choose(self, text: str) -> dict:
        shown = self.game.shown_verbs(text)
        if not shown:
            offered = [v["name"] for v in self.game.state()["verbs"] if v["mode"] == "visible" and v["name"]]
            raise BridgeError(f"no visible line {text!r}; on screen: {offered}")
        return self.game.command(f"click_verb {shown[0]['id']}")

    def screenshot(self, path: Path | None = None) -> dict:
        """PATH.png upscaled for viewing, PATH@1x.png at native resolution;
        without a path, the session's next runs/.../shots/NNNN."""
        base = path.with_suffix("") if path else self.session.next_shot()
        raw = base.parent / f"{base.name}@1x.png"
        reply = self.game.command(shlex.join(["screenshot", str(raw)]))
        out = base.with_suffix(".png")
        _upscale(raw, out, self.scale)
        reply["path"] = str(out)
        reply["raw_path"] = str(raw)
        return reply


@contextmanager
def drive(session: Session, scale: int = SHOT_SCALE) -> Iterator[Driver]:
    """Connect to a session's engine, naming things with its game's symbols."""
    with session.bridge() as b:
        game = Game(b, Symbols.load(session.game_dir))
        declare_idle(game)
        yield Driver(session, b, game, scale)
