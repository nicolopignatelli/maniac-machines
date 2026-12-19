# SPDX-License-Identifier: GPL-3.0-or-later
"""The engine's default presentation (lib/default.scc), configured: where its
sentence line, verb buttons, item slots and dialogue lines go, and in which
colours. Presets (VerbRow, VerbGrid) work out a Layout; any of their
positions can be given instead. `constants` and `setup_script` turn a
Layout into what the game's ScummC gives the default presentation: its
game.sch constants, and the script that places its verbs
(HOOK_SETUP_INTERFACE).
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .names import GameError
from .names import string as _q
from .verbs import Verb

__all__ = ["SCREEN", "Colors", "Button", "Layout", "Interface", "VerbRow", "VerbGrid", "constants",
           "setup_script", "MAX_SLOTS", "MAX_LINES"]

SCREEN = (320, 200)
MAX_SLOTS = 16      # the default presentation's item slots (lib/default.sch)
MAX_LINES = 8       # its dialogue lines


@dataclass
class Colors:
    """Palette indices of the interface's text (by default EGA colours):
    `verb` a verb button, `highlight` a verb or dialogue line under the
    pointer, `dim` a dimmed verb, `sentence` the sentence line, `line` a
    dialogue line, `arrows` the inventory's arrows, `right` the verb a right
    click would use on what the pointer is on."""
    verb: int = 7
    highlight: int = 15
    dim: int = 8
    sentence: int = 11
    line: int = 7
    arrows: int = 7
    right: int = 15


@dataclass
class Button:
    """A verb's button, its text's top left corner at x, y on the screen."""
    verb: Verb
    x: int
    y: int


@dataclass
class Layout:
    """Where the default presentation puts everything, in screen
    coordinates: the room view's height (`view_height`: rows
    0..view_height-1), the sentence line's top left (`sentence`), the verbs'
    `buttons`, the item slots' top left corners (`slots`) and size
    (`slot_size`), how many slots side by side (`inv_columns`), the
    inventory's arrows (`arrows`, back and forward, and their
    `arrow_labels`), the dialogue lines' left ends (`lines`), the `colors`,
    and the arrows scrolling the dialogue lines (`line_arrows`, by default
    left of the first and the last line, and their `line_arrow_labels`)."""
    view_height: int
    sentence: tuple[int, int]
    buttons: list[Button]
    slots: list[tuple[int, int]]
    slot_size: tuple[int, int]
    inv_columns: int
    arrows: tuple[tuple[int, int], tuple[int, int]] | None
    lines: list[tuple[int, int]]
    colors: Colors
    arrow_labels: tuple[str, str] = ("^", "v")
    line_arrows: tuple[tuple[int, int], tuple[int, int]] | None = None
    line_arrow_labels: tuple[str, str] = ("^", "v")

    def __post_init__(self):
        shown = self.lines[:MAX_LINES]
        if self.line_arrows is None and shown:
            self.line_arrows = ((max(shown[0][0] - 8, 0), shown[0][1]), (max(shown[-1][0] - 8, 0), shown[-1][1]))


class Interface:
    """What sits under the room view in the default presentation: the
    sentence line, verb buttons, the inventory and, during dialogues, the
    lines to pick from. `layout(has_items)` works out where; `verbs` are
    those with buttons."""

    verbs: list[Verb]

    def layout(self, has_items: bool) -> Layout:
        """Where everything goes, for a game with items (`has_items`: the
        inventory is laid out) or without."""
        raise NotImplementedError


@dataclass
class VerbRow(Interface):
    """One row of verbs under the sentence line, and the inventory in a row
    below them when the game has items: compact, for few verbs. `x` gives
    each verb's left edge (spread evenly by default); `line_height`, the
    number of item `slots` and their `slot_size`, and the `colors` can be
    given. With the defaults the room view is 176 rows high, 144 when the
    game has items."""
    verbs: list[Verb]
    x: list[int] | None = None
    line_height: int = 11
    slots: int = 6
    slot_size: tuple[int, int] = (40, 24)
    colors: Colors = field(default_factory=Colors)

    def layout(self, has_items: bool) -> Layout:
        """Where everything goes; with `has_items`, the inventory's row too."""
        lh = self.line_height
        inv_h = self.slot_size[1] + 2 if has_items else 0
        view = SCREEN[1] - (2 * lh + 2 + inv_h)
        view -= view % 8
        xs = self.x or [24 + i * (SCREEN[0] - 48) // len(self.verbs) for i in range(len(self.verbs))]
        if len(xs) != len(self.verbs):
            raise GameError(f"VerbRow: {len(self.verbs)} verbs but {len(xs)} positions")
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
    (`columns` of `column_width`, rows `line_height` apart) and the inventory
    on the right (`inv_columns` by `inv_rows` slots of `slot_size`), with
    arrows to scroll it; `colors` can be given. With the defaults the room
    view is 144 rows high."""
    verbs: list[Verb] = field(default_factory=list)
    columns: int = 3
    column_width: int = 72
    line_height: int = 13
    inv_columns: int = 2
    inv_rows: int = 2
    slot_size: tuple[int, int] = (40, 20)
    colors: Colors = field(default_factory=Colors)

    def layout(self, has_items: bool) -> Layout:
        """Where everything goes (`has_items` doesn't change it: the grid
        always leaves the inventory its place)."""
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


def constants(layout: Layout, verbs: list[Verb]) -> dict[str, int]:
    """The default presentation's game.sch constants for `layout`, in a game
    whose verbs are `verbs`, Walk to first (maniac.engine.build.interface,
    DEFAULT_CONSTANTS)."""
    walk_to = verbs[0] if verbs else None
    return {"FIRST_BUTTON": 1 if any(b.verb is walk_to for b in layout.buttons) else 2,
            "INV_SLOTS": len(layout.slots), "INV_COLUMNS": max(layout.inv_columns, 1),
            "CHOICE_LINES": min(len(layout.lines), MAX_LINES), "VIEW_HEIGHT": layout.view_height,
            "VERB_COLOR": layout.colors.verb, "RIGHT_COLOR": layout.colors.right}


def setup_script(layout: Layout, verbs: list[Verb], preps: dict[str, str], name: str = "setupInterface",
                 indent: str = "    ") -> list[str]:
    """The ScummC of the script (HOOK_SETUP_INTERFACE) that makes the game's
    `verbs`, gives those with a button their place, colours and key, makes the
    hidden verbs naming prepositions (`preps`: preposition -> verb name), and
    places the default presentation's sentence line, item slots, dialogue
    lines and arrows as `layout` says. Lines indented by `indent`, inside a
    room."""
    c = layout.colors
    i2 = indent * 2
    out = [f"{indent}script {name}() {{"]
    buttons = {b.verb: b for b in layout.buttons}
    for v in verbs:
        out += [f"{i2}setCurrentVerb({v.ident});", f"{i2}initVerb();", f"{i2}setVerbName({_q(v.label)});"]
        b = buttons.get(v)
        if b is not None:
            out += [f"{i2}setVerbXY({b.x}, {b.y});", f"{i2}setVerbColor({c.verb});",
                    f"{i2}setVerbHiColor({c.highlight});", f"{i2}setVerbDimColor({c.dim});",
                    f"{i2}setVerbKey('{v.key}');"]
    for prep, verb in preps.items():
        out += [f"{i2}setCurrentVerb({verb});", f"{i2}initVerb();", f"{i2}setVerbName({_q(prep)});"]
    out += [f"{i2}setCurrentVerb(SentenceLine);", f"{i2}initVerb();",
            f"{i2}setVerbXY({layout.sentence[0]}, {layout.sentence[1]});",
            f"{i2}setVerbColor({c.sentence});", f"{i2}setVerbHiColor({c.sentence});"]
    for i, (x, y) in enumerate(layout.slots):
        out += [f"{i2}setCurrentVerb(InvSlot0 + {i});", f"{i2}initVerb();", f"{i2}setVerbXY({x}, {y});"]
    if layout.arrows and layout.slots:
        for verb, (x, y), label in zip(("InvUp", "InvDown"), layout.arrows, layout.arrow_labels, strict=True):
            out += [f"{i2}setCurrentVerb({verb});", f"{i2}initVerb();", f"{i2}setVerbName({_q(label)});",
                    f"{i2}setVerbXY({x}, {y});", f"{i2}setVerbColor({c.arrows});",
                    f"{i2}setVerbHiColor({c.highlight});"]
    for i, (x, y) in enumerate(layout.lines[:MAX_LINES]):
        out += [f"{i2}setCurrentVerb(Choice0 + {i});", f"{i2}initVerb();", f"{i2}setVerbXY({x}, {y});",
                f"{i2}setVerbColor({c.line});", f"{i2}setVerbHiColor({c.highlight});"]
    arrows = layout.line_arrows or ((0, 0), (0, 0))
    for verb, (x, y), label in zip(("ChoiceUp", "ChoiceDown"), arrows, layout.line_arrow_labels, strict=True):
        out += [f"{i2}setCurrentVerb({verb});", f"{i2}initVerb();", f"{i2}setVerbName({_q(label)});",
                f"{i2}setVerbXY({x}, {y});", f"{i2}setVerbColor({c.arrows});",
                f"{i2}setVerbHiColor({c.highlight});"]
    out += [f"{i2}setCurrentVerb(ChoiceAway);", f"{i2}initVerb();", f"{indent}}}"]
    return out
