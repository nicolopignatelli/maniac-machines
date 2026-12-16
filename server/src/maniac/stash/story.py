# SPDX-License-Identifier: GPL-3.0-or-later
"""Describe a game: its rooms, objects, actors, items, dialogues and what
happens when the player does something. A game's story.py builds a `Game`
with this module; `maniac build` compiles it into ScummC (maniac.stash.storyc)
that runs on the engine's interface (src/maniac/engine/build/lib).

    from maniac.stash.story import *

    game = Game("Knock Knock", font="text", interface=VerbRow([WALK_TO, LOOK_AT, USE]))
    hero = game.actor("hero", "you", costume="hero")
    game.player = hero
    street = game.room("Street", scene="street")     # street.scene.json, from assets.py
    door = street.object("door", "the door", area="door", states=["closed", "open"])
    door.on(LOOK_AT, say("A sturdy wooden door."))
    door.on(USE, cutscene(say("Knock knock."), set_state(door, "open")))
    game.start(street)

Running story.py only builds this model: plain data the compiler turns
into code and that tools can read (what each action needs and changes).
Where things are comes from the scenes asset scripts write (maniac.stash.scene);
the story names their areas and points. Everything keeps the line of
story.py that declared it, so errors point there.

Names given here become the names in the compiled game, so playtests use
them: `expect state door 1`, `expect has key`, `click_verb LookAt`.
"""

from __future__ import annotations

import inspect
import re
from dataclasses import dataclass, field
from pathlib import Path

from ..engine.build import settings
from .voice import Voice

__all__ = [
    "Game", "Room", "Object", "Item", "Actor", "Flag", "Counter", "Dialogue", "Node", "Option", "Sound",
    "Music", "Voice", "Cycle", "Transition", "LEAVE_EFFECTS", "ENTER_EFFECTS", "ROOM_LEAVE_EFFECTS",
    "Verb", "Cursor", "Colors", "Interface", "VerbRow", "VerbGrid", "StoryError", "Point",
    "WALK_TO", "LOOK_AT", "PICK_UP", "USE", "OPEN", "CLOSE", "PUSH", "PULL", "TALK_TO", "GIVE",
    "CLASSIC_VERBS",
    "say", "walk_to", "place", "hide", "face", "set_state", "set_flag", "clear_flag", "add",
    "set_counter", "give", "take", "go_to", "cutscene", "when", "once", "talk", "end_game",
    "pause", "play", "stop", "start", "pan_to", "follow", "fade", "screen_out", "screen_in",
    "action", "scumm",
    "has", "lacks", "is_state", "is_running", "not_", "all_", "any_",
]

SCREEN = (320, 200)


class StoryError(Exception):
    """A mistake in a story, with the story.py line it comes from."""

    def __init__(self, message: str, where: str | None = None):
        super().__init__(f"{where}: {message}" if where else message)
        self.where = where


def _where() -> str | None:
    """The first caller outside this module: the story line being run.
    (Code a dataclass generates, its __init__, has no file of its own.)"""
    here = Path(__file__).resolve()
    for frame in inspect.stack()[2:]:
        if not frame.filename.startswith("<") and Path(frame.filename).resolve() != here:
            return f"{Path(frame.filename).name}:{frame.lineno}"
    return None


# ScummC's keywords (scc_lexer.c): names in the story become names in ScummC.
SCUMMC_KEYWORDS = frozenset(
    "actor bit break byte case char chset class continue cost cutscene cycle default do else for global if "
    "int is local nibble object override return room script sound switch try unless until verb voice while "
    "word".split())


def _ident(kind: str, name: str, where: str | None, symbol: bool = False) -> str:
    """Check a name; a `symbol` becomes a name in the compiled ScummC too."""
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name or ""):
        raise StoryError(f"{kind} name {name!r} must be an identifier (letters, digits, _)", where)
    if symbol and name in SCUMMC_KEYWORDS:
        raise StoryError(f"{kind} name {name!r} is a word ScummC keeps for itself; choose another", where)
    return name


def _text(kind: str, text: str, where: str | None) -> str:
    if not isinstance(text, str):
        raise StoryError(f"{kind} must be text, not {type(text).__name__}", where)
    if '"' in text or "\\" in text or "%" in text:
        raise StoryError(f'{kind} {text!r}: the characters " \\ and % are not allowed in game text', where)
    if any(ord(c) > 126 or ord(c) < 32 for c in text):
        raise StoryError(f"{kind} {text!r}: only printable ASCII is supported", where)
    return text


# -- verbs and interfaces --------------------------------------------------------

@dataclass(eq=False)
class Verb:
    """An action verb. `prep` makes it a two-object verb ("Use key with
    door"): used on a carried item that has no handler for the verb alone,
    it waits for a second object. `reply` is what the player says when
    nothing handles it. `ident` is its name in the compiled game, by default
    the label in CamelCase ("Look at" -> LookAt)."""
    label: str
    prep: str | None = None
    reply: str = "That doesn't do anything."
    key: str | None = None
    ident: str = ""

    def __post_init__(self):
        _text("verb label", self.label, None)
        if not self.ident:
            self.ident = "".join(w[:1].upper() + w[1:] for w in re.split(r"[^A-Za-z0-9]+", self.label) if w)
        _ident("verb", self.ident, None, symbol=True)
        if self.key is None:
            self.key = self.label[:1].lower()
        if self.prep is not None:
            _text("preposition", self.prep, None)
        _text("verb reply", self.reply, None)

    def __repr__(self) -> str:
        return f"Verb({self.label!r})"


WALK_TO = Verb("Walk to")
LOOK_AT = Verb("Look at", reply="Nothing special about it.")
PICK_UP = Verb("Pick up", reply="I can't pick that up.")
USE = Verb("Use", prep="with")
OPEN = Verb("Open", reply="It doesn't open.")
CLOSE = Verb("Close", key="c", reply="It doesn't close.")
PUSH = Verb("Push", key="s", reply="It won't budge.")
PULL = Verb("Pull", key="y", reply="It won't budge.")
TALK_TO = Verb("Talk to", reply="It doesn't answer.")
GIVE = Verb("Give", prep="to", reply="I'd rather keep it.")
# Three rows of three, read across: the usual adventure game verbs.
CLASSIC_VERBS = [GIVE, PICK_UP, USE, OPEN, LOOK_AT, PUSH, CLOSE, TALK_TO, PULL]


@dataclass
class Colors:
    """Palette indices of the interface's text (by default EGA colours)."""
    verb: int = 7          # a verb button
    highlight: int = 15    # a verb or a dialogue line under the pointer
    dim: int = 8           # a dimmed verb
    sentence: int = 11     # the sentence line
    line: int = 7          # a dialogue line
    arrows: int = 7        # inventory arrows
    right: int = 15        # the verb a right click would use, on what the pointer is on


@dataclass
class Button:
    verb: Verb
    x: int
    y: int


@dataclass
class Layout:
    """Where an interface puts everything, in screen coordinates."""
    view_height: int                      # the room view: rows 0..view_height-1
    sentence: tuple[int, int]
    buttons: list[Button]
    slots: list[tuple[int, int]]          # inventory icons, top left corners
    slot_size: tuple[int, int]
    inv_columns: int
    arrows: tuple[tuple[int, int], tuple[int, int]] | None
    lines: list[tuple[int, int]]          # dialogue lines, left ends
    colors: Colors
    arrow_labels: tuple[str, str] = ("^", "v")   # scroll the inventory back, forward
    # Scroll the dialogue lines back, forward (when a node offers more than
    # the lines shown): by default left of the first and the last line.
    line_arrows: tuple[tuple[int, int], tuple[int, int]] | None = None
    line_arrow_labels: tuple[str, str] = ("^", "v")

    def __post_init__(self):
        shown = self.lines[:8]
        if self.line_arrows is None and shown:
            self.line_arrows = ((max(shown[0][0] - 8, 0), shown[0][1]), (max(shown[-1][0] - 8, 0), shown[-1][1]))


class Interface:
    """What sits under the room view: the sentence line, verb buttons, the
    inventory and, during dialogues, the lines to pick from. Presets
    (VerbRow, VerbGrid) compute a Layout; any of their positions can be
    given instead."""

    verbs: list[Verb]

    def layout(self, has_items: bool) -> Layout:
        raise NotImplementedError


@dataclass
class VerbRow(Interface):
    """One row of verbs under the sentence line, and the inventory in a row
    below them when the game has items: compact, for few verbs. With the
    defaults the room view is 176 rows high, 144 when the game has items."""
    verbs: list[Verb]
    x: list[int] | None = None            # each verb's left edge; spread evenly by default
    line_height: int = 11
    slots: int = 6
    slot_size: tuple[int, int] = (40, 24)
    colors: Colors = field(default_factory=Colors)

    def layout(self, has_items: bool) -> Layout:
        lh = self.line_height
        inv_h = self.slot_size[1] + 2 if has_items else 0
        view = SCREEN[1] - (2 * lh + 2 + inv_h)
        view -= view % 8
        xs = self.x or [24 + i * (SCREEN[0] - 48) // len(self.verbs) for i in range(len(self.verbs))]
        if len(xs) != len(self.verbs):
            raise StoryError(f"VerbRow: {len(self.verbs)} verbs but {len(xs)} positions")
        buttons = [Button(v, x, view + lh + 2) for v, x in zip(self.verbs, xs, strict=True)]
        slots, arrows = [], None
        if has_items:
            y = view + 2 * lh + 4
            sw = self.slot_size[0]
            slots = [(16 + i * sw, y) for i in range(self.slots)]
            arrows = ((4, y), (16 + self.slots * sw + 4, y))
        lines = [(8, view + 2 + i * lh) for i in range((SCREEN[1] - view - 2) // lh)]
        return Layout(view, (24, view + 2), buttons, slots, self.slot_size, self.slots, arrows,
                      lines, self.colors, ("<", ">"))


@dataclass
class VerbGrid(Interface):
    """The classic layout: the sentence line, a grid of verbs on the left
    and the inventory on the right, with arrows to scroll it. With the
    defaults the room view is 144 rows high."""
    verbs: list[Verb] = field(default_factory=lambda: list(CLASSIC_VERBS))
    columns: int = 3
    column_width: int = 72
    line_height: int = 13
    inv_columns: int = 2
    inv_rows: int = 2
    slot_size: tuple[int, int] = (40, 20)
    colors: Colors = field(default_factory=Colors)

    def layout(self, has_items: bool) -> Layout:
        rows = -(-len(self.verbs) // self.columns)
        lh = self.line_height
        panel = 12 + max(rows * lh, self.inv_rows * self.slot_size[1]) + 2
        view = SCREEN[1] - panel
        view -= view % 8
        top = view + 13
        buttons = [Button(v, 4 + (i % self.columns) * self.column_width, top + (i // self.columns) * lh)
                   for i, v in enumerate(self.verbs)]
        x0 = 4 + self.columns * self.column_width + 4
        sw, sh = self.slot_size
        slots = [(x0 + c * sw, top + r * sh) for r in range(self.inv_rows) for c in range(self.inv_columns)]
        ax = x0 + self.inv_columns * sw + 2
        arrows = ((ax, top), (ax, top + (self.inv_rows - 1) * sh + sh - lh))
        lines = [(8, view + 2 + i * 11) for i in range((SCREEN[1] - view - 2) // 11)]
        return Layout(view, (8, view + 2), buttons, slots, self.slot_size, self.inv_columns, arrows,
                      lines, self.colors)


@dataclass
class Cursor:
    """The mouse pointer: a picture (made by assets.py), the point in it that
    clicks, and the palette index drawn transparent."""
    image: str
    hotspot: tuple[int, int]
    transparent: int = 255


# -- things in the game ------------------------------------------------------------

class Thing:
    """Something the player can point at: an object, an item or an actor."""

    kind = "thing"

    def __init__(self, game: Game, name: str, label: str, where: str | None):
        self.game = game
        self.where = where
        self.name = _ident(self.kind, name, where, symbol=True)
        self.label = _text(f"{self.kind} label", label, where)
        self.handlers: list[Handler] = []
        self.right: Verb | None = None
        self.right_where: str | None = None

    def right_click(self, verb: Verb) -> Thing:
        """The verb a right click on this thing uses, in place of the one
        the library picks (see Compiler.right_verb)."""
        where = _where()
        if not isinstance(verb, Verb):
            raise StoryError(f"{self.name}.right_click: {verb!r} is not a verb", where)
        self.right, self.right_where = verb, where
        return self

    def on(self, verb: Verb, *args) -> Thing:
        """What happens on `verb`: `door.on(LOOK_AT, say(...))`. A thing
        after the verb makes a two-object sentence: `key.on(USE, door, ...)`
        is "Use key with door", `key.on(GIVE, host, ...)` "Give key to host"."""
        where = _where()
        if not isinstance(verb, Verb):
            raise StoryError(f"{self.name}.on: the first argument must be a verb", where)
        target = None
        if args and isinstance(args[0], Thing):
            target, args = args[0], args[1:]
            if verb.prep is None:
                raise StoryError(f"{verb.label!r} takes one object; only verbs with a "
                                 f"preposition (Use ... with, Give ... to) take two", where)
        actions = _actions(args, where)
        for h in self.handlers:
            if h.verb is verb and h.target is target:
                what = f"{verb.label} {self.name}" + (f" {verb.prep} {target.name}" if target else "")
                raise StoryError(f"{what!r} is already handled at {h.where}", where)
        self.handlers.append(Handler(verb, target, actions, where))
        return self

    def look(self, text: str) -> Thing:
        """Shorthand for on(LOOK_AT, say(text))."""
        return self.on(LOOK_AT, say(text))

    def __repr__(self) -> str:
        return f"{type(self).__name__}({self.name!r})"


@dataclass
class Handler:
    verb: Verb
    target: Thing | None
    actions: list[Action]
    where: str | None


class Object(Thing):
    """Something in a room, at one of its scene's areas. `states` name its
    states, the first being the initial one; a state the scene has a
    picture for shows it (see maniac.stash.scene)."""

    kind = "object"

    def __init__(self, room: Room, name: str, label: str, area: str, states: list[str] | None,
                 where: str | None):
        super().__init__(room.game, name, label, where)
        self.room = room
        self.area = _ident("area", area, where)
        self.states = list(states or ["default"])
        for s in self.states:
            _ident("state", s, where)
        if len(set(self.states)) != len(self.states):
            raise StoryError(f"object {name}: states must be different", where)
        self.item: Item | None = None      # set for an item lying in the room
        self.exit_to: tuple[Room, str] | None = None

    def state_number(self, state: str, where: str | None) -> int:
        if state not in self.states:
            raise StoryError(f"object {self.name} has no state {state!r}; its states are "
                             f"{', '.join(self.states)}", where)
        return self.states.index(state)


class Item(Thing):
    """Something the player can carry. Its icon is the picture `icon` (by
    default icon_NAME.bmp, made by assets.py). It lies in a room when placed
    there with Room.item, or the player gets it from an action (give).

    While it lies in a room, an object of the same name stands for it there
    (showing its scene area's picture "here"); picking that up gives the
    player the item. Handlers given to the item work on both."""

    kind = "item"

    def __init__(self, game: Game, name: str, label: str, icon: str | None, carried: bool,
                 where: str | None):
        super().__init__(game, name, label, where)
        self.icon = icon or f"icon_{name}.bmp"
        self.carried = carried
        self.lying: Object | None = None


class Actor(Thing):
    """A character. Without a costume it is never seen, only heard. With a
    `voice`, its lines are spoken aloud (see maniac.stash.voice); a recording of a
    line, shipped in the game's voices/ directory, is spoken instead."""

    kind = "actor"

    def __init__(self, game: Game, name: str, label: str, costume: str | None, talk_color: int,
                 walk_speed: tuple[int, int] | None, anim_speed: int | None, ignore_boxes: bool,
                 voice: Voice | None, where: str | None):
        super().__init__(game, name, label, where)
        self.costume = costume
        self.talk_color = talk_color
        self.walk_speed = walk_speed
        self.anim_speed = anim_speed
        self.ignore_boxes = ignore_boxes
        if voice is not None and not isinstance(voice, Voice):
            raise StoryError(f"actor {name}: voice={voice!r} is not a Voice(...)", where)
        self.voice = voice


class Sound:
    """A sound effect. Its file is NAME.voc in the build (written by
    assets.py with maniac.engine.resources.sound), or NAME.voc or NAME.wav shipped
    with the game."""

    kind = "effect"
    files = (".voc", ".wav")

    def __init__(self, name: str, where: str | None):
        self.where = where
        self.name = _ident("sound", name, where, symbol=True)

    def __repr__(self) -> str:
        return f"{type(self).__name__}({self.name!r})"


class Music(Sound):
    """A tune, played by iMUSE, SCUMM's music system. Its file is NAME.mid
    in the build (written by assets.py with maniac.engine.resources.music) or shipped
    with the game."""

    kind = "music"
    files = (".mid",)


@dataclass(eq=False)
class Flag:
    """Something that is true or false, like "the intro has been played"."""
    name: str
    initial: bool = False
    where: str | None = None

    def __repr__(self) -> str:
        return f"Flag({self.name!r})"


@dataclass(eq=False)
class Counter:
    """A number the story keeps, like how many times the bell was rung."""
    name: str
    initial: int = 0
    where: str | None = None

    def at_least(self, n: int) -> Condition:
        return CounterIs(self, ">=", n)

    def below(self, n: int) -> Condition:
        return CounterIs(self, "<", n)

    def equals(self, n: int) -> Condition:
        return CounterIs(self, "==", n)


@dataclass(eq=False)
class Cycle:
    """A colour cycle of a room's scene (maniac.stash.scene's Scene.cycle) that
    the story starts and stops: room.cycle("lamp"). It keeps running or
    stopped when the player leaves the room and comes back."""
    room: Room
    name: str
    running: bool = True
    where: str | None = None

    @property
    def flag(self) -> str:
        """The bit that keeps whether it runs, in the compiled game."""
        return f"cycle_{self.room.name}_{self.name}"

    def __repr__(self) -> str:
        return f"Cycle({self.room.name}.{self.name})"


@dataclass
class Point:
    """A spot in a room's scene, by name: room.at("arrive")."""
    room: Room
    name: str
    where: str | None = None


# Screen effects, by the number the engine knows them by (SCUMM v6 fadeOut
# and fadeIn). The room the player leaves goes by one of LEAVE_EFFECTS, to
# black; the one they enter appears by one of ENTER_EFFECTS. Each runs within
# one frame, the engine waiting a little between its steps (VAR_FADE_DELAY
# quarters of a 1/60 s tick, 3: an iris takes 13 steps, 0.16 s).
LEAVE_EFFECTS = {
    "cut": 129,                    # at once
    "iris": 1,                     # closing from the edges to the middle
    "box_from_top_left": 2,        # a box growing from the top left corner
    "box_from_bottom_right": 3,
    "box_to_top_left": 4,          # what was shown shrinks into the top left corner
    "dissolve": 134,               # pixel by pixel, in random order
    "dissolve_blocks": 128,        # 8x4 pixels at a time
    "dissolve_columns": 135,       # a column of pixels at a time (0.6 s)
}
ENTER_EFFECTS = {
    **LEAVE_EFFECTS,
    # The new room pushes what was shown out, moving up, down, ...: the room
    # left when it left by "none", else black.
    "scroll_up": 133,
    "scroll_down": 132,
    "scroll_left": 131,
    "scroll_right": 130,
}
# A room change can also leave the room on screen for the next to appear
# over: "none".
ROOM_LEAVE_EFFECTS = {"none": 0, **LEAVE_EFFECTS}


@dataclass(frozen=True)
class Transition:
    """How the screen changes from one room to the next: the room left goes
    by the effect `leave`, the room entered appears by `enter` (see
    LEAVE_EFFECTS and ENTER_EFFECTS). leave="none" keeps the room left on
    screen for the next to push out: Transition("none", "scroll_left"); the
    player leaves that picture first (a frame before the room changes), so
    they don't show in both rooms at once."""
    leave: str = "cut"
    enter: str = "cut"

    def __post_init__(self):
        for phase, effects in (("leave", ROOM_LEAVE_EFFECTS), ("enter", ENTER_EFFECTS)):
            name = getattr(self, phase)
            if name not in effects:
                raise StoryError(f"Transition: {phase}={name!r} is not one of {', '.join(effects)}", _where())

    @property
    def code(self) -> int:
        """The argument of ScummC's screenEffect: leave in the high byte."""
        return ROOM_LEAVE_EFFECTS[self.leave] << 8 | ENTER_EFFECTS[self.enter]


class Room:
    """A room: its look and geometry come from the scene `scene` (written by
    assets.py as SCENE.scene.json); the story adds objects, exits, items
    lying around, what happens on entering, and the colour cycles it starts
    and stops."""

    def __init__(self, game: Game, name: str, scene: str, where: str | None):
        self.game = game
        self.where = where
        self.name = _ident("room", name, where, symbol=True)
        self.scene = _ident("scene", scene, where)
        self.objects: list[Object] = []
        self.cycles: list[Cycle] = []
        self.entry: list[Action] = []
        # The tune that plays in this room, looping: entering starts it
        # unless it plays already, stopping any other tune. None leaves the
        # music as it is.
        self.music: Music | None = None

    def object(self, name: str, label: str, area: str | None = None, states: list[str] | None = None,
               look: str | None = None) -> Object:
        where = _where()
        self.game._claim(name, where)
        obj = Object(self, name, label, area or name, states, where)
        self.objects.append(obj)
        if look is not None:
            obj.look(look)
        return obj

    def exit(self, name: str, label: str, to: Room, at: str, area: str | None = None,
             transition: Transition | None = None) -> Object:
        """A way out: clicking it walks there and goes to the room `to`,
        arriving at its point `at`, by `transition` (by default the game's)."""
        where = _where()
        obj = self.object(name, label, area)
        obj.where = where
        obj.exit_to = (to, at)
        obj.on(WALK_TO, go_to(to, at, transition))
        return obj

    def item(self, item: Item, area: str | None = None) -> Object:
        """Put `item` in this room, at the scene area `area` (by default the
        item's name), showing the area's picture "here"; picking it up gives
        it to the player."""
        where = _where()
        if item.lying is not None:
            raise StoryError(f"item {item.name} already lies in {item.lying.room.name} ({item.lying.where})", where)
        if item.carried:
            raise StoryError(f"item {item.name} is carried from the start; it can't also lie in a room", where)
        obj = Object(self, item.name, item.label, area or item.name, ["gone", "here"], where)
        obj.item = item
        item.lying = obj
        self.objects.append(obj)
        return obj

    def cycle(self, name: str, running: bool = True) -> Cycle:
        """The scene's colour cycle `name`, for start, stop and is_running;
        running=False has it stopped until something starts it."""
        where = _where()
        name = _ident("cycle", name, where)
        for c in self.cycles:
            if c.name == name:
                raise StoryError(f"room {self.name}: cycle {name} is already declared ({c.where})", where)
        if not isinstance(running, bool):
            raise StoryError(f"cycle {name}: running={running!r} is not True or False", where)
        c = Cycle(self, name, running, where)
        self.cycles.append(c)
        return c

    def at(self, point: str) -> Point:
        return Point(self, _ident("point", point, _where()), _where())

    def on_enter(self, *actions) -> Room:
        """What happens each time the player enters (place actors, intros)."""
        self.entry.extend(_actions(actions, _where()))
        return self

    def __repr__(self) -> str:
        return f"Room({self.name!r})"


# -- dialogues ------------------------------------------------------------------------

@dataclass(eq=False)
class Option:
    text: str
    actions: list[Action]
    to: str | None          # the node to go to; None stays, "" ends
    once: bool
    when: Condition | None
    say: bool
    where: str | None
    number: int = 0         # unique within the dialogue, from 1


class Node:
    """A set of lines the player picks from."""

    def __init__(self, dialogue: Dialogue, name: str, where: str | None):
        self.dialogue = dialogue
        self.name = _ident("dialogue node", name, where)
        self.where = where
        self.options: list[Option] = []

    def option(self, text: str, *actions, to: str | Node | None = None, end: bool = False,
               once: bool = False, when: Condition | None = None, say: bool = True) -> Option:
        """A line to pick: the player says it (unless say=False), then the
        actions run; then the dialogue goes to node `to`, ends (end=True) or
        offers this node again. A `once` line is not offered again after it
        was picked; a `when` line only while its condition holds."""
        where = _where()
        _text("dialogue line", text, where)
        if end and to is not None:
            raise StoryError("a line either ends the dialogue or goes to a node, not both", where)
        if when is not None:
            when = _cond(when, where)
        target = "" if end else (to.name if isinstance(to, Node) else to)
        opt = Option(text, _actions(actions, where), target, once, when, say, where)
        self.dialogue._count += 1
        opt.number = self.dialogue._count
        self.options.append(opt)
        return opt


class Dialogue:
    """A conversation: nodes of lines to pick from, starting at the first
    node. Start it with the action talk(dialogue)."""

    def __init__(self, game: Game, name: str, where: str | None):
        self.game = game
        self.name = _ident("dialogue", name, where)
        self.where = where
        self.nodes: list[Node] = []
        self._count = 0

    def node(self, name: str) -> Node:
        where = _where()
        if any(n.name == name for n in self.nodes):
            raise StoryError(f"dialogue {self.name} already has a node {name!r}", where)
        n = Node(self, name, where)
        self.nodes.append(n)
        return n

    def once_flag(self, opt: Option) -> str:
        return f"{self.name}_said{opt.number}"


# -- conditions ----------------------------------------------------------------------

class Condition:
    """Something checked while the game runs: a Flag, has(item), ..."""


@dataclass
class FlagIs(Condition):
    flag: Flag


@dataclass
class Has(Condition):
    item: Item


@dataclass
class InState(Condition):
    obj: Object
    state: str


@dataclass
class CycleRuns(Condition):
    cycle: Cycle


@dataclass
class CounterIs(Condition):
    counter: Counter
    op: str
    value: int


@dataclass
class Not(Condition):
    cond: Condition


@dataclass
class All(Condition):
    conds: list[Condition]


@dataclass
class Any(Condition):
    conds: list[Condition]


def _cond(c, where: str | None) -> Condition:
    if isinstance(c, Flag):
        return FlagIs(c)
    if isinstance(c, Condition):
        return c
    raise StoryError(f"{c!r} is not a condition (a flag, has(item), is_state(obj, s), ...)", where)


def has(item: Item) -> Condition:
    """The player carries `item`."""
    return Has(item)


def lacks(item: Item) -> Condition:
    return Not(Has(item))


def is_state(obj: Object, state: str) -> Condition:
    where = _where()
    obj.state_number(state, where)
    return InState(obj, state)


def is_running(cycle: Cycle) -> Condition:
    """Whether a colour cycle runs (see Room.cycle)."""
    if not isinstance(cycle, Cycle):
        raise StoryError(f"is_running: {cycle!r} is not a colour cycle (room.cycle(...))", _where())
    return CycleRuns(cycle)


def not_(c) -> Condition:
    return Not(_cond(c, _where()))


def all_(*cs) -> Condition:
    return All([_cond(c, _where()) for c in cs])


def any_(*cs) -> Condition:
    return Any([_cond(c, _where()) for c in cs])


# -- actions ---------------------------------------------------------------------------

class Action:
    """One step of what happens. `where` is the story line that made it."""
    where: str | None = None


def _actions(items, where: str | None) -> list[Action]:
    out: list[Action] = []
    for a in items:
        if isinstance(a, (list, tuple)):
            out.extend(_actions(a, where))
        elif isinstance(a, Action):
            out.append(a)
        else:
            raise StoryError(f"{a!r} is not an action (say(...), set_state(...), ...)", where)
    return out


def _made[A: Action](a: A) -> A:
    a.where = _where()
    return a


@dataclass
class Say(Action):
    text: str
    by: Actor | None
    wait: bool


@dataclass
class WalkTo(Action):
    actor: Actor | None
    to: str | Point | Thing


@dataclass
class Place(Action):
    actor: Actor
    at: str | Point | None       # None: out of every room


@dataclass
class Face(Action):
    actor: Actor | None
    direction: str


@dataclass
class SetState(Action):
    obj: Object
    state: str


@dataclass
class SetFlag(Action):
    flag: Flag
    value: bool


@dataclass
class SetCounter(Action):
    counter: Counter
    value: int
    relative: bool


@dataclass
class Give(Action):
    item: Item


@dataclass
class Take(Action):
    item: Item


@dataclass
class GoTo(Action):
    room: Room
    at: str
    transition: Transition | None = None   # None: the game's


@dataclass
class Cutscene(Action):
    actions: list[Action]


@dataclass
class When(Action):
    cond: Condition
    then: list[Action]
    otherwise: list[Action]


@dataclass
class Talk(Action):
    dialogue: Dialogue


@dataclass
class EndGame(Action):
    text: str
    color: int
    at: tuple[int, int] | None


@dataclass
class Pause(Action):
    frames: int


@dataclass
class Play(Action):
    sound: Sound
    wait: bool
    loop: bool = False


@dataclass
class Stop(Action):
    sound: Sound


@dataclass
class SetCycle(Action):
    cycle: Cycle
    running: bool


@dataclass
class PanTo(Action):
    to: str | Point | Thing
    speed: int | None = None


@dataclass
class Follow(Action):
    actor: Actor | None
    speed: int | None = None


# The camera moves at most 8 pixels a frame.
CAMERA_SPEEDS = range(1, 9)


@dataclass
class Fade(Action):
    level: tuple[int, int, int]   # red, green, blue: 255 full, 0 black
    frames: int


@dataclass
class ScreenEffect(Action):
    enter: bool                   # False: screen_out, True: screen_in
    effect: str


@dataclass
class Custom(Action):
    """A game's own action (see `action`): ScummC code, and the flags,
    counters, items and objects it reads and changes. `effect`, story
    actions doing to those what the code does, is what the solver
    (maniac.stash.solve) runs in its place; None when not given."""
    name: str
    code: str
    needs: list
    changes: list
    effect: list[Action] | None = None


# What an effect may do: change what a custom action declares, on conditions.
EFFECT_ACTIONS = (SetFlag, SetCounter, SetState, Give, Take, When)


def _effect(name: str, effect, changes: list, where: str | None) -> list[Action] | None:
    """Check a custom action's `effect`: story actions that only change
    what the action declares in `changes`."""
    if effect is None:
        return None
    actions = _actions(effect if isinstance(effect, (list, tuple)) else [effect], where)

    def walk(acts: list[Action]) -> None:
        for a in acts:
            if not isinstance(a, EFFECT_ACTIONS):
                raise StoryError(f"action {name}: its effect can set flags, counters and object states, "
                                 f"give and take items, on conditions (when); not {type(a).__name__}", where)
            if isinstance(a, When):
                walk(a.then)
                walk(a.otherwise)
                continue
            thing = {SetFlag: "flag", SetCounter: "counter", SetState: "obj", Give: "item",
                     Take: "item"}[type(a)]
            changed = getattr(a, thing)
            if not any(changed is c for c in changes):
                raise StoryError(f"action {name}: its effect changes {changed.name}, which its changes= "
                                 "doesn't list", where)
    walk(actions)
    return actions


def say(text: str, by: Actor | None = None, wait: bool = True) -> Action:
    """The player (or `by`) says `text`; by default the story waits until it is said."""
    a = _made(Say(text, by, wait))
    _text("line", text, a.where)
    return a


def walk_to(to, actor: Actor | None = None) -> Action:
    """Walk the player (or `actor`) to a point of the room (its name, or
    room.at(name)) or a thing, and wait until there."""
    return _made(WalkTo(actor, to))


def place(actor: Actor, at) -> Action:
    """Put `actor` at a point of the room (its name or room.at(name))."""
    return _made(Place(actor, at))


def hide(actor: Actor) -> Action:
    """Take `actor` out of every room."""
    return _made(Place(actor, None))


def face(direction: str, actor: Actor | None = None) -> Action:
    a = _made(Face(actor, direction))
    if direction not in ("north", "south", "east", "west"):
        raise StoryError(f"face: {direction!r} is not north, south, east or west", a.where)
    return a


def set_state(obj: Object, state: str) -> Action:
    a = _made(SetState(obj, state))
    obj.state_number(state, a.where)
    return a


def set_flag(flag: Flag, value: bool = True) -> Action:
    return _made(SetFlag(flag, value))


def clear_flag(flag: Flag) -> Action:
    return _made(SetFlag(flag, False))


def add(counter: Counter, n: int = 1) -> Action:
    return _made(SetCounter(counter, n, True))


def set_counter(counter: Counter, n: int) -> Action:
    return _made(SetCounter(counter, n, False))


def give(item: Item) -> Action:
    """The player gets `item`."""
    return _made(Give(item))


def take(item: Item) -> Action:
    """The player no longer has `item`."""
    return _made(Take(item))


def go_to(room: Room, at: str, transition: Transition | None = None) -> Action:
    """The player goes to `room`, arriving at its point `at`, by `transition`
    (by default the game's: Game(transition=...)). Nothing after it in the
    same list of actions runs: leaving a room ends its scripts."""
    a = _made(GoTo(room, at, transition))
    if transition is not None and not isinstance(transition, Transition):
        raise StoryError(f"go_to: transition {transition!r} is not a Transition(leave=..., enter=...)", a.where)
    return a


def cutscene(*actions) -> Action:
    """Run `actions` with the player's input off. Esc skips the rest: what
    is left happens at once (see docs/stash/making-games.md#cutscenes)."""
    a = _made(Cutscene([]))
    a.actions = _actions(actions, a.where)
    return a


def when(cond, *then, otherwise=()) -> Action:
    """Run `then` if `cond` holds, else `otherwise`."""
    a = _made(When(None, [], []))  # type: ignore[arg-type]
    a.cond = _cond(cond, a.where)
    a.then = _actions(then, a.where)
    a.otherwise = _actions(otherwise if isinstance(otherwise, (list, tuple)) else [otherwise], a.where)
    return a


def once(flag: Flag, *actions) -> Action:
    """Run `actions` the first time only: unless `flag` is set, set it and run them."""
    a = _made(When(None, [], []))  # type: ignore[arg-type]
    if not isinstance(flag, Flag):
        raise StoryError("once: the first argument is the flag that remembers it happened", a.where)
    a.cond = Not(FlagIs(flag))
    a.then = [SetFlag(flag, True)] + _actions(actions, a.where)
    a.then[0].where = a.where
    return a


def talk(dialogue: Dialogue) -> Action:
    """Run a dialogue until one of its lines ends it."""
    return _made(Talk(dialogue))


def end_game(text: str = "THE END", color: int = 15, at: tuple[int, int] | None = None) -> Action:
    """Put the interface away, print `text` (centred at `at`, by default in
    the upper part of the room) and stop taking input."""
    a = _made(EndGame(text, color, at))
    _text("end text", text, a.where)
    return a


def pause(seconds: float) -> Action:
    return _made(Pause(max(1, round(seconds * 30))))


def play(sound: Sound, wait: bool = False, loop: bool = False) -> Action:
    """Start `sound` and go on; with wait=True, go on once it has played.
    Music can loop (loop=True) until it is stopped."""
    a = _made(Play(sound, wait, loop))
    if not isinstance(sound, Sound):
        raise StoryError(f"play: {sound!r} is not a sound (game.sound(...) or game.music(...))", a.where)
    if loop and not isinstance(sound, Music):
        raise StoryError(f"play: only music loops; {sound.name} is a sound effect", a.where)
    if loop and wait:
        raise StoryError("play: a looping tune never ends, so it can't be waited for", a.where)
    return a


def stop(what: Sound | Cycle) -> Action:
    """Stop a sound if it is playing, or a colour cycle (see Room.cycle)."""
    if isinstance(what, Cycle):
        return _made(SetCycle(what, False))
    a = _made(Stop(what))
    if not isinstance(what, Sound):
        raise StoryError(f"stop: {what!r} is not a sound (game.sound(...) or game.music(...)) "
                         "or a colour cycle (room.cycle(...))", a.where)
    return a


def start(cycle: Cycle) -> Action:
    """Start a colour cycle again (see Room.cycle), at its scene's speed."""
    a = _made(SetCycle(cycle, True))
    if not isinstance(cycle, Cycle):
        raise StoryError(f"start: {cycle!r} is not a colour cycle (room.cycle(...))", a.where)
    return a


def _camera_speed(what: str, speed, where: str | None) -> None:
    if speed is not None and (not isinstance(speed, int) or speed not in CAMERA_SPEEDS):
        raise StoryError(f"{what}: speed {speed!r} is not a whole number of pixels a frame from 1 to 8", where)


def pan_to(to, speed: int | None = None) -> Action:
    """Scroll the camera to a point of the room (its name, or room.at(name)),
    an object or an actor, and wait until it gets there (as far as the
    room's edges let it). The camera stays there, not following anyone,
    until `follow`. Only rooms wider than the screen scroll. `speed` is in
    pixels a frame, 1 to 8; by default the player's walking speed, so the
    camera moves as it does following them."""
    a = _made(PanTo(to, speed))
    _camera_speed("pan_to", speed, a.where)
    return a


def follow(actor: Actor | None = None, speed: int | None = None) -> Action:
    """Scroll the camera back to the player (or `actor`), wait until it gets
    there, and keep following them, at their pace. In rooms wider than the
    screen the camera follows the player from the moment they enter; this
    is for after `pan_to`. `speed` is how fast it scrolls back, by default
    the actor's walking speed."""
    a = _made(Follow(actor, speed))
    _camera_speed("follow", speed, a.where)
    return a


FULL = 255


def fade(level, seconds: float = 0.5) -> Action:
    """Change the screen's brightness to `level`, a step each frame for
    `seconds` (at once for 0), and wait until it is there. `level` is from 0
    (black) to 255 (full), or (red, green, blue) for a tint. Every colour
    on screen fades, the interface and text too. The level stays as it is
    across rooms until a fade changes it: fade(0), then go_to, then the
    next room's on_enter fades it back in with fade(255)."""
    where = _where()
    if isinstance(level, int) and not isinstance(level, bool):
        rgb = (level, level, level)
    elif isinstance(level, tuple) and len(level) == 3:
        rgb = level
    else:
        raise StoryError(f"fade: level {level!r} is not a brightness 0-255 or (red, green, blue)", where)
    if not all(isinstance(c, int) and not isinstance(c, bool) and 0 <= c <= FULL for c in rgb):
        raise StoryError(f"fade: level {level!r}: each value is a whole number from 0 to {FULL}", where)
    if not isinstance(seconds, (int, float)) or isinstance(seconds, bool) or seconds < 0:
        raise StoryError(f"fade: seconds={seconds!r} is not a duration (0 or more)", where)
    return _made(Fade(rgb, round(seconds * 30)))


def screen_out(effect: str = "cut") -> Action:
    """Take the room off the screen by `effect` (see LEAVE_EFFECTS), leaving
    it black, without leaving the room: for "later that day", with
    screen_in. A screen_out must be followed, in the same list of actions,
    by screen_in or by go_to (which shows the next room by its transition's
    enter effect)."""
    a = _made(ScreenEffect(False, effect))
    if effect not in LEAVE_EFFECTS:
        raise StoryError(f"screen_out: {effect!r} is not one of {', '.join(LEAVE_EFFECTS)}", a.where)
    return a


def screen_in(effect: str = "cut") -> Action:
    """Show the room again by `effect` (see ENTER_EFFECTS), after screen_out."""
    a = _made(ScreenEffect(True, effect))
    if effect not in ENTER_EFFECTS:
        raise StoryError(f"screen_in: {effect!r} is not one of {', '.join(ENTER_EFFECTS)}", a.where)
    return a


def scumm(code: str, needs=(), changes=(), name: str = "scumm", effect=None) -> Action:
    """A game's own action as ScummC code, used once. Prefer `action` for
    anything used twice. `needs` and `changes` list the flags, counters,
    items and objects the code reads and changes; the build rejects code
    that mentions one it doesn't declare. `effect`: story actions that do
    to those what the code does (see `action`)."""
    where = _where()
    a = _made(Custom(name, code, list(needs), list(changes)))
    a.effect = _effect(name, effect, a.changes, where)
    return a


def action(needs=(), changes=(), effect=None):
    """Define a game action from a function returning ScummC code:

        @action(changes=[bell_rung], effect=lambda times: add(bell_rung, times))
        def ring_bell(times):
            return f"bell_rung += {times};"

        door.on(USE, ring_bell(3))

    The function's parameters are the action's; things from the story
    format into the code as their compiled names (see Game.ref).

    `effect` says what the code does in story actions, for the solver
    (maniac.stash.solve), which can't read ScummC: a function taking the same
    arguments and returning them, or the actions themselves. It may set
    flags, counters and object states and give and take items (on
    conditions, with when), and only what `changes` lists. The build
    needs it when a condition of the story reads something the action
    changes, and the solver's engine check compares it with what the code
    really does."""
    def wrap(fn):
        def make(*args, **kw):
            where = _where()
            a = Custom(fn.__name__, fn(*args, **kw), list(needs), list(changes))
            a.where = where
            made = effect(*args, **kw) if callable(effect) else effect
            a.effect = _effect(fn.__name__, made, a.changes, where)
            return a
        make.__name__ = fn.__name__
        make.__doc__ = fn.__doc__
        return make
    return wrap


# -- the game ------------------------------------------------------------------------------

class Game:
    """The whole story. See the module docstring."""

    def __init__(self, title: str, font: str, interface: Interface | None = None,
                 cursor: Cursor | None = None, music: str = "adlib",
                 transition: Transition | None = None):
        """`music` says what plays the game's music: "adlib" (FM synthesis,
        the sound of most PCs of the time) or "gm" (a General MIDI
        synthesizer); see maniac.engine.build.settings. `transition` is how rooms change
        unless an exit or go_to says otherwise (by default a cut)."""
        where = _where()
        self.where = where
        if music not in settings.MUSIC:
            raise StoryError(f"music {music!r}: one of {', '.join(settings.MUSIC)}", where)
        if transition is not None and not isinstance(transition, Transition):
            raise StoryError(f"transition {transition!r} is not a Transition(leave=..., enter=...)", where)
        self.transition = transition or Transition()
        self.music_driver = music
        self.title = _text("title", title, where)
        self.font = _ident("font", font, where)
        self.interface = interface or VerbGrid()
        self.cursor = cursor
        self.actors: list[Actor] = []
        self.rooms: list[Room] = []
        self.items: list[Item] = []
        self.flags: list[Flag] = []
        self.counters: list[Counter] = []
        self.dialogues: list[Dialogue] = []
        self.sounds: list[Sound] = []
        self.player: Actor | None = None
        self.start_room: Room | None = None
        self.start_at: str | None = None
        self._names: dict[str, str | None] = {}

    def _claim(self, name: str, where: str | None, scope: str = "") -> None:
        key = f"{scope}{name}"
        if key in self._names:
            raise StoryError(f"{name!r} is already used ({self._names[key]})", where)
        self._names[key] = where

    def actor(self, name: str, label: str | None = None, costume: str | None = None,
              talk_color: int = 15, walk_speed: tuple[int, int] | None = None,
              anim_speed: int | None = None, ignore_boxes: bool = False,
              voice: Voice | None = None) -> Actor:
        where = _where()
        self._claim(name, where)
        a = Actor(self, name, label or name, costume, talk_color, walk_speed, anim_speed,
                  ignore_boxes, voice, where)
        self.actors.append(a)
        return a

    def room(self, name: str, scene: str | None = None) -> Room:
        where = _where()
        self._claim(name, where)
        r = Room(self, name, scene or name.lower(), where)
        self.rooms.append(r)
        return r

    def item(self, name: str, label: str, icon: str | None = None, carried: bool = False) -> Item:
        """Something to carry; `carried` gives it to the player from the start."""
        where = _where()
        self._claim(name, where, "item:")
        i = Item(self, name, label, icon, carried, where)
        self.items.append(i)
        return i

    def flag(self, name: str, initial: bool = False) -> Flag:
        where = _where()
        self._claim(_ident("flag", name, where, symbol=True), where)
        f = Flag(name, initial, where)
        self.flags.append(f)
        return f

    def counter(self, name: str, initial: int = 0) -> Counter:
        where = _where()
        self._claim(_ident("counter", name, where, symbol=True), where)
        c = Counter(name, initial, where)
        self.counters.append(c)
        return c

    def dialogue(self, name: str) -> Dialogue:
        where = _where()
        self._claim(name, where)
        d = Dialogue(self, name, where)
        self.dialogues.append(d)
        return d

    def sound(self, name: str) -> Sound:
        """A sound effect, from NAME.voc (or NAME.wav): see Sound."""
        where = _where()
        self._claim(name, where, "sound:")
        snd = Sound(name, where)
        self.sounds.append(snd)
        return snd

    def music(self, name: str) -> Music:
        """A tune, from NAME.mid: see Music. `room.music = tune` plays it in a room."""
        where = _where()
        self._claim(name, where, "sound:")
        tune = Music(name, where)
        self.sounds.append(tune)
        return tune

    def start(self, room: Room, at: str | None = None) -> None:
        """Where the game begins: `room`, with the player at its point `at`
        (or wherever the room's entry actions put them)."""
        self.start_room, self.start_at = room, at

    def things(self) -> list[Thing]:
        """Everything the player can point at: objects, items, actors."""
        return [o for r in self.rooms for o in r.objects] + list(self.items) + list(self.actors)

    def handlers_of(self, thing: Thing) -> list[Handler]:
        """A thing's handlers as the game runs them. Two-object handlers
        belong to the item they start with: one given to the second
        object moves to the first ("Use can with flowerbed" is the can's).
        One between two items is both items': the player may pick either
        first, and the engine runs the first one's ("Use can with rag" and
        "Use rag with can" do the same), unless each has its own."""
        own = [h for h in thing.handlers if h.target is None or isinstance(thing, Item)]
        if isinstance(thing, Item):
            mine = {(h.verb, h.target) for h in own}
            for other in self.things():
                if other is thing:
                    continue
                own += [Handler(h.verb, other, h.actions, h.where) for h in other.handlers
                        if h.target is thing and (h.verb, other) not in mine]
        return own

    @property
    def verbs(self) -> list[Verb]:
        """The action verbs: Walk to, then the interface's."""
        return [WALK_TO] + [v for v in self.interface.verbs if v is not WALK_TO]

    def ref(self, thing) -> str:
        """The compiled name of a story thing, for ScummC code."""
        if isinstance(thing, Object):
            return f"{thing.room.name}::{thing.name}"
        if isinstance(thing, Item):
            return f"Items::{thing.name}"
        if isinstance(thing, Sound):
            return f"Sounds::{thing.name}"
        if isinstance(thing, (Actor, Flag, Counter, Room)):
            return thing.name
        if isinstance(thing, Verb):
            return thing.ident
        raise StoryError(f"{thing!r} has no compiled name")


def load(path: str | Path) -> Game:
    """Run story.py and return the Game it defines (the one named `game`)."""
    path = Path(path)
    scope: dict = {"__file__": str(path), "__name__": "__story__"}
    code = compile(path.read_text(), str(path), "exec")
    exec(code, scope)  # noqa: S102 - the story is the game's own code
    game = scope.get("game")
    if not isinstance(game, Game):
        raise StoryError(f"{path.name} must define `game = Game(...)`")
    return game


def _act(a: Action) -> str:
    """One line for an action, for `describe`."""
    def name(x) -> str:
        if isinstance(x, Point):
            return f"{x.room.name}.{x.name}"
        return getattr(x, "name", None) or str(x)
    if isinstance(a, Say):
        return f'{a.by.name if a.by else "player"} says "{a.text}"'
    if isinstance(a, WalkTo):
        return f"{a.actor.name if a.actor else 'player'} walks to {name(a.to)}"
    if isinstance(a, Place):
        return f"{a.actor.name} {'to ' + name(a.at) if a.at else 'leaves'}"
    if isinstance(a, SetState):
        return f"{a.obj.name} -> {a.state}"
    if isinstance(a, SetFlag):
        return f"{a.flag.name} = {a.value}"
    if isinstance(a, SetCounter):
        return f"{a.counter.name} {'+=' if a.relative else '='} {a.value}"
    if isinstance(a, Give):
        return f"player gets {a.item.name}"
    if isinstance(a, Take):
        return f"player loses {a.item.name}"
    if isinstance(a, GoTo):
        t = a.transition
        return f"go to {a.room.name}.{a.at}" + (f" ({t.leave} -> {t.enter})" if t else "")
    if isinstance(a, Fade):
        r, g, b = a.level
        return f"fade to {r if r == g == b else a.level} over {a.frames} frames"
    if isinstance(a, ScreenEffect):
        return f"screen {'in' if a.enter else 'out'} ({a.effect})"
    if isinstance(a, Cutscene):
        return "cutscene: " + "; ".join(_act(x) for x in a.actions)
    if isinstance(a, When):
        out = f"if {_cond_text(a.cond)}: " + "; ".join(_act(x) for x in a.then)
        return out + (" else: " + "; ".join(_act(x) for x in a.otherwise) if a.otherwise else "")
    if isinstance(a, Talk):
        return f"dialogue {a.dialogue.name}"
    if isinstance(a, EndGame):
        return f'the end ("{a.text}")'
    if isinstance(a, Play):
        return f"play {a.sound.name}" + (" (and wait)" if a.wait else "") + (" (looping)" if a.loop else "")
    if isinstance(a, Stop):
        return f"stop {a.sound.name}"
    if isinstance(a, SetCycle):
        return f"{'start' if a.running else 'stop'} {a.cycle.room.name}.{a.cycle.name}"
    if isinstance(a, PanTo):
        return f"camera to {name(a.to)}" + (f" (speed {a.speed})" if a.speed else "")
    if isinstance(a, Follow):
        return f"camera follows {a.actor.name if a.actor else 'player'}" + (f" (speed {a.speed})" if a.speed else "")
    if isinstance(a, Custom):
        effect = f" [effect: {'; '.join(_act(x) for x in a.effect)}]" if a.effect is not None else ""
        return f"{a.name}() [changes: {', '.join(name(x) for x in a.changes) or '-'}]{effect}"
    return type(a).__name__.lower()


def _cond_text(c: Condition) -> str:
    if isinstance(c, FlagIs):
        return c.flag.name
    if isinstance(c, Has):
        return f"has {c.item.name}"
    if isinstance(c, InState):
        return f"{c.obj.name} is {c.state}"
    if isinstance(c, CounterIs):
        return f"{c.counter.name} {c.op} {c.value}"
    if isinstance(c, CycleRuns):
        return f"{c.cycle.room.name}.{c.cycle.name} runs"
    if isinstance(c, Not):
        return f"not {_cond_text(c.cond)}"
    joiner = " and " if isinstance(c, All) else " or "
    return "(" + joiner.join(_cond_text(x) for x in c.conds) + ")"  # type: ignore[attr-defined]


def describe(game: Game) -> str:
    """The story at a glance: what `maniac describe` prints."""
    out = [f"{game.title}: starts in {game.start_room.name if game.start_room else '?'}"
           + (f" at {game.start_at}" if game.start_at else "")
           + f", player {game.player.name if game.player else '?'}",
           f"verbs: {', '.join(v.label for v in game.verbs)}"]
    if game.transition != Transition():
        out.append(f"rooms change: {game.transition.leave} -> {game.transition.enter}")
    if game.flags or game.counters:
        out.append("flags: " + ", ".join(f.name for f in game.flags)
                   + ("; counters: " + ", ".join(c.name for c in game.counters) if game.counters else ""))

    def handlers(thing: Thing, ind: str) -> list[str]:
        lines = [f"{ind}right click: {thing.right.label}"] if thing.right else []
        for h in thing.handlers:
            what = h.verb.label + (f" {h.verb.prep} {h.target.name}" if h.target else "")
            lines.append(f"{ind}{what}: " + "; ".join(_act(a) for a in h.actions))
        return lines

    for room in game.rooms:
        out.append(f"room {room.name} (scene {room.scene})")
        if room.music:
            out.append(f"    music: {room.music.name}")
        for c in room.cycles:
            out.append(f"    cycle {c.name}" + ("" if c.running else " (stopped at first)"))
        if room.entry:
            out.append("    on enter: " + "; ".join(_act(a) for a in room.entry))
        for obj in room.objects:
            kind = "item" if obj.item else ("exit" if obj.exit_to else "object")
            states = f" states {'/'.join(obj.states)}" if obj.item is None and obj.states != ["default"] else ""
            goes = f" -> {obj.exit_to[0].name}.{obj.exit_to[1]}" if obj.exit_to else ""
            way = next((a.transition for h in obj.handlers if h.verb is WALK_TO for a in h.actions
                        if isinstance(a, GoTo) and a.transition), None) if obj.exit_to else None
            goes += f" ({way.leave} -> {way.enter})" if way else ""
            out.append(f"    {kind} {obj.name} \"{obj.label}\" at {obj.area}{states}{goes}")
            if obj.item is None and not obj.exit_to:
                out += handlers(obj, "        ")
    for item in game.items:
        where = "carried" if item.carried else (f"in {item.lying.room.name}" if item.lying else "given by an action")
        out.append(f"item {item.name} \"{item.label}\" ({where})")
        out += handlers(item, "    ")
    for actor in game.actors:
        out.append(f"actor {actor.name} \"{actor.label}\"" + (f" costume {actor.costume}" if actor.costume else "")
                   + (f" voice {actor.voice.describe()}" if actor.voice else ""))
        out += handlers(actor, "    ")
    if game.sounds:
        out.append("sounds: " + ", ".join(snd.name + (" (music)" if isinstance(snd, Music) else "")
                                          for snd in game.sounds))
    for d in game.dialogues:
        out.append(f"dialogue {d.name}")
        for n in d.nodes:
            out.append(f"    node {n.name}")
            for o in n.options:
                flags = ("once " if o.once else "") + (f"when {_cond_text(o.when)} " if o.when else "")
                goes = " -> end" if o.to == "" else (f" -> {o.to}" if o.to else "")
                acts = "; ".join(_act(a) for a in o.actions)
                out.append(f"        {flags}\"{o.text}\"{goes}" + (f": {acts}" if acts else ""))
    return "\n".join(out)
