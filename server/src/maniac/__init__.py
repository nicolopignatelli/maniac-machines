# SPDX-License-Identifier: GPL-3.0-or-later
"""maniac: the Studio's server. The SDK games are written with, the build that
compiles them, the runtime that drives the engine, and tools/maniac.

The package has layers, one subpackage each; a module imports only from its
own layer and the layers it builds on (tests/unit/test_repository.py checks
this):

    __main__   the command line (tools/maniac)     uses any layer
    check      replay                              compares a running game with the solver's model
    runtime    session bridge game driver          runs and observes a game
               playtest summary saves
    build      pipeline storyc solve, lib/         compiles a game's sources, checks it can be finished
    sdk        assets charset music scene sound    what games' assets.py and story.py import
               story voice
    base       toolchain symbols settings lines    paths; the formats a build leaves beside the data

The SDK and the runtime don't know about each other or about building: an
asset script never starts an engine, and a playtest never draws an asset.
Only the check layer joins a running game to what the build knows.

Games depend on four things only: `maniac.sdk.assets` (their assets.py
imports nothing else from maniac), `maniac.sdk.story` (what their story.py
imports), the playtest language (maniac.runtime.playtest) and the
`tools/maniac` command line. Everything else is internal to the server.
"""

# Which layers each layer may import from; __main__ is the command line.
USES = {
    "__main__": {"check", "runtime", "build", "sdk", "base"},
    "check": {"check", "runtime", "build", "sdk", "base"},
    "runtime": {"runtime", "base"},
    "build": {"build", "sdk", "base"},
    "sdk": {"sdk", "base"},
    "base": {"base"},
}
LAYERS = tuple(layer for layer in USES if layer != "__main__")
# The only modules games import: asset scripts maniac.sdk.assets, stories maniac.sdk.story.
GAME_API = ("maniac.sdk.assets", "maniac.sdk.story")
