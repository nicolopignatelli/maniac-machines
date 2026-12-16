# SPDX-License-Identifier: GPL-3.0-or-later
"""Is the game solvable? A model of a story (maniac.stash.story) that plays it
the way the engine's interface runs it, and a search of every situation
the player can get into.

    model = Model(game)
    sol = solve(model)
    sol.walkthrough       # the fewest moves to the end (None: no way there)
    sol.dead_ends         # moves after which the game can't be finished
    sol.unreachable       # rooms, items, lines and handlers nothing reaches

A *state* is what the story keeps: the room the player is in, what they
carry, every object's state, flags, counters, colour cycles, the room each
actor is in, the dialogue going on and whether the game has ended. A *move*
is what the player does: a sentence ("Use the key with the cabinet") on
something they can point at, or a dialogue line. `Model.step` runs a move
as the library would (the handler, else the verb's default reply; an item
lying in a room is picked up; an exit leads to its room, whose entry
actions run) and records what of the state it read on the way: its
conditions, and what a custom action declares in needs=.

The search maps every state reachable from the start. States that differ
only in what nothing reads (a counter no condition looks at, the state of
an object only its picture shows) are one state for the search: they play
alike. A counter that only grows stops counting past the largest number a
condition compares it with, which keeps the map finite.

Two moves are of one *class* when they are the same move and read the same
values: the model gives them the same outcome, whatever else differs. The
engine check (maniac.stash.replay) plays one move of each class in the engine and
compares what happens with the model.

Custom actions (story.action, story.scumm) are ScummC the model can't read:
it runs their `effect` instead. Without one, what they change becomes
unknown, which the build refuses when a condition reads it.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field

from . import story as st
from .story import StoryError

# The most states the search maps before giving up.
MAX_STATES = 200_000


# -- moves and states ------------------------------------------------------------------

@dataclass(frozen=True)
class Ref:
    """Something the player points at: an object of a room, an item carried
    or an actor."""
    kind: str             # "object", "item" or "actor"
    name: str
    room: str | None = None

    @property
    def symbol(self) -> str:
        """Its name in the compiled game, for the bridge."""
        if self.kind == "object":
            return f"{self.room}::{self.name}"
        if self.kind == "item":
            return f"Items::{self.name}"
        return self.name


@dataclass(frozen=True)
class Move:
    """A sentence (verb, thing, second thing) or a dialogue line."""
    verb: str | None = None            # the verb's ident
    thing: Ref | None = None
    target: Ref | None = None
    line: tuple[str, int] | None = None   # (dialogue, option number)


@dataclass(frozen=True)
class State:
    room: str
    carried: frozenset[str]
    objects: tuple[str | None, ...]    # by Model.objects; None: unknown
    flags: tuple[bool | None, ...]     # by Model.flags: the story's, then the dialogues' once flags
    counters: tuple[int | None, ...]   # by Model.counters
    cycles: tuple[bool, ...]           # by Model.cycles
    actors: tuple[str | None, ...]     # the room of each actor (Model.actors); None: no room
    # The dialogue going on: (dialogue, node, what runs once it ends: (action id, room) pairs)
    talk: tuple[str, str, tuple[tuple[int, str | None], ...]] | None
    ended: bool


@dataclass
class Outcome:
    """What a move did: the state after it, what it read before (key ->
    value), what was said and printed, and what of the story ran."""
    state: State
    reads: dict = field(default_factory=dict)
    said: list[str] = field(default_factory=list)
    printed: list[str] = field(default_factory=list)
    custom: bool = False                  # a custom action ran: what its code says is its own
    handlers: set[int] = field(default_factory=set)
    offered: set[tuple[str, int]] = field(default_factory=set)


class _Work:
    """A state being changed by a move."""

    def __init__(self, s: State):
        self.room = s.room
        self.carried = set(s.carried)
        self.objects = list(s.objects)
        self.flags = list(s.flags)
        self.counters = list(s.counters)
        self.cycles = list(s.cycles)
        self.actors = list(s.actors)
        self.talk = s.talk
        self.ended = s.ended
        self.out = Outcome(s)

    def read(self, key: tuple, value) -> object:
        self.out.reads.setdefault(key, value)
        return value

    def freeze(self) -> State:
        return State(self.room, frozenset(self.carried), tuple(self.objects), tuple(self.flags),
                     tuple(self.counters), tuple(self.cycles), tuple(self.actors), self.talk, self.ended)


# -- the model -------------------------------------------------------------------------

class Model:
    """A story's rules, as the engine's interface runs them."""

    def __init__(self, game: st.Game):
        self.game = game
        g = game
        if g.player is None or g.start_room is None:
            raise StoryError("the game needs a player and a start room to be solved", g.where)
        self.player = g.player
        self.rooms = {r.name: r for r in g.rooms}
        self.objects = [o for r in g.rooms for o in r.objects]
        self.object_index = {id(o): i for i, o in enumerate(self.objects)}
        self.items = {i.name: i for i in g.items}
        self.once = [(d, o) for d in g.dialogues for n in d.nodes for o in n.options if o.once]
        self.flags: list[str] = [f.name for f in g.flags] + [d.once_flag(o) for d, o in self.once]
        self.flag_index = {id(f): i for i, f in enumerate(g.flags)}
        self.once_index = {id(o): len(g.flags) + i for i, (_, o) in enumerate(self.once)}
        self.counters = list(g.counters)
        self.counter_index = {id(c): i for i, c in enumerate(g.counters)}
        self.cycles = [c for r in g.rooms for c in r.cycles]
        self.cycle_index = {id(c): i for i, c in enumerate(self.cycles)}
        self.actors = list(g.actors)
        self.actor_index = {id(a): i for i, a in enumerate(g.actors)}
        self.dialogues = {d.name: d for d in g.dialogues}
        self.verbs = list(g.verbs)
        self.verb_by_ident = {v.ident: v for v in self.verbs}
        # Every action, numbered, for what runs after a dialogue.
        self.action_ids: dict[int, int] = {}
        self.action_list: list[st.Action] = []
        self.handlers: list[tuple[st.Thing, st.Handler]] = [(t, h) for t in g.things() for h in g.handlers_of(t)]
        for _, h in self.handlers:
            self._number(h.actions)
        for r in g.rooms:
            self._number(r.entry)
        for d in g.dialogues:
            for n in d.nodes:
                for o in n.options:
                    self._number(o.actions)
        self.relevant = self._relevant()
        self.caps = self._caps()
        self.ends = bool(self._find(st.EndGame))
        self.errors = self._check_customs()

    # -- what is in the story

    def _number(self, actions: list[st.Action]) -> None:
        for a in actions:
            if id(a) not in self.action_ids:
                self.action_ids[id(a)] = len(self.action_list)
                self.action_list.append(a)
            if isinstance(a, st.Cutscene):
                self._number(a.actions)
            elif isinstance(a, st.When):
                self._number(a.then)
                self._number(a.otherwise)
            elif isinstance(a, st.Custom) and a.effect:
                self._number(a.effect)

    def _find(self, kind) -> list[st.Action]:
        return [a for a in self.action_list if isinstance(a, kind)]

    def conditions(self) -> list[st.Condition]:
        """Every condition of the story, nested ones too."""
        out: list[st.Condition] = []

        def walk(c: st.Condition) -> None:
            out.append(c)
            if isinstance(c, st.Not):
                walk(c.cond)
            elif isinstance(c, (st.All, st.Any)):
                for x in c.conds:
                    walk(x)
        for a in self._find(st.When):
            walk(a.cond)
        for d in self.game.dialogues:
            for n in d.nodes:
                for o in n.options:
                    if o.when is not None:
                        walk(o.when)
        return out

    def _relevant(self) -> set[tuple]:
        """What of the state some condition reads, and so tells states apart.
        Items, what lies in rooms, actors and dialogues always do: they make
        the moves."""
        keys: set[tuple] = set()
        for c in self.conditions():
            if isinstance(c, st.FlagIs):
                keys.add(("flag", self.flag_index[id(c.flag)]))
            elif isinstance(c, st.InState):
                keys.add(("object", self.object_index[id(c.obj)]))
            elif isinstance(c, st.CounterIs):
                keys.add(("counter", self.counter_index[id(c.counter)]))
            elif isinstance(c, st.CycleRuns):
                keys.add(("cycle", self.cycle_index[id(c.cycle)]))
        for i, o in enumerate(self.objects):
            if o.item is not None:
                keys.add(("object", i))
        for i in range(len(self.game.flags), len(self.flags)):
            keys.add(("flag", i))
        return keys

    def _caps(self) -> dict[int, int]:
        """Counters that only grow: past the largest number a condition
        compares one with, it reads the same, so the search stops there."""
        caps: dict[int, int] = {}
        limits: dict[int, int] = {}
        for c in self.conditions():
            if isinstance(c, st.CounterIs):
                i = self.counter_index[id(c.counter)]
                limits[i] = max(limits.get(i, c.value), c.value)
        shrinks = {self.counter_index[id(a.counter)] for a in self._find(st.SetCounter) if a.relative and a.value < 0}
        for i, top in limits.items():
            if i not in shrinks:
                caps[i] = top + 1
        return caps

    def _check_customs(self) -> list[StoryError]:
        """A custom action without an effect makes what it changes unknown:
        an error when a condition reads it, or it is an item."""
        errors = []
        for a in self._find(st.Custom):
            if a.effect is not None:
                continue
            for thing in a.changes:
                key = self._key_of(thing)
                if key is None:
                    continue
                if key[0] == "item" or key in self.relevant:
                    what = "the player carries" if key[0] == "item" else "a condition of the story reads"
                    errors.append(StoryError(
                        f"action {a.name} changes {thing.name}, which {what}; the solver can't read its "
                        f"ScummC: say what it does with effect= (story.action)", a.where))
        return errors

    def _key_of(self, thing) -> tuple | None:
        if isinstance(thing, st.Flag):
            return ("flag", self.flag_index[id(thing)])
        if isinstance(thing, st.Counter):
            return ("counter", self.counter_index[id(thing)])
        if isinstance(thing, st.Object):
            return ("object", self.object_index[id(thing)])
        if isinstance(thing, st.Item):
            return ("item", thing.name)
        return None

    # -- states

    def start(self) -> Outcome:
        """The state the game starts in: the start room entered."""
        g = self.game
        s = State(room=g.start_room.name,
                  carried=frozenset(i.name for i in g.items if i.carried),
                  objects=tuple("here" if o.item is not None else o.states[0] for o in self.objects),
                  flags=tuple([f.initial for f in g.flags] + [False] * len(self.once)),
                  counters=tuple(c.initial for c in self.counters),
                  cycles=tuple(c.running for c in self.cycles),
                  actors=tuple(g.start_room.name if a is self.player and g.start_at else None
                               for a in self.actors),
                  talk=None, ended=False)
        w = _Work(s)
        self.enter(w, g.start_room)
        w.out.state = w.freeze()
        return w.out

    def key(self, s: State) -> tuple:
        """What tells states apart for the search (see the module's docstring)."""
        def keep(kind: str, values: tuple) -> tuple:
            return tuple(v if (kind, i) in self.relevant else None for i, v in enumerate(values))
        counters = tuple(None if ("counter", i) not in self.relevant else
                         (min(v, self.caps[i]) if v is not None and i in self.caps else v)
                         for i, v in enumerate(s.counters))
        return (s.room, s.carried, keep("object", s.objects), keep("flag", s.flags), counters,
                keep("cycle", s.cycles), s.actors, s.talk, s.ended)

    def pointable(self, s: State) -> list[Ref]:
        """What the player can point at: the room's objects (an item lying
        there until it is picked up), the actors there that are seen, and
        what they carry."""
        room = self.rooms[s.room]
        refs = []
        for o in room.objects:
            if o.item is not None and s.objects[self.object_index[id(o)]] != "here":
                continue
            refs.append(Ref("object", o.name, room.name))
        for i, a in enumerate(self.actors):
            if a is not self.player and a.costume and s.actors[i] == s.room:
                refs.append(Ref("actor", a.name))
        refs += [Ref("item", name) for name in sorted(s.carried)]
        return refs

    def thing(self, ref: Ref) -> st.Thing:
        if ref.kind == "object":
            return next(o for o in self.rooms[ref.room].objects if o.name == ref.name)
        if ref.kind == "item":
            return self.items[ref.name]
        return next(a for a in self.actors if a.name == ref.name)

    def singles(self, thing: st.Thing, verb: st.Verb) -> list[st.Handler]:
        return [h for h in self.game.handlers_of(thing) if h.verb is verb and h.target is None]

    def moves(self, s: State) -> list[Move]:
        """Every move the player has in state `s`."""
        if s.ended:
            return []
        if s.talk is not None:
            d = self.dialogues[s.talk[0]]
            return [Move(line=(d.name, o.number)) for o in self.offers(s)]
        refs = self.pointable(s)
        out = []
        for ref in refs:
            for v in self.verbs:
                if ref.kind == "item":
                    if v is st.WALK_TO:
                        continue        # Walk to on a carried item is Use (or nothing)
                    if v.prep and not self.singles(self.items[ref.name], v):
                        out += [Move(v.ident, ref, t) for t in refs if t != ref]
                        continue
                out.append(Move(v.ident, ref))
        return out

    def offers(self, s: State, w: _Work | None = None) -> list[st.Option]:
        """The lines the dialogue going on offers now."""
        assert s.talk is not None
        d = self.dialogues[s.talk[0]]
        node = next(n for n in d.nodes if n.name == s.talk[1])
        work = w or _Work(s)
        out = []
        for o in node.options:
            if o.once and work.read(("flag", self.once_index[id(o)]), work.flags[self.once_index[id(o)]]):
                continue
            if o.when is not None and not self.cond(work, o.when):
                continue
            out.append(o)
        return out

    # -- running

    def step(self, s: State, move: Move) -> Outcome:
        """Play `move` in state `s`."""
        w = _Work(s)
        if move.line is not None:
            self.choose(w, move.line)
        else:
            self.sentence(w, move)
        w.out.state = w.freeze()
        return w.out

    def sentence(self, w: _Work, move: Move) -> None:
        verb = self.verb_by_ident[move.verb]
        thing = self.thing(move.thing)
        ctx: st.Room | None = None
        actions: list[st.Action] | None = None
        hs: list[st.Handler] = []
        if isinstance(thing, st.Object) and thing.item is not None:
            item = thing.item
            ctx = thing.room
            if verb is st.PICK_UP:
                hs = self.singles(item, verb)
                actions = [st.Give(item)] + [a for h in hs for a in h.actions]
            else:
                hs = self.singles(item, verb)
            thing = item
        elif isinstance(thing, st.Object):
            ctx = thing.room
            hs = self.singles(thing, verb)
        elif isinstance(thing, st.Item):
            ctx = thing.lying.room if thing.lying else None
            if move.target is not None:
                # The second object as clicked: an item lying in a room is
                # its object there, not the item (handlers name the item).
                target = self.thing(move.target)
                pair = next((h for h in self.game.handlers_of(thing) if h.verb is verb and h.target is target), None)
                hs = [pair] if pair else []
            else:
                hs = self.singles(thing, verb)
        else:
            hs = self.singles(thing, verb)
        if actions is None and hs:
            actions = [a for h in hs for a in h.actions]
        for h in hs:   # by its actions: a handler moved or mirrored onto another thing (Game.handlers_of) is one
            w.out.handlers.add(id(h.actions))
        if actions is None:
            if verb is not st.WALK_TO:
                w.out.said.append(verb.reply)
            return
        if isinstance(thing, st.Item):
            own = [a for a in actions if isinstance(a, st.Take) and a.item is thing]
            actions = [a for a in actions if a not in own] + own
        self.run(w, [(a, ctx) for a in actions])

    def choose(self, w: _Work, line: tuple[str, int]) -> None:
        assert w.talk is not None
        d = self.dialogues[line[0]]
        o = next(o for n in d.nodes for o in n.options if o.number == line[1])
        name, _, after = w.talk
        if o.once:
            w.flags[self.once_index[id(o)]] = True
        if o.say:
            w.out.said.append(o.text)
        # A line's actions can't start a dialogue or leave the room (the
        # build refuses both), so the dialogue goes on after them.
        self.run(w, [(a, None) for a in o.actions])
        if o.to == "":
            self.end_talk(w)
        else:
            if o.to:
                w.talk = (name, o.to, after)
            self.settle_talk(w)

    def settle_talk(self, w: _Work) -> None:
        """A dialogue offering no line ends."""
        s = w.freeze()
        offered = self.offers(s, w)
        w.out.offered |= {(s.talk[0], o.number) for o in offered}
        if not offered:
            self.end_talk(w)

    def end_talk(self, w: _Work) -> None:
        assert w.talk is not None
        after = w.talk[2]
        w.talk = None
        self.run(w, [(self.action_list[i], self.rooms.get(r) if r else None) for i, r in after])

    def enter(self, w: _Work, room: st.Room) -> None:
        w.room = room.name
        self.run(w, [(a, room) for a in room.entry])

    def run(self, w: _Work, todo: list[tuple[st.Action, st.Room | None]]) -> None:
        """Run actions, each with the room its points are in."""
        stack = [list(todo)]
        while stack:
            if not stack[-1]:
                stack.pop()
                continue
            a, ctx = stack[-1].pop(0)
            if isinstance(a, st.Cutscene):
                stack.append([(x, ctx) for x in a.actions])
            elif isinstance(a, st.When):
                branch = a.then if self.cond(w, a.cond) else a.otherwise
                stack.append([(x, ctx) for x in branch])
            elif isinstance(a, st.Talk):
                rest = tuple((self.action_ids[id(x)], c.name if c else None) for frame in reversed(stack)
                             for x, c in frame)
                w.talk = (a.dialogue.name, a.dialogue.nodes[0].name, rest)
                self.settle_talk(w)
                return
            elif isinstance(a, st.GoTo):
                # Entering a room ends the scripts running (nothing follows go_to).
                stack.clear()
                w.actors[self.actor_index[id(self.player)]] = a.room.name
                self.enter(w, a.room)
                return
            elif isinstance(a, st.Custom):
                w.out.custom = True
                for thing in a.needs:
                    key = self._key_of(thing)
                    if key is not None:
                        w.read(key, self._value(w, key))
                if a.effect is not None:
                    stack.append([(x, ctx) for x in a.effect])
                else:
                    for thing in a.changes:
                        key = self._key_of(thing)
                        if key and key[0] == "flag":
                            w.flags[key[1]] = None
                        elif key and key[0] == "counter":
                            w.counters[key[1]] = None
                        elif key and key[0] == "object":
                            w.objects[key[1]] = None
            else:
                self.act(w, a, ctx)

    def _value(self, w: _Work, key: tuple):
        kind, i = key
        if kind == "flag":
            return w.flags[i]
        if kind == "counter":
            return w.counters[i]
        if kind == "object":
            return w.objects[i]
        if kind == "cycle":
            return w.cycles[i]
        return i in w.carried

    def act(self, w: _Work, a: st.Action, ctx: st.Room | None) -> None:
        if isinstance(a, st.Say):
            w.out.said.append(a.text)
        elif isinstance(a, st.Place):
            i = self.actor_index[id(a.actor)]
            if a.at is None:
                w.actors[i] = None
            elif isinstance(a.at, st.Point):
                w.actors[i] = a.at.room.name
            else:
                w.actors[i] = ctx.name if ctx else None
        elif isinstance(a, st.SetState):
            w.objects[self.object_index[id(a.obj)]] = a.state
        elif isinstance(a, st.SetFlag):
            w.flags[self.flag_index[id(a.flag)]] = a.value
        elif isinstance(a, st.SetCounter):
            i = self.counter_index[id(a.counter)]
            if a.relative:
                w.counters[i] = None if w.counters[i] is None else w.counters[i] + a.value
            else:
                w.counters[i] = a.value
        elif isinstance(a, st.Give):
            w.carried.add(a.item.name)
            if a.item.lying is not None:
                w.objects[self.object_index[id(a.item.lying)]] = "gone"
        elif isinstance(a, st.Take):
            w.carried.discard(a.item.name)
        elif isinstance(a, st.SetCycle):
            w.cycles[self.cycle_index[id(a.cycle)]] = a.running
        elif isinstance(a, st.EndGame):
            w.ended = True
            w.out.printed.append(a.text)
        # Everything else (walks, sounds, the camera, fades, pauses) leaves
        # the story's state as it is.

    def cond(self, w: _Work, c: st.Condition) -> bool:
        if isinstance(c, st.FlagIs):
            i = self.flag_index[id(c.flag)]
            return bool(w.read(("flag", i), w.flags[i]))
        if isinstance(c, st.Has):
            return w.read(("item", c.item.name), c.item.name in w.carried)
        if isinstance(c, st.InState):
            i = self.object_index[id(c.obj)]
            return w.read(("object", i), w.objects[i]) == c.state
        if isinstance(c, st.CycleRuns):
            i = self.cycle_index[id(c.cycle)]
            return bool(w.read(("cycle", i), w.cycles[i]))
        if isinstance(c, st.CounterIs):
            i = self.counter_index[id(c.counter)]
            v = w.read(("counter", i), w.counters[i])
            v = v if v is not None else 0
            return {">=": v >= c.value, "<": v < c.value, "==": v == c.value}[c.op]
        if isinstance(c, st.Not):
            return not self.cond(w, c.cond)
        if isinstance(c, st.All):
            return all(self.cond(w, x) for x in c.conds)
        if isinstance(c, st.Any):
            return any(self.cond(w, x) for x in c.conds)
        raise StoryError(f"unknown condition {c!r}")

    # -- words

    def describe(self, move: Move) -> str:
        """A move as the player would put it."""
        if move.line is not None:
            d = self.dialogues[move.line[0]]
            o = next(o for n in d.nodes for o in n.options if o.number == move.line[1])
            return f'say "{o.text}"'
        verb = self.verb_by_ident[move.verb]
        text = f"{verb.label} {self.thing(move.thing).label}"
        if move.target is not None:
            text += f" {verb.prep} {self.thing(move.target).label}"
        return text

    def playtest_lines(self, move: Move) -> list[str]:
        """A move as playtest commands."""
        if move.line is not None:
            d = self.dialogues[move.line[0]]
            o = next(o for n in d.nodes for o in n.options if o.number == move.line[1])
            return [f'choose "{o.text}"']
        refs = [r for r in (move.thing, move.target) if r is not None]
        # Walking toward something off screen first: a click on the floor
        # would drop a sentence half made.
        out = [f"approach {r.symbol}" for r in refs if r.kind != "item"]
        if self.has_button(move.verb):
            out.append(f"click_verb {move.verb}")
        out += [f"click_object {r.symbol}" for r in refs]
        return out

    def has_button(self, verb: str) -> bool:
        """Whether the interface shows the verb; Walk to without a button is
        what a click does when no verb is picked (as after every sentence)."""
        return self.verb_by_ident[verb] in self.game.interface.verbs

    def class_of(self, move: Move, out: Outcome) -> tuple:
        """Moves alike: the same move, reading the same values."""
        return (move, tuple(sorted(out.reads.items(), key=repr)))


# -- the search ------------------------------------------------------------------------

@dataclass
class Node:
    state: State
    depth: int
    parent: tuple | None              # key of the state before
    move: Move | None                 # the move from there
    edges: list[tuple[Move, tuple, tuple]] = field(default_factory=list)   # (move, class, next key)


@dataclass
class DeadEnd:
    path: list[Move]                  # from the start; the last move is the one that loses the game


@dataclass
class Solution:
    model: Model
    start: tuple
    nodes: dict[tuple, Node]
    walkthrough: list[Move] | None
    dead_ends: list[DeadEnd]
    unreachable: list[str]
    classes: dict[tuple, tuple[tuple, Move]]   # class -> the first (shallowest) state and move of it

    def path(self, key: tuple) -> list[Move]:
        """The fewest moves from the start to a state."""
        moves = []
        while self.nodes[key].parent is not None:
            moves.append(self.nodes[key].move)
            key = self.nodes[key].parent
        return moves[::-1]

    @property
    def ending(self) -> bool:
        return self.model.ends

    def errors(self) -> list[str]:
        m = self.model
        out = [str(e) for e in m.errors]
        if m.ends and self.walkthrough is None:
            out.append(f"the game can't be finished: no way from the start reaches end_game "
                       f"({len(self.nodes)} states explored)")
        for d in self.dead_ends:
            steps = "; ".join(m.describe(x) for x in d.path[:-1]) or "the start"
            out.append(f"dead end: after {steps}, \"{m.describe(d.path[-1])}\" leaves the game impossible "
                       "to finish")
        return out

    def report(self) -> str:
        m = self.model
        lines = [f"{len(self.nodes)} states, {sum(len(n.edges) for n in self.nodes.values())} moves, "
                 f"{len(self.classes)} kinds of move"]
        if not m.ends:
            lines.append("no ending: the story has no end_game, so there is nothing to finish")
        elif self.walkthrough is not None:
            lines.append(f"walkthrough, {len(self.walkthrough)} moves:")
            lines += [f"  {i}. {m.describe(x)}" for i, x in enumerate(self.walkthrough, 1)]
        lines += [f"error: {e}" for e in self.errors()]
        lines += [f"warning: {u}" for u in self.unreachable]
        return "\n".join(lines)

    def playtest(self) -> str:
        """The walkthrough as a playtest script (maniac.engine.runtime.playtest)."""
        m = self.model
        assert self.walkthrough is not None
        out = ["# Generated by maniac solve: the fewest moves to the end.", "wait_idle 600"]
        for move in self.walkthrough:
            out.append(f"# {m.describe(move)}")
            out += m.playtest_lines(move)
            out.append(f"wait_idle {WAIT}")
        out += ["expect bitvar theEnd 1", ""]
        return "\n".join(out)


# Frames a move may take before the game waits for the player again.
WAIT = 5000


def solve(model: Model, max_states: int = MAX_STATES) -> Solution:
    """Map every state the story can reach; find the way to the end, the
    dead ends and what nothing reaches."""
    first = model.start()
    start = model.key(first.state)
    nodes = {start: Node(first.state, 0, None, None)}
    classes: dict[tuple, tuple[tuple, Move]] = {}
    handlers_run = set(first.handlers)
    offered = set(first.offered)
    queue = deque([start])
    while queue:
        key = queue.popleft()
        node = nodes[key]
        for move in model.moves(node.state):
            out = model.step(node.state, move)
            handlers_run |= out.handlers
            offered |= out.offered
            nxt = model.key(out.state)
            cls = model.class_of(move, out)
            classes.setdefault(cls, (key, move))
            node.edges.append((move, cls, nxt))
            if nxt not in nodes:
                if len(nodes) >= max_states:
                    raise StoryError(f"the story has more than {max_states} states for the solver; does a "
                                     "counter keep changing without end?")
                nodes[nxt] = Node(out.state, node.depth + 1, key, move)
                queue.append(nxt)

    wins = {k for k, n in nodes.items() if n.state.ended}
    walkthrough = None
    dead_ends: list[DeadEnd] = []
    sol = Solution(model, start, nodes, None, dead_ends, [], classes)
    if model.ends and wins:
        best = min(wins, key=lambda k: nodes[k].depth)
        walkthrough = sol.path(best)
        sol.walkthrough = walkthrough
        # What can still reach an end: back from the ends along every move.
        back: dict[tuple, list[tuple]] = {}
        for k, n in nodes.items():
            for _, _, nxt in n.edges:
                back.setdefault(nxt, []).append(k)
        alive = set(wins)
        todo = list(wins)
        while todo:
            for k in back.get(todo.pop(), []):
                if k not in alive:
                    alive.add(k)
                    todo.append(k)
        # A dead end is entered by a move from a state that could still win;
        # each kind of such move is reported once, by its shortest path.
        seen = set()
        fatal = []
        for k, n in nodes.items():
            if k not in alive:
                continue
            for move, cls, nxt in n.edges:
                if nxt not in alive and cls not in seen:
                    seen.add(cls)
                    fatal.append((n.depth, k, move))
        for _, k, move in sorted(fatal, key=lambda x: x[0]):
            dead_ends.append(DeadEnd(sol.path(k) + [move]))

    sol.unreachable = _unreachable(model, nodes, handlers_run, offered)
    return sol


def _unreachable(model: Model, nodes: dict[tuple, Node], handlers_run: set[int],
                 offered: set[tuple[str, int]]) -> list[str]:
    states = [n.state for n in nodes.values()]
    out = []
    entered = {s.room for s in states}
    for r in model.game.rooms:
        if r.name not in entered:
            out.append(f"room {r.name} ({r.where}): the player never gets there")
    carried = set().union(*(s.carried for s in states))
    for i in model.game.items:
        if i.name not in carried:
            out.append(f"item {i.name} ({i.where}): the player never gets it")
    for d in model.game.dialogues:
        for n in d.nodes:
            for o in n.options:
                if (d.name, o.number) not in offered:
                    out.append(f"dialogue {d.name}: the line {o.text!r} ({o.where}) is never offered")
    for thing, h in model.handlers:
        if id(h.actions) in handlers_run:
            continue
        what = f"{h.verb.label} {thing.name}" + (f" {h.verb.prep} {h.target.name}" if h.target else "")
        out.append(f"{what!r} ({h.where}): the player can never do it")
    return out


def check(game: st.Game) -> tuple[list[str], list[str]]:
    """The build's check: (errors, warnings)."""
    model = Model(game)
    if model.errors:
        return [str(e) for e in model.errors], []
    sol = solve(model)
    return sol.errors(), sol.unreachable
