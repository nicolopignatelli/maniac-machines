# SPDX-License-Identifier: GPL-3.0-or-later
"""maniac.benches: a project's benches, each a game focused on one aspect of
the project's game (its interface, a character, a room...), built and run in
the engine to capture what the aspect looks like, as reproducibly as the
engine plays it.

    records    where a bench's captures go and what they hold; which input
               files they came from (no engine: the Studio's files read them)
    captures   the capture types, each an aspect's: what its capture
               command keeps of the running game
    run        building a bench and running its script, capturing
"""
