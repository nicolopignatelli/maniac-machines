# SPDX-License-Identifier: GPL-3.0-or-later
"""The capture types, each an aspect's: what a bench's `capture TYPE ...`
command keeps of the running game, as an entry of its record and the files
the entry names. A bench may use the types of its own aspect only (TYPES):
each aspect's captures are what that aspect is judged by.

interface
    `capture state NAME`: the frame as the player sees it (NAME's picture,
    320x200, one pixel a pixel, the mouse pointer on it when the game shows
    it), where the pointer is (`pointer`: x, y; null when it isn't shown),
    how the screen is shared (`screen`: the room view's top and height) and
    every verb slot shown, visible or dimmed (`slots`: as the agent bridge
    reports them, see `maniac do help`: symbol, id, slot, name, mode, rect,
    image, object, pointed, highlighted, clipped, color, hicolor, dimcolor,
    bkcolor, charset, center). NAME is the state's name, as the director
    will read it. A slot whose text the screen's edge cuts fails the
    capture, once it is kept.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from ..engine.runtime.bridge import quote
from ..engine.runtime.driver import Driver
from ..engine.runtime.playtest import ExpectationFailed

__all__ = ["TYPES", "Capturing", "SLOT_FIELDS"]

SLOT_FIELDS = ("symbol", "id", "slot", "name", "mode", "rect", "image", "object", "pointed", "highlighted",
               "clipped", "color", "hicolor", "dimcolor", "bkcolor", "charset", "center")


@dataclass
class Capturing:
    """What a bench's run has captured so far: the `entries` of its record, and
    the folder (`out`) their files go to, while `driver` runs the game."""
    driver: Driver
    out: Path
    aspect: str
    entries: list[dict] = field(default_factory=list)

    def command(self, args: list[str]) -> str:
        """Run `capture TYPE ...`: `args` are the words after `capture`.
        Returns what to print; raises ExpectationFailed."""
        types = TYPES.get(self.aspect, {})
        if not args or args[0] not in types:
            have = ", ".join(f"capture {t}" for t in types) or "none"
            raise ExpectationFailed(f"a bench of {self.aspect} captures with: {have}")
        return types[args[0]](self, args[1:])

    def file(self, kind: str, name: str, suffix: str) -> Path:
        """A new file for an entry: `kind` and `name` make its name (a slug),
        with `suffix`."""
        slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "unnamed"
        path = self.out / f"{kind}-{slug}{suffix}"
        if path.exists():
            raise ExpectationFailed(f"a {kind} named like {name!r} is captured already: name each once")
        return path


def _state(c: Capturing, args: list[str]) -> str:
    if len(args) != 1 or not args[0].strip():
        raise ExpectationFailed('usage: capture state NAME (quote a name of several words: "Full inventory")')
    name = args[0]
    if any(e["type"] == "state" and e["name"] == name for e in c.entries):
        raise ExpectationFailed(f"the state {name!r} is captured already: name each once")
    picture = c.file("state", name, ".png")
    c.driver.game.command(f"screenshot {quote(str(picture))} cursor")
    st = c.driver.game.state()
    screen = {k: st["screen"][k] for k in ("w", "h", "main_top", "main_h")}
    pointer = {k: st["mouse"][k] for k in ("x", "y")} if st["flags"]["cursor"] > 0 else None
    slots = [{k: v.get(k) for k in SLOT_FIELDS} for v in st.get("verbs", []) if v.get("mode") != "hidden"]
    c.entries.append({"type": "state", "name": name, "image": picture.name, "pointer": pointer, "screen": screen,
                      "slots": slots})
    cut = [s["symbol"] or str(s["id"]) for s in slots if s["clipped"]]
    if cut:
        raise ExpectationFailed(f"state {name!r}: the screen's edge cuts the text of {', '.join(cut)}")
    return f"state {name!r}: {len(slots)} slot(s) shown"


# The capture types of each aspect, by the word after `capture`.
TYPES: dict[str, dict[str, Callable[[Capturing, list[str]], str]]] = {
    "interface": {"state": _state},
}
