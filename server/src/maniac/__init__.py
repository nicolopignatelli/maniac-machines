# SPDX-License-Identifier: GPL-3.0-or-later
"""maniac: the Studio's server.

    engine/        builds games into SCUMM v6 data and runs them, game-agnostic:
                   a game is ScummC on the interface every game runs on, plus
                   resources (docs/engine.md)
      resources/   SCUMM's own formats, and tools to make them from code
      build/       a game's sources and resources to game data, on the
                   interface (lib/); the files a build leaves beside the data
      runtime/     sessions, the bridge client, names, the driver, `look`,
                   saves, playtests
    sdk/           building blocks for a game's implementation, game-agnostic,
                   each usable on its own: what benches and the games that
                   source them are made of (`maniac sdk` prints their reference)
    stash/         what describes or reasons about a game (the story, scenes,
                   voices, the solver) and the compiler of a game directory into
                   the engine's build input, kept working until the Studio's
                   domains take it over
    benches/       a project's benches: games each focused on one aspect of
                   the project's game, built and run to capture that aspect
    projects/      the games made in the Studio, each a folder in its home
    studio/        the Studio's home (where projects live, with what agents
                   need linked in) and its server, the app's backend: the
                   HTTP API, live updates and the app's files
    toolchain.py   where the vendored tools are: the engine's and the Studio's
                   utilities (eSpeak NG)
    __main__.py    the command line (tools/maniac)

Each part imports only from itself and the parts USES gives it
(tests/repository/test_repository.py checks this): the engine never imports the
stash or the SDK, and nothing in the engine runs eSpeak NG.
"""

# Which parts each part may import from.
USES = {
    "toolchain": {"toolchain"},
    "engine.resources": {"engine.resources", "toolchain"},
    "engine.build": {"engine.build", "engine.resources", "toolchain"},
    "engine.runtime": {"engine.runtime", "engine.build", "engine.resources", "toolchain"},
    "sdk": {"sdk", "engine.resources", "engine.build", "toolchain"},
    "stash": {"stash", "sdk", "engine.resources", "engine.build", "engine.runtime", "toolchain"},
    "benches": {"benches", "engine.build", "engine.runtime", "toolchain"},
    "projects": {"projects", "benches", "toolchain"},
    "studio": {"studio", "projects", "toolchain"},
    "__main__": {"__main__", "studio", "projects", "benches", "stash", "sdk",
                 "engine.resources", "engine.build", "engine.runtime",
                 "toolchain"},
}
# What games may import: the engine's resources, and what a build reads
# beside a game's sources (the interface's header, the game's settings, its
# voices' names); games written the stash's way also the story and scenes.
ENGINE_GAME_API = ("maniac.engine.resources", "maniac.engine.build.interface", "maniac.engine.build.settings",
                   "maniac.engine.build.lines")
STASH_GAME_API = ENGINE_GAME_API + ("maniac.stash.story", "maniac.stash.scene")
# What a bench's code may import: the engine's game API and the SDK (`maniac sdk`).
SDK_GAME_API = ENGINE_GAME_API + ("maniac.sdk",)
