# SPDX-License-Identifier: GPL-3.0-or-later
"""Maniac Machines: the harness behind tools/maniac, and the library games use.

The package has layers; a module imports only from its own layer and the
layers it builds on (tests/unit/test_repository.py checks this):

    cli        __main__                            uses any layer
    runtime    session bridge game driver          runs and observes a game
               playtest summary
    build      build storyc                        compiles a game's sources
    authoring  assets charset music scene sound    what games' assets.py and story.py import
               story voice
    base       toolchain symbols settings lines    paths; the formats a build leaves beside the data

Authoring and runtime don't know about each other or about building: an
asset script never starts an engine, and a playtest never draws an asset.

Games depend on four things only, and those stay stable: `maniac.assets`
(their assets.py imports nothing else from maniac), `maniac.story` (what
their story.py imports), the playtest language (maniac.playtest) and the
`tools/maniac` command line. Everything else is internal to the toolkit.
"""

# module -> layer, and which layers each layer may import from
LAYERS = {
    "__main__": "cli",
    "session": "runtime", "saves": "runtime", "bridge": "runtime", "game": "runtime",
    "driver": "runtime", "playtest": "runtime", "summary": "runtime",
    "build": "build", "storyc": "build",
    "assets": "authoring", "charset": "authoring", "scene": "authoring", "sound": "authoring",
    "music": "authoring", "voice": "authoring",
    "story": "authoring",
    "toolchain": "base", "symbols": "base", "settings": "base", "lines": "base",
}
USES = {
    "cli": {"cli", "runtime", "build", "authoring", "base"},
    "runtime": {"runtime", "base"},
    "build": {"build", "authoring", "base"},
    "authoring": {"authoring", "base"},
    "base": {"base"},
}
# The only modules games import: asset scripts maniac.assets, stories maniac.story.
GAME_API = ("maniac.assets", "maniac.story")
