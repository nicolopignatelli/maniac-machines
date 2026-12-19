# SPDX-License-Identifier: GPL-3.0-or-later
"""Verbs as the player sees them, and the numbers SCUMM gives verbs.

Every verb, whatever shows it, is a numbered verb slot in SCUMM. The
engine's interface (lib/maniac.sch) splits the numbers: Walk to is 1, a
game's action verbs follow it, a presentation's own verbs (a sentence line,
item slots, dialogue lines, arrows) start at UI_VERBS, and the hidden verbs
naming prepositions ("with", "to") at PREP_VERBS.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .names import GameError, game_text, identifier

__all__ = ["Verb", "ACTION_VERBS", "UI_VERBS", "PREP_VERBS", "MAX_PREP_VERBS"]

ACTION_VERBS = range(2, 40)     # a game's action verbs, after Walk to (1)
UI_VERBS = range(40, 72)        # a presentation's own verbs
PREP_VERBS = range(72, 100)     # the hidden verbs naming prepositions
MAX_PREP_VERBS = len(PREP_VERBS)


@dataclass(eq=False)
class Verb:
    """An action verb as the player sees it. `label` is its word ("Look at");
    `prep` makes it a two-object verb ("Use key with door"): the word joining
    the two; `key` is the keyboard key that picks it, by default its first
    letter; `ident` is its name in the compiled game, by default the label in
    CamelCase ("Look at" -> LookAt)."""
    label: str
    prep: str | None = None
    key: str | None = None
    ident: str = ""

    def __post_init__(self):
        game_text("verb label", self.label, None)
        if not self.ident:
            self.ident = "".join(w[:1].upper() + w[1:] for w in re.split(r"[^A-Za-z0-9]+", self.label) if w)
        identifier("verb", self.ident, None, symbol=True)
        if self.key is None:
            self.key = self.label[:1].lower()
        if self.prep is not None:
            game_text("preposition", self.prep, None)
        if self.key and len(self.key) != 1:
            raise GameError(f"verb {self.label!r}: its key must be one character, not {self.key!r}")

    def __repr__(self) -> str:
        return f"Verb({self.label!r})"
