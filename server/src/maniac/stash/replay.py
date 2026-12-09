# SPDX-License-Identifier: GPL-3.0-or-later
"""The solver's engine check (`maniac solve --check`): play the solver's
moves in the running game and compare what happens with the model
(maniac.stash.solve).

It plays the walkthrough from the start, then one move of every class (the
same move reading the same values: see maniac.stash.solve), each from the
shallowest state the search found it in. After every move it reads the
game through the bridge and compares it with the state the model predicts:
the room, what the player carries, every object's state (in any room),
flags, counters, colour cycles, where each actor is, the dialogue lines
offered, whether the game has ended, and what was said and printed. The
engine's warnings fail the check too.

Moves go on from where the last one left the game while they can; to play
a move from another state, the check loads the save of the nearest state
on the way there (it saves each state it reaches, up to SAVES at a time)
and plays the moves from there. The saves it made are removed at the end.

It runs on a session just started (`maniac start`): the game at its start.
"""

from __future__ import annotations

from collections import OrderedDict
from collections.abc import Callable
from pathlib import Path

from ..engine.runtime import saves
from ..engine.runtime.bridge import BridgeError
from ..engine.runtime.driver import Driver
from . import story as st
from .solve import WAIT, Model, Move, Solution, State

# The saves the check keeps at a time (the engine has 99 slots).
SAVES = 60
PREFIX = "solve-"
MODE_DIALOGUE = 1        # the library's libMode while a dialogue offers lines


class Replay:
    def __init__(self, d: Driver, sol: Solution, say: Callable[[str], None] = print):
        self.d, self.sol, self.model = d, sol, sol.model
        self.say = say
        self.failures: list[str] = []
        self.saved: OrderedDict[tuple, tuple[str, State]] = OrderedDict()
        self.made: set[str] = set()
        self.current: tuple[tuple, State] | None = None
        self.played: set[tuple] = set()
        # Moves that went wrong (state key, move), and the states past one, unchecked
        self.broken: set[tuple[tuple, Move]] = set()
        self.unreached: set[tuple] = set()
        self.moves = self.loads = 0
        self._ids()

    # -- the game's numbers

    def _ids(self) -> None:
        sym, m = self.d.game.symbols, self.model
        self.room_names = {sym.id("room", r): r for r in m.rooms}
        self.object_ids = [sym.id("object", f"{o.room.name}::{o.name}") for o in m.objects]
        self.item_names = {sym.id("object", f"Items::{name}"): name for name in m.items}
        self.flag_ids = [sym.id("bitvar", f) for f in m.flags]
        self.counter_ids = [sym.id("var", c.name) for c in m.counters]
        self.cycle_ids = [sym.id("bitvar", c.flag) for c in m.cycles]
        self.actor_ids = [sym.id("actor", a.name) for a in m.actors]
        self.lib_mode = sym.id("var", "libMode")
        self.the_end = sym.id("bitvar", "theEnd")
        layout = m.game.interface.layout(bool(m.game.items))
        self.choice_lines = min(len(layout.lines), 8)
        # The lines are verbs Choice0 + i (the library numbers them in a row).
        self.choices = [sym.id("verb", "Choice0") + i for i in range(self.choice_lines)]

    @property
    def saves_dir(self) -> Path:
        return self.d.saves_dir

    # -- reading the game

    def events(self) -> tuple[list[str], list[str], list[str]]:
        """What was said, printed and warned since last asked."""
        said, printed, warned = [], [], []
        for e in self.d.game.command("events")["events"]:
            if e["type"] == "talk":
                said.append(e["text"])
            elif e["type"] == "print":
                printed.append(e["text"])
            elif e["type"] == "warning":
                warned.append(e["text"])
        return said, printed, warned

    def differences(self, want: State) -> list[str]:
        """How the game differs from the state the model predicts."""
        g, m = self.d.game, self.model
        out = []
        st_ = g.state()
        room = self.room_names.get(st_["room"], st_.get("room_name") or str(st_["room"]))
        if room != want.room:
            out.append(f"in room {room}, the model says {want.room}")
        carried = {self.item_names.get(i["id"], i.get("symbol") or str(i["id"]))
                   for i in st_["inventory"] if i["ego"]}
        if carried != set(want.carried):
            out.append(f"the player carries {sorted(carried)}, the model says {sorted(want.carried)}")
        for i, o in enumerate(m.objects):
            if want.objects[i] is None:
                continue
            got = g.command(f"object {self.object_ids[i]}")["state"]
            name = g.symbols.state_name(self.object_ids[i], got)
            if name != want.objects[i]:
                out.append(f"object {o.room.name}::{o.name} is {name or got}, the model says {want.objects[i]}")
        for i, name in enumerate(m.flags):
            if want.flags[i] is None:
                continue
            got = g.command(f"bitvar {self.flag_ids[i]}")["value"]
            if bool(got) != want.flags[i]:
                out.append(f"flag {name} is {got}, the model says {int(want.flags[i])}")
        for i, c in enumerate(m.counters):
            if want.counters[i] is None:
                continue
            got = g.command(f"var {self.counter_ids[i]}")["value"]
            if got != want.counters[i]:
                out.append(f"counter {c.name} is {got}, the model says {want.counters[i]}")
        for i, c in enumerate(m.cycles):
            got = g.command(f"bitvar {self.cycle_ids[i]}")["value"]
            if bool(got) != want.cycles[i]:
                out.append(f"cycle {c.room.name}.{c.name} {'runs' if got else 'is stopped'}, the model says "
                           f"{'it runs' if want.cycles[i] else 'stopped'}")
        listed = {a["id"]: a for a in st_["actors"]}
        for i, a in enumerate(m.actors):
            got = listed.get(self.actor_ids[i])
            if got is None:
                continue      # the bridge lists actors with a costume or in the room
            where = self.room_names.get(got["room"]) if got["room"] else None
            if where != want.actors[i]:
                out.append(f"actor {a.name} is in {where or 'no room'}, the model says {want.actors[i] or 'no room'}")
        talking = g.command(f"var {self.lib_mode}")["value"] == MODE_DIALOGUE
        if talking != (want.talk is not None):
            out.append(f"{'a' if talking else 'no'} dialogue goes on, the model says "
                       f"{'one does' if want.talk else 'none does'}")
        elif want.talk is not None:
            verbs = {v["id"]: v for v in st_["verbs"]}
            shown = [verbs[c]["name"] for c in self.choices if c in verbs and verbs[c]["mode"] == "visible"]
            offered = [o.text for o in m.offers(want)][:self.choice_lines]
            if shown != offered:
                out.append(f"the dialogue shows {shown}, the model offers {offered}")
        ended = bool(g.command(f"bitvar {self.the_end}")["value"])
        if ended != want.ended:
            out.append(f"the game {'has' if ended else 'has not'} ended, the model says "
                       f"{'it has' if want.ended else 'not'}")
        return out

    # -- playing

    def where(self, path: list[Move]) -> str:
        return "; ".join(self.model.describe(x) for x in path) or "the start"

    def fail(self, path: list[Move], what: list[str]) -> None:
        msg = f"after {self.where(path)}:\n" + "\n".join(f"    {w}" for w in what)
        self.failures.append(msg)
        self.say(f"FAIL {msg}")

    def play(self, move: Move, path: list[Move]) -> bool:
        """Play a move from the current state and compare. -> whether the
        game did what the model says."""
        assert self.current is not None
        src, state = self.current
        m = self.model
        want = m.step(state, move)
        self.events()
        try:
            if move.line is not None:
                self.d.choose(next(o.text for n in m.dialogues[move.line[0]].nodes for o in n.options
                                   if o.number == move.line[1]))
            else:
                refs = [r for r in (move.thing, move.target) if r is not None]
                for r in refs:
                    if r.kind != "item":
                        self.d.run(f"approach {r.symbol}")
                if m.has_button(move.verb):
                    self.d.run(f"click_verb {move.verb}")
                for r in refs:
                    self.d.run(f"click_object {r.symbol}")
            idle = self.d.run(f"wait_idle {WAIT}").get("idle")
        except BridgeError as e:
            self.current = None
            self.broken.add((src, move))
            self.fail(path + [move], [f"{m.describe(move)}: {e}"])
            return False
        self.moves += 1
        self.played.add(m.class_of(move, want))
        what = [] if idle else [f"the game didn't wait for the player again within {WAIT} frames"]
        what += self.differences(want.state)
        said, printed, warned = self.events()
        if want.custom:
            # A custom action ran: its code may say more than the model knows.
            rest = iter(said)
            if not all(any(x == y for y in rest) for x in want.said):
                what.append(f"said {said}, the model says {want.said} among them")
        elif said != want.said:
            what.append(f"said {said}, the model says {want.said}")
        # Print events also carry the interface's text: compare the story's own.
        ends = {a.text for a in m.action_list if isinstance(a, st.EndGame)}
        printed = [p for p in printed if p in ends]
        if printed != want.printed:
            what.append(f"printed {printed}, the model says {want.printed}")
        what += [f"the engine warned: {w}" for w in warned]
        if what:
            self.current = None
            self.broken.add((src, move))
            self.fail(path + [move], what)
            return False
        self.current = (m.key(want.state), want.state)
        return True

    def save(self, key: tuple) -> None:
        assert self.current is not None and self.current[0] == key
        if key in self.saved:
            self.saved.move_to_end(key)
            return
        if len(self.saved) >= SAVES:
            # The least recently used, never the start's: every way back starts there.
            oldest = next(k for k in self.saved if k != self.sol.start)
            old, _ = self.saved.pop(oldest)
            self.remove(old)
        name = f"{PREFIX}{len(self.made)}"
        self.d.run(f"save {name}")
        self.made.add(name)
        self.saved[key] = (name, self.current[1])

    def remove(self, name: str) -> None:
        found = saves.find(self.saves_dir, name)
        if found is not None:
            saves.save_path(self.saves_dir, found.slot).unlink(missing_ok=True)
        self.made.discard(name)

    def load(self, key: tuple) -> bool:
        name, state = self.saved[key]
        self.saved.move_to_end(key)
        self.d.run(f"load {name}")
        self.d.run("wait_idle 100")
        self.events()
        self.loads += 1
        self.current = (key, state)
        what = self.differences(state)
        if what:
            self.current = None
            self.fail(self.sol.path(key), [f"loading its save: {w}" for w in what])
            return False
        return True

    def reach(self, key: tuple) -> bool:
        """Get the game to a state: from the save nearest it on the fewest
        moves from the start, then those moves."""
        if self.current is not None and self.current[0] == key:
            return True
        path = self.sol.path(key)
        keys = [self.sol.start]
        for move in path:
            keys.append(next(nxt for mv, _, nxt in self.sol.nodes[keys[-1]].edges if mv == move))
        if any((keys[i], path[i]) in self.broken for i in range(len(path))):
            self.unreached.add(key)     # past a move that went wrong: reported there
            return False
        at = max(i for i, k in enumerate(keys) if k in self.saved)
        if not self.load(keys[at]):
            return False
        for i in range(at, len(path)):
            if not self.play(path[i], path[:i]):
                return False
            self.save(keys[i + 1])
        return True

    # -- the check

    def run(self) -> int:
        m, sol = self.model, self.sol
        self.d.run("wait_idle 600")
        self.events()
        first = m.start().state
        self.current = (sol.start, first)
        what = self.differences(first)
        if what:
            self.fail([], [f"at the start: {w}" for w in what] + ["(start the session afresh: maniac start)"])
            return 1
        self.save(sol.start)
        try:
            if sol.walkthrough:
                self.say(f"walkthrough: {len(sol.walkthrough)} moves")
                for i, move in enumerate(sol.walkthrough):
                    if not self.play(move, sol.walkthrough[:i]):
                        break
                else:
                    self.say("  the end is reached as the model says")
                self.reach(sol.start)
            todo: dict[tuple, list[Move]] = {}
            for cls, (key, move) in sol.classes.items():
                if cls not in self.played:
                    todo.setdefault(key, []).append(move)
            self.say(f"moves: one of each of {len(sol.classes)} kinds, {sum(map(len, todo.values()))} still to play")
            for key in sorted(todo, key=lambda k: sol.nodes[k].depth):
                for move in todo[key]:
                    if not self.reach(key):
                        break
                    self.play(move, sol.path(key))
        finally:
            for name in list(self.made):
                self.remove(name)
        past = f"; {len(self.unreached)} states past them not checked" if self.unreached else ""
        self.say(f"{self.moves} moves played, {self.loads} saves loaded: "
                 + (f"{len(self.failures)} differ from the model{past}" if self.failures
                    else "all as the model says"))
        return 1 if self.failures else 0


def check(d: Driver, game: st.Game, say: Callable[[str], None] = print) -> int:
    """Run the engine check on a session just started. -> 0 when the game
    plays as the model says, 1 otherwise."""
    from .solve import solve
    model = Model(game)
    if model.errors:
        for e in model.errors:
            say(f"error: {e}")
        return 1
    return Replay(d, solve(model), say).run()
