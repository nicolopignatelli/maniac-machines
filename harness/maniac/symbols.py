# SPDX-License-Identifier: GPL-3.0-or-later
"""The names of a game's sources, mapped to the numbers the running game uses.

Scripts are written with names (`bit doorOpen;`, `object door`, `verb Use`),
but the compiled game and the engine only know numbers. ScummC's linker
assigns them, and `maniac build` asks it to write the mapping next to the game
data (`sld -symbols symbols.json`):

    {"version": 6, "symbols": [
      {"type": "bitvar", "name": "doorOpen", "id": 0},
      {"type": "object", "name": "door", "id": 18, "room": "Street"}, ...]}

Types are var, array, bitvar, room, script, local_script, object, actor, verb,
class, costume, charset, sound, cycle, voice and box (named walkboxes). For
a story, the build adds "state" entries: an object's named states, each
with the `object` number it belongs to.
Symbols declared inside a room carry its name; `Room::name` picks one when two
rooms use the same name. Local script and box numbers are only unique within
their room.
"""

from __future__ import annotations

import json
from pathlib import Path

FILE = "symbols.json"


class SymbolError(Exception):
    pass


class Symbols:
    def __init__(self, entries: list[dict] | None = None):
        self.entries = list(entries or [])
        # (type, name) -> entries, and (type, id) -> entries
        self._by_name: dict[tuple[str, str], list[dict]] = {}
        self._by_id: dict[tuple[str, int], list[dict]] = {}
        for e in self.entries:
            self._by_name.setdefault((e["type"], e["name"]), []).append(e)
            self._by_id.setdefault((e["type"], e["id"]), []).append(e)

    @classmethod
    def load(cls, game_dir: str | Path) -> Symbols:
        """The symbols of the game in game_dir; none if it was built without them."""
        path = Path(game_dir) / FILE
        if not path.is_file():
            return cls()
        return cls(json.loads(path.read_text())["symbols"])

    def __bool__(self) -> bool:
        return bool(self.entries)

    def every(self, kinds: str | tuple[str, ...], ref: str) -> list[dict]:
        """Every symbol called `ref` (or `Room::ref`) of one of `kinds`."""
        if isinstance(kinds, str):
            kinds = (kinds,)
        want_room, _, name = ref.rpartition("::")
        hits = [e for k in kinds for e in self._by_name.get((k, name), [])]
        return [e for e in hits if e.get("room") == want_room] if want_room else hits

    def lookup(self, kinds: str | tuple[str, ...], ref: str, room: str | None = None) -> dict | None:
        """The symbol called `ref` (or `Room::ref`) of one of `kinds`, or None.

        When several rooms declare the name, the one in `room` wins; any other
        ambiguity is an error.
        """
        if isinstance(kinds, str):
            kinds = (kinds,)
        want_room, _, name = ref.rpartition("::")
        hits = [e for k in kinds for e in self._by_name.get((k, name), [])]
        if want_room:
            hits = [e for e in hits if e.get("room") == want_room]
        if len(hits) > 1 and room:
            local = [e for e in hits if e.get("room") == room]
            hits = local or hits
        if len(hits) > 1:
            names = ", ".join(f"{e.get('room')}::{e['name']}" for e in hits)
            raise SymbolError(f"{ref!r} is ambiguous: {names}")
        return hits[0] if hits else None

    def id(self, kinds: str | tuple[str, ...], ref: str | int, room: str | None = None) -> int:
        """A number given as digits, or the number of a symbol."""
        if isinstance(ref, int) or str(ref).lstrip("-").isdigit():
            return int(ref)
        hit = self.lookup(kinds, str(ref), room)
        if hit is None:
            if isinstance(kinds, str):
                kinds = (kinds,)
            if not self:
                raise SymbolError(f"no {'/'.join(kinds)} called {ref!r}: the game has no symbol "
                                  f"table ({FILE}); rebuild it with `maniac build` or use numbers")
            known = sorted({e["name"] for k in kinds for e in self.entries
                            if e["type"] == k and not e["name"].startswith("VAR_")})
            raise SymbolError(f"no {'/'.join(kinds)} called {ref!r}; known: {', '.join(known) or '(none)'}")
        return hit["id"]

    def name(self, kind: str, id: int, room: str | None = None) -> str | None:
        """The source name of a number, if the game declared one."""
        hits = self._by_id.get((kind, id), [])
        if len(hits) > 1 and room:
            hits = [e for e in hits if e.get("room") == room] or hits
        return hits[0]["name"] if len(hits) == 1 else None

    def state(self, obj: int, name: str) -> int | None:
        """The number of object `obj`'s state called `name` (stories name them)."""
        hit = next((e for e in self._by_name.get(("state", name), []) if e["object"] == obj), None)
        return hit["id"] if hit else None

    def state_name(self, obj: int, number: int) -> str | None:
        hit = next((e for e in self._by_id.get(("state", number), []) if e["object"] == obj), None)
        return hit["name"] if hit else None

    def room_name(self, id: int) -> str | None:
        return self.name("room", id)
