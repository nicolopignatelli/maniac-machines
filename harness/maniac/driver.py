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

from . import saves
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
        `screenshot [PATH]` also writes an upscaled copy; `record start
        [PATH]` records to the session's runs/.../sounds/NNNN.wav without a
        path; `choose TEXT`
        clicks the dialogue line (any visible verb) showing TEXT; `save NAME`
        and `load NAME` name saves instead of numbering their slots."""
        toks = shlex.split(line)
        if toks and toks[0] == "choose":
            return self.choose(" ".join(toks[1:]))
        if toks and toks[0] in ("save", "load"):
            return self.save_or_load(toks[0], " ".join(toks[1:]))
        toks = translate(self.game, toks)
        if toks and toks[0] == "screenshot":
            return self.screenshot(Path(toks[1]) if len(toks) > 1 else None)
        if toks[:2] == ["record", "start"]:
            # The engine resolves a relative path from its own directory.
            path = Path(toks[2]).resolve() if len(toks) > 2 else self.session.next_recording()
            return self.game.command(shlex.join(["record", "start", str(path)]))
        return self.game.command(shlex.join(toks))

    def choose(self, text: str) -> dict:
        shown = self.game.shown_verbs(text)
        if not shown:
            offered = [v["name"] for v in self.game.state()["verbs"] if v["mode"] == "visible" and v["name"]]
            raise BridgeError(f"no visible line {text!r}; on screen: {offered}")
        return self.game.command(f"click_verb {shown[0]['id']}")

    @property
    def saves_dir(self) -> Path:
        return Path(self.session.saves_dir) if self.session.saves_dir \
            else saves.saves_dir(Path(self.session.game_dir))

    def save_or_load(self, what: str, name: str) -> dict:
        """Save under a name (replacing a save of that name), or load the save
        of that name, in this build's saves (maniac.saves)."""
        try:
            if what == "save":
                slot = saves.slot_for(self.saves_dir, name)
                reply = self.game.command(shlex.join(["save", str(slot), name]))
            else:
                found = saves.find(self.saves_dir, name)
                if found is None:
                    older = saves.in_other_builds(Path(self.session.game_dir), name)
                    known = [s.name for s in saves.list_saves(self.saves_dir)]
                    raise BridgeError(f"no save {name!r} for this build of the game; saves: {known or 'none'}"
                                      + (" (one from an earlier build exists, but this build can't load it)"
                                         if older else ""))
                reply = self.game.command(f"load {found.slot}")
        except saves.SaveError as e:
            raise BridgeError(str(e)) from None
        reply["name"] = name
        return reply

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
