# SPDX-License-Identifier: GPL-3.0-or-later
"""The engine: builds games into SCUMM v6 data and runs them, game-agnostic.

A game is ScummC on the interface every game runs on, plus resources
(docs/engine.md). Its subpackages, each importing only from itself and the
ones before it (see maniac/__init__.py):

    resources   SCUMM's own formats, and tools to make them: palettes,
                images, z-planes, walkboxes, costumes, charsets, sounds, music
    build       a game's sources and resources to game data, on the interface
                (lib/); the files a build leaves beside the data
    runtime     sessions of the engine, the bridge client, names, the driver,
                `look`, saves, playtests
"""
