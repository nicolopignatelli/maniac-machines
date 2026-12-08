# SPDX-License-Identifier: GPL-3.0-or-later
"""Stand-ins for a running game, shared by the unit tests."""

from protocol_spec import commands

from maniac.base.symbols import Symbols

SYMBOLS = Symbols([
    {"type": "room", "name": "Street", "id": 1},
    {"type": "room", "name": "Hall", "id": 2},
    {"type": "object", "name": "door", "id": 18, "room": "Street"},
    {"type": "object", "name": "door", "id": 30, "room": "Hall"},
    {"type": "object", "name": "bell", "id": 19, "room": "Street"},
    {"type": "actor", "name": "hero", "id": 1},
    {"type": "verb", "name": "LookAt", "id": 2},
    {"type": "bitvar", "name": "introDone", "id": 0},
    {"type": "var", "name": "coins", "id": 40},
    {"type": "script", "name": "main", "id": 1, "room": "Street"},
    {"type": "local_script", "name": "blink", "id": 200, "room": "Street"},
    {"type": "box", "name": "porch", "id": 2, "room": "Street"},
])


class FakeBridge:
    """Answers state() like the bridge would in room 1."""

    def __init__(self, objects=None, actors=None, verbs=None, inventory=None, untouchable=()):
        self.objs = [{"id": i, "name": n, "untouchable": i in untouchable} for i, n in (objects or {}).items()]
        self.actors = actors or []
        self.verbs = verbs or []
        self.inventory = [{"id": i, "name": n, "ego": True} for i, n in (inventory or {}).items()]
        self.sent = []

    def state(self):
        return {"room": 1, "objects": self.objs, "actors": self.actors, "verbs": self.verbs,
                "inventory": self.inventory}

    def command(self, line):
        self.sent.append(line)
        if line == "help":
            return {"protocol": 2, "commands": commands()}
        if line.startswith("idle_source "):
            return {"idle_source": line.split(" ", 1)[1]}
        if line.startswith(("var ", "bitvar ")):
            return {"value": 1}
        if line == "scripts":
            return {"scripts": [{"number": 1}, {"number": 200}, {"number": 7}]}
        return {}


class ActorBridge(FakeBridge):
    def __init__(self):
        super().__init__(actors=[
            {"id": 1, "name": "you", "in_room": True, "walkbox": 2, "zplane": 1,
             "drawn": {"rect": [10, 20, 8, 30], "hidden": 12, "limbs": [[15, 2]]}},
            {"id": 2, "name": "host", "in_room": True, "walkbox": 0, "zplane": 0},
        ])
