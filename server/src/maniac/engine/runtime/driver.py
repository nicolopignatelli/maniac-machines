# SPDX-License-Identifier: GPL-3.0-or-later
"""Drive a running game session: connect to it and run bridge commands with
the server's conveniences (names instead of numbers, upscaled screenshots).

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

from ..build import lines
from ..build.symbols import Symbols
from . import saves
from .bridge import Bridge, BridgeError, quote
from .game import Game, translate
from .session import Session

SHOT_SCALE = 3
# choose scrolls the dialogue lines, and click_object the inventory, at most
# this many times each way.
SCROLL_LIMIT = 64
# approach clicks this far in from the screen's edge (and up to EDGE_SEARCH
# further in, past anything clickable there). A walk there scrolls the room
# about half a screen, so it gives up after two walks per screen of room width
# and a few more.
EDGE = 8
EDGE_SEARCH = 64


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
        """Execute one command line: names become numbers (maniac.engine.runtime.game), and
        `screenshot [PATH]` also writes an upscaled copy; `record start
        [PATH]` records to the session's runs/.../sounds/NNNN.wav without a
        path; `click_object ITEM` scrolls the inventory to a carried item
        when no slot shows it (see show_item); `choose TEXT` clicks the
        dialogue line (any visible verb) showing TEXT; `save NAME` and
        `load NAME` name saves instead of numbering their slots;
        `approach THING` walks toward something off screen (see approach)."""
        toks = shlex.split(line)
        if toks and toks[0] == "choose":
            return self.choose(" ".join(toks[1:]))
        if toks and toks[0] == "approach":
            if len(toks) < 2:
                raise BridgeError("usage: approach OBJECT_OR_ACTOR")
            return self.approach(" ".join(toks[1:]))
        if toks and toks[0] in ("save", "load"):
            return self.save_or_load(toks[0], " ".join(toks[1:]))
        toks = translate(self.game, toks)
        if toks and toks[0] == "click_object" and len(toks) > 1 and toks[1].isdigit():
            try:
                return self.game.command(shlex.join(toks))
            except BridgeError:
                # A carried item scrolled out of the inventory's slots: scroll to it.
                if not self.show_item(int(toks[1])):
                    raise
            return self.game.command(shlex.join(toks))
        if toks and toks[0] == "screenshot":
            return self.screenshot(Path(toks[1]) if len(toks) > 1 else None)
        if toks[:2] == ["record", "start"]:
            # The engine resolves a relative path from its own directory.
            path = Path(toks[2]).resolve() if len(toks) > 2 else self.session.next_recording()
            return self.game.command(shlex.join(["record", "start", str(path)]))
        return self.game.command(shlex.join(toks))

    def choose(self, text: str) -> dict:
        """Click the dialogue line showing `text`; when it isn't among the
        lines shown, scroll them first (see scroll_to_line)."""
        shown = self.game.shown_verbs(text) or self.scroll_to_line(text)
        if not shown:
            offered = [v["name"] for v in self.game.state()["verbs"] if v["mode"] == "visible" and v["name"]]
            raise BridgeError(f"no visible line {text!r}; on screen: {offered}")
        return self.game.command(f"click_verb {shown[0]['id']}")

    def scroll_to_line(self, text: str) -> list[dict]:
        """Scroll the dialogue lines with the interface's arrows
        (ChoiceUp, ChoiceDown) as a player would, a click at a time, back
        to the first line, then on until one shows `text`. -> the verbs
        showing it, [] when none does (or the game has no such arrows)."""
        try:
            arrows = [self.game.verb_id("ChoiceUp"), self.game.verb_id("ChoiceDown")]
        except BridgeError:
            return []
        for arrow in arrows:
            for _ in range(SCROLL_LIMIT):
                if self.game.find("verb", str(arrow))["mode"] != "visible":
                    break
                self.game.command(f"click_verb {arrow}")
                self.game.command("wait_idle 100")
                shown = self.game.shown_verbs(text)
                if shown:
                    return shown
        return []

    def show_item(self, obj: int) -> bool:
        """Scroll the inventory with the interface's arrows (InvUp,
        InvDown) as a player would, a click at a time, until a slot shows
        the carried item `obj`. -> whether one does."""
        def shown() -> bool:
            return any(v["image"] and v["object"] == obj and v["mode"] == "visible"
                       for v in self.game.state()["verbs"])
        if not any(i["id"] == obj and i["ego"] for i in self.game.state()["inventory"]):
            return False
        try:
            arrows = [self.game.verb_id("InvUp"), self.game.verb_id("InvDown")]
        except BridgeError:
            return False
        for arrow in arrows:
            for _ in range(SCROLL_LIMIT):
                if shown():
                    return True
                if self.game.find("verb", str(arrow))["mode"] != "visible":
                    break
                self.game.command(f"click_verb {arrow}")
                self.game.command("wait_idle 100")
        return shown()

    def approach(self, ref: str) -> dict:
        """Walk the player toward an object or actor of the room until it is
        on screen, the way a player does in a room wider than the screen:
        click the room near the screen's edge on its side, at the player's
        height, and wait until the game is idle (the camera at rest), as
        often as it takes. Clicking the floor drops a half-built sentence."""
        target = self.game.object_id(ref)
        st = self.game.state()
        limit = 2 * st["screen"]["room_w"] // st["screen"]["w"] + 4
        for walks in range(limit + 1):
            if walks:
                st = self.game.state()
            thing = room_thing(st, target)
            if thing is None:
                raise BridgeError(f"{ref} is not in the current room")
            scr = st["screen"]
            if thing["on_screen"]:
                return {"ok": True, "walks": walks, "scroll_x": scr["scroll_x"]}
            if walks == limit:
                break
            if st["ego"] is None:
                raise BridgeError(f"{ref} is off screen and there is no player to walk toward it")
            x, y = edge_click(st, thing_x(thing) < scr["scroll_x"])
            self.game.command(f"click {x} {y}")
            if not self.game.command("wait_idle 1000").get("idle"):
                raise BridgeError(f"walking toward {ref}: the game didn't wait for the player again "
                                  "within 1000 frames")
            after = self.game.state()["screen"]["scroll_x"]
            if after == scr["scroll_x"]:
                cam = st["camera"]
                raise BridgeError(f"walking toward {ref} doesn't scroll the room (scroll_x={after}, camera "
                                  f"{cam['mode']} at x={cam['x']}, player at x={st['ego']['x']}); is the way "
                                  "blocked, or does the camera not follow the player?")
        raise BridgeError(f"{ref} is still off screen after {limit} walks")

    @property
    def saves_dir(self) -> Path:
        return Path(self.session.saves_dir) if self.session.saves_dir \
            else saves.saves_dir(Path(self.session.game_dir))

    def save_or_load(self, what: str, name: str) -> dict:
        """Save under a name (replacing a save of that name), or load the save
        of that name, in this build's saves (maniac.engine.runtime.saves)."""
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

    def screenshot(self, path: Path | None = None, cursor: bool = False) -> dict:
        """PATH.png upscaled for viewing, PATH@1x.png at native resolution;
        without a path, the session's next runs/.../shots/NNNN. With `cursor`,
        the mouse pointer is drawn on it, when the game shows it."""
        base = path.with_suffix("") if path else self.session.next_shot()
        raw = base.parent / f"{base.name}@1x.png"
        reply = self.game.command(f"screenshot {quote(str(raw))}" + (" cursor" if cursor else ""))
        out = base.with_suffix(".png")
        _upscale(raw, out, self.scale)
        reply["path"] = str(out)
        reply["raw_path"] = str(raw)
        return reply


def room_thing(state: dict, number: int) -> dict | None:
    """The state of an object or actor of the current room, by number."""
    for o in state["objects"]:
        if o["id"] == number:
            return o
    for a in state["actors"]:
        if a["id"] == number and a["in_room"]:
            return a
    return None


def thing_x(thing: dict) -> int:
    """Where click_object clicks a room thing, across (room coordinates)."""
    return thing["x"] + thing["w"] // 2 if "w" in thing else thing["x"]


def edge_click(state: dict, left: bool) -> tuple[int, int]:
    """A screen point near the left or right edge of the room view, at the
    player's height, with nothing clickable under it: clicking an exit
    there would leave the room."""
    scr = state["screen"]
    y = state["ego"]["y"] + scr["main_top"]
    rects = [o["screen"] for o in state["objects"]]
    rects += [a["drawn"]["rect"] for a in state["actors"] if a["in_room"] and a["id"] != state["ego"]["id"]]
    for inset in range(EDGE, EDGE + EDGE_SEARCH + 1, 4):
        x = inset if left else scr["w"] - 1 - inset
        if not any(rx <= x < rx + rw and ry <= y < ry + rh for rx, ry, rw, rh in rects):
            return x, y
    raise BridgeError(f"no free spot to click near the {'left' if left else 'right'} edge at y={y}")


@contextmanager
def drive(session: Session, scale: int = SHOT_SCALE) -> Iterator[Driver]:
    """Connect to a session's engine, naming things with its game's symbols."""
    with session.bridge() as b:
        game = Game(b, Symbols.load(session.game_dir), lines.load(session.game_dir))
        yield Driver(session, b, game, scale)
