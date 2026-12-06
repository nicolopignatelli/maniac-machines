# SPDX-License-Identifier: GPL-3.0-or-later
"""A running game seen through the bridge, in the terms of its sources.

The bridge speaks numbers. `Game` lets the rest of the harness refer to
objects, actors, verbs, variables and rooms the way the scripts do: by the
symbol name of the sources (`door`, `introDone`, `Street`, see
maniac.symbols), by the name the player sees (`"the door"`), or by number.
It also labels the bridge's replies with symbol names.
"""

from __future__ import annotations

from .bridge import BridgeError
from .symbols import SymbolError, Symbols

# Lists in bridge replies, and the symbol type of their "id"/"number".
_LABELLED = {"objects": "object", "actors": "actor", "verbs": "verb", "inventory": "object"}


def _norm(name: str) -> str:
    name = name.lower().strip()
    return name[4:] if name.startswith("the ") else name


def _by_display_name(items: list[dict], ref: str, what: str) -> dict:
    """The item whose display name is `ref` (exactly, else as a unique substring)."""
    want = _norm(ref)
    for test in (lambda n: n == want, lambda n: want in n):
        hits = [i for i in items if i.get("name") and test(_norm(i["name"]))]
        if len(hits) == 1:
            return hits[0]
        if len(hits) > 1:
            names = ", ".join(f"{i['id']}:{i['name']}" for i in hits)
            raise BridgeError(f"{what} name {ref!r} is ambiguous: {names}")
    names = ", ".join(f"{i['id']}:{i.get('symbol') or i['name']}" for i in items) or "(none)"
    raise BridgeError(f"no {what} called {ref!r} here; {what}s: {names}")


class Game:
    def __init__(self, bridge, symbols: Symbols | None = None):
        self.b = bridge
        self.symbols = symbols or Symbols()

    # -- replies, labelled with symbol names ---------------------------------
    def label(self, reply: dict) -> dict:
        room = reply.get("room")
        room_name = self.symbols.room_name(room) if isinstance(room, int) else None
        if room_name:
            reply["room_name"] = room_name
        for key, kind in _LABELLED.items():
            for item in reply.get(key) or []:
                name = self.symbols.name(kind, item["id"], room_name)
                if name:
                    item["symbol"] = name
        # `pixel` replies name the actor, object or verb that drew the point.
        for key, kind in (("actor", "actor"), ("object", "object"), ("verb", "verb")):
            if isinstance(reply.get(key), int):
                name = self.symbols.name(kind, reply[key], room_name or self._current_room_name())
                if name:
                    reply[f"{key}_symbol"] = name
        if reply.get("tinted_by"):
            reply["tinted_by_symbols"] = [self.symbols.name("actor", a) or str(a) for a in reply["tinted_by"]]
        for actor in reply.get("actors") or []:
            box = actor.get("walkbox")
            name = self.symbols.name("box", box, room_name) if actor.get("in_room") and box else None
            if name:
                actor["walkbox_name"] = name
        for scr in reply.get("scripts") or []:
            kind = "local_script" if scr["number"] >= 200 else "script"
            name = self.symbols.name(kind, scr["number"], room_name)
            if name:
                scr["symbol"] = name
        return reply

    def state(self) -> dict:
        return self.label(self.b.state())

    def _current_room_name(self) -> str | None:
        """Only asked for replies that don't say which room they are about."""
        if not self.symbols:
            return None
        return self.symbols.room_name(self.b.state()["room"])

    def command(self, line: str) -> dict:
        return self.label(self.b.command(line))

    def room_name(self, state: dict | None = None) -> str | None:
        return (state or self.state()).get("room_name")

    # -- references -------------------------------------------------------------
    def _symbol(self, kinds, ref: str, room: str | None = None) -> int | None:
        try:
            hit = self.symbols.lookup(kinds, ref, room)
        except SymbolError as e:
            raise BridgeError(str(e)) from None
        return hit["id"] if hit else None

    def object_id(self, ref: str) -> int:
        """An object or actor of the current room: number, symbol or display name."""
        if ref.lstrip("-").isdigit():
            return int(ref)
        st = self.state()
        sym = self._symbol(("object", "actor"), ref, self.room_name(st))
        if sym is not None:
            return sym
        return _by_display_name(st["objects"], ref, "object")["id"]

    def find(self, kind: str, ref: str) -> dict:
        """The state of an actor, verb or object, by number, symbol or display name."""
        key = {"actor": "actors", "verb": "verbs", "object": "objects"}[kind]
        st = self.state()
        items = st[key]
        if ref.lstrip("-").isdigit():
            want = int(ref)
        else:
            kinds = ("object", "actor") if kind == "object" else kind
            want = self._symbol(kinds, ref, self.room_name(st))
        if want is not None:
            for i in items:
                if i["id"] == want:
                    return i
            raise BridgeError(f"{kind} {ref} is not {'active' if kind == 'actor' else 'here'}")
        return _by_display_name(items, ref, kind)

    def actor(self, ref: str) -> dict:
        """An actor's state, by number, symbol or display name."""
        return self.find("actor", ref)

    def verb_id(self, ref: str) -> int:
        """A verb: number, symbol or the text it shows."""
        if ref.lstrip("-").isdigit():
            return int(ref)
        sym = self._symbol("verb", ref)
        if sym is not None:
            return sym
        return _by_display_name(self.state()["verbs"], ref, "verb")["id"]

    def number(self, kinds, ref: str) -> int:
        """A variable, bit variable, room, script... given by number or symbol."""
        try:
            return self.symbols.id(kinds, ref)
        except SymbolError as e:
            raise BridgeError(str(e)) from None


def translate(g: Game, toks: list[str]) -> list[str]:
    """Turn the names in a bridge command's arguments into the numbers it takes."""
    if len(toks) < 2:
        return toks
    cmd, args = toks[0], toks[1:]
    if cmd in ("var", "setvar"):
        return [cmd, str(g.number(("var", "array"), args[0]))] + args[1:]
    if cmd in ("bitvar", "setbitvar"):
        return [cmd, str(g.number("bitvar", args[0]))] + args[1:]
    if cmd == "click_object":
        right = args[-1:] == ["right"]
        ref = " ".join(args[:-1] if right else args)
        return [cmd, str(g.object_id(ref))] + (["right"] if right else [])
    if cmd == "click_verb":
        return [cmd, str(g.verb_id(" ".join(args)))]
    return toks
