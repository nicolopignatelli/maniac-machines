# SPDX-License-Identifier: GPL-3.0-or-later
"""The interface's configuration: game.sch, the header in which every game the
engine builds declares itself to the interface (lib/maniac.sch and
lib/maniac.scc, its machinery; lib/default.sch and lib/default.scc, the
engine's presentation; docs/engine.md, The interface).

game.sch includes the machinery's header, then the presentation's (the
default one unless the game brings its own room Ui), defines the constants
they read, then declares the game's own verbs, actors, variables and rooms. A
constant a game leaves out keeps its default: a game with no buttons, no
inventory and the whole screen for the room.

ScummC's preprocessor knows #include and #define only, and a #define takes the
rest of its line: comments in game.sch go on lines of their own.
"""

from __future__ import annotations

from pathlib import Path

FILE = "game.sch"

# What the machinery reads from game.sch, with its default.
CONSTANTS = {
    "LAST_ACTION": 1,       # the last action verb: the game's verbs are 2..LAST_ACTION (1 is Walk to)
    "INV_VERB": 0,          # the verb a click on an item uses while none is picked (0: none)
    "ITEMS_ROOM": 0,        # the room holding the items the player can carry (0: none)
}

# What the default presentation reads from game.sch, with its default.
DEFAULT_CONSTANTS = {
    "FIRST_BUTTON": 2,      # the first verb with a button (1 when Walk to has one)
    "INV_SLOTS": 0,         # inventory slots shown (0: no inventory)
    "INV_COLUMNS": 1,       # how many of them side by side
    "CHOICE_LINES": 4,      # dialogue lines shown at once (at most 8)
    "VIEW_HEIGHT": 200,     # the height of the room view; the interface is drawn below it
    "VERB_COLOR": 7,        # a verb button's colour
    "RIGHT_COLOR": 15,      # the colour of the verb a right click would use
}


class InterfaceError(ValueError):
    pass


def header(declarations: list[str] | str = "", comment: str = "", default_ui: bool = True,
           **constants: int | str) -> str:
    """game.sch's text: a `comment` on top, the machinery's constants and,
    with `default_ui`, the default presentation's header and constants
    (`constants` gives their values; defaults for those not given), then the
    game's `declarations` (ScummC). Without `default_ui` the game brings its
    own room Ui and declares its verbs and constants among its
    declarations."""
    known = {**CONSTANTS, **(DEFAULT_CONSTANTS if default_ui else {})}
    unknown = sorted(set(constants) - set(known))
    if unknown:
        raise InterfaceError(f"the interface reads no {', '.join(unknown)} (it reads {', '.join(known)})")
    if isinstance(declarations, str):
        declarations = declarations.splitlines()
    lines = ["// SPDX-License-Identifier: GPL-3.0-or-later"]
    if comment:
        lines += [f"// {c}" if c else "//" for c in comment.splitlines()]
    lines += ["", '#include "maniac.sch"'] + (['#include "default.sch"'] if default_ui else []) + [""]
    lines += [f"#define {name} {constants.get(name, default)}" for name, default in known.items()]
    return "\n".join(lines + [""] + list(declarations)) + "\n"


def write_header(game_dir: str | Path, declarations: list[str] | str = "", comment: str = "",
                 default_ui: bool = True, **constants: int | str) -> Path:
    """Write game.sch into `game_dir`: its `declarations`, `comment`,
    `default_ui` and `constants` as header() takes them."""
    path = Path(game_dir) / FILE
    path.write_text(header(declarations, comment, default_ui, **constants))
    return path
