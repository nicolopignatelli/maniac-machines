# SPDX-License-Identifier: GPL-3.0-or-later
"""A running game seen through the bridge, in the terms of its sources.

The bridge speaks numbers. `Game` lets the rest of the server refer to
objects, actors, verbs, variables and rooms the way the scripts do: by the
symbol name of the sources (`door`, `introDone`, `Street`, see
maniac.base.symbols), by the name the player sees (`"the door"`), or by number.
It also labels the bridge's replies with symbol names, and voices with the
story's lines (the build's lines.json, see maniac.base.lines).
"""

from __future__ import annotations

from ..base.symbols import SymbolError, Symbols
from .bridge import BridgeError

# Lists in bridge replies, and the symbol type of their "id"/"number".
_LABELLED = {"objects": "object", "actors": "actor", "verbs": "verb", "inventory": "object",
             "sounds": "sound"}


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
    def __init__(self, bridge, symbols: Symbols | None = None, lines: list[dict] | None = None):
        self.b = bridge
        self.symbols = symbols or Symbols()
        self.lines = {ln["id"]: ln for ln in lines or []}
        self._commands: dict[str, dict] | None = None

    def voice_line(self, number: int) -> dict | None:
        """The line a voice (its number: where it starts in the SOU file) speaks."""
        name = self.symbols.name("voice", number)
        if not name or not name.startswith("voice_"):
            return None
        return self.lines.get(name[len("voice_"):]) or {"id": name[len("voice_"):]}

    def _label_voice(self, item: dict, actor: bool) -> None:
        line = self.voice_line(item["voice"])
        if line:
            item["line"] = line["id"]
            item.setdefault("text", line.get("text"))
            if line.get("source"):
                item["source"] = line["source"]
        if actor and item.get("actor", -1) > 0:
            name = self.symbols.name("actor", item["actor"])
            if name:
                item["actor_symbol"] = name

    def commands(self) -> dict[str, dict]:
        """The bridge's commands by name, as its `help` describes them."""
        if self._commands is None:
            self._commands = {c["name"]: c for c in self.b.command("help")["commands"]}
        return self._commands

    # -- replies, labelled with symbol names ---------------------------------
    def label(self, reply: dict) -> dict:
        room = reply.get("room")
        room_name = self.symbols.room_name(room) if isinstance(room, int) else None
        if room_name:
            reply["room_name"] = room_name
        def items(key: str) -> list[dict]:
            # Lists of things; a `region` reply's actors and objects are
            # pixel counts keyed by number instead.
            value = reply.get(key)
            return value if isinstance(value, list) else []

        for key, kind in _LABELLED.items():
            for item in items(key):
                name = self.symbols.name(kind, item["id"], room_name)
                if name:
                    item["symbol"] = name
                # Classes by their symbol (ClassUntouchable), else their number.
                if "classes" in item:
                    item["class_names"] = [self.symbols.name("class", c) or str(c) for c in item["classes"]]
        for obj in items("objects"):
            state = self.symbols.state_name(obj["id"], obj.get("state", -1))
            if state:
                obj["state_name"] = state
        # `pixel` replies name the actor, object or verb that drew the point.
        for key, kind in (("actor", "actor"), ("object", "object"), ("verb", "verb")):
            if isinstance(reply.get(key), int):
                name = self.symbols.name(kind, reply[key], room_name or self._current_room_name())
                if name:
                    reply[f"{key}_symbol"] = name
        # The actor the camera follows.
        cam = reply.get("camera")
        if isinstance(cam, dict) and cam.get("follows"):
            name = self.symbols.name("actor", cam["follows"])
            if name:
                cam["follows_symbol"] = name
        if reply.get("tinted_by"):
            reply["tinted_by_symbols"] = [self.symbols.name("actor", a) or str(a) for a in reply["tinted_by"]]
        for actor in items("actors"):
            box = actor.get("walkbox")
            name = self.symbols.name("box", box, room_name) if actor.get("in_room") and box else None
            if name:
                actor["walkbox_name"] = name
        # The voice playing, and voice and talk events: their line.
        if isinstance(reply.get("voice"), dict):
            self._label_voice(reply["voice"], actor=True)
        for e in reply.get("events") or []:
            if isinstance(e, dict) and isinstance(e.get("voice"), int) and e["voice"] >= 0:
                self._label_voice(e, actor=e.get("type") == "voice")
        # The room's colour cycles, by the names its scene gave them.
        for cyc in items("cycles"):
            name = self.symbols.name("cycle", cyc["number"], room_name or self._current_room_name())
            if name:
                cyc["symbol"] = name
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
        """An object or actor of the current room: number, symbol or display name.

        When several objects share the symbol (an item lying in a room and
        the same item in the inventory), the one the player can reach wins:
        a touchable object in the room, else one the player carries."""
        if ref.lstrip("-").isdigit():
            return int(ref)
        st = self.state()
        hits = self.symbols.every(("object", "actor"), ref)
        if len(hits) > 1:
            ids = {h["id"] for h in hits}
            reachable = [o["id"] for o in st["objects"] if o["id"] in ids and not o["untouchable"]]
            reachable += [i["id"] for i in st["inventory"] if i["id"] in ids and i["ego"]]
            if reachable:
                return reachable[0]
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

    def cycle(self, ref: str) -> dict:
        """A colour cycle of the current room, by number or symbol (its name in the scene)."""
        cycles = self.state()["cycles"]
        for c in cycles:
            if str(c["number"]) == ref or c.get("symbol") == ref:
                return c
        names = ", ".join(f"{c['number']}:{c.get('symbol', '?')}" for c in cycles) or "(none)"
        raise BridgeError(f"no colour cycle {ref!r} in this room; cycles: {names}")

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

    def shown_verbs(self, text: str) -> list[dict]:
        """The visible verbs showing `text` (ignoring case and surrounding
        spaces): a dialogue line on offer, a verb button."""
        want = text.strip().lower()
        return [v for v in self.state()["verbs"]
                if v["mode"] == "visible" and v["name"].strip().lower() == want]

    def sound_id(self, ref: str) -> int:
        """A sound: number or symbol."""
        return self.number("sound", ref)

    def sound_name(self, number: int) -> str:
        """A sound's symbol, else its number."""
        return self.symbols.name("sound", number) or str(number)

    def number(self, kinds, ref: str) -> int:
        """A variable, bit variable, room, script... given by number or symbol."""
        try:
            return self.symbols.id(kinds, ref)
        except SymbolError as e:
            raise BridgeError(str(e)) from None


# A game that declares a variable or bit variable of this name says itself when
# it waits for the player: whenever it is nonzero (docs/bridge-protocol.md, Idle).
IDLE_SYMBOL = "awaitingPlayer"


def declare_idle(g: Game) -> str:
    """Tell the bridge what says the game is idle: the game's IDLE_SYMBOL if it
    has one, otherwise the convention. Returns the bridge's idle_source."""
    hit = g.symbols.lookup(("var", "bitvar"), IDLE_SYMBOL)
    if hit is None:
        return g.command("idle_source convention")["idle_source"]
    return g.command(f"idle_source {hit['type']} {hit['id']}")["idle_source"]


def translate(g: Game, toks: list[str]) -> list[str]:
    """Turn the names in a command's arguments into the numbers it takes, by
    the kind of each argument the bridge declares (see its `help`).

    An object or verb may be several words (`click_object the front door`);
    it takes the words the other arguments leave over.
    """
    spec = g.commands().get(toks[0].lower()) if toks else None
    if not spec or len(toks) < 2:
        return toks
    args = list(spec["args"])
    words = toks[1:]
    # Optional literal words ("right") are recognised at the end.
    flags = []
    while args and args[-1]["kind"] == "flag" and words and words[-1].lower() == args[-1]["name"]:
        flags.insert(0, words.pop())
        args.pop()
    args = [a for a in args if a["kind"] != "flag"]
    out = [toks[0]]
    for i, arg in enumerate(args):
        if not words:
            break
        surplus = len(words) - (len(args) - i)
        take = 1 + surplus if arg["kind"] in ("object", "verb") and surplus > 0 else 1
        ref, words = " ".join(words[:take]), words[take:]
        out.append(_translate_arg(g, arg["kind"], ref))
    return out + words + flags


def _translate_arg(g: Game, kind: str, ref: str) -> str:
    if kind == "object":
        return str(g.object_id(ref))
    if kind == "verb":
        return str(g.verb_id(ref))
    if kind == "var":
        return str(g.number(("var", "array"), ref))
    if kind == "bitvar":
        return str(g.number("bitvar", ref))
    return ref
