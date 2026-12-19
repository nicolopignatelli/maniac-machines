# SPDX-License-Identifier: GPL-3.0-or-later
"""maniac.sdk: building blocks for a game's implementation, game-agnostic,
each usable on its own: what a bench, and later the game that sources the
benches, is made of. A block says what it needs from the engine (verbs,
names, constants) and writes its part of the game's ScummC.

    names      checking names and text a game gives (and GameError)
    verbs      verbs as the player sees them, and how they are numbered
    default    the engine's default presentation, configured: where its
               sentence line, buttons, item slots and dialogue lines go
    cursor     the mouse pointer

`maniac sdk` prints the reference of each block from its docstrings.
"""
