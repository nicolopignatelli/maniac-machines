# Maniac Machines server

The headless part of the [Maniac Machines Studio](../README.md): a toolkit
that lets an AI agent build **original point-and-click adventure games that
run on the real SCUMM engine** — compiled to SCUMM v6 bytecode with
[ScummC](https://github.com/AlbanBedel/scummc) and played, tested and inspected
in a purpose-built [ScummVM](https://www.scummvm.org/).

> **Status: early and experimental.** The toolchain, the asset pipeline, the
> game description layer and the agent control loop work end to end:
> [Knock Knock](tests/stash/fixtures/knock-knock), a tiny original game described
> in a few dozen lines of Python, with art, walkboxes and font all generated
> from code, is built, played and verified by the server, sound effects
> and music included. It runs on macOS (Apple Silicon) and Linux (x86_64, aarch64).

## Why

SCUMM is the engine behind the classic LucasArts adventures. Instead of
imitating it, Maniac Machines targets it: games are real SCUMM v6 data files
that any ScummVM can run. What an agent needs on top of a compiler is a way to *play* its
own game — so our ScummVM build embeds an **agent bridge** that can advance the
game frame by frame, click verbs and objects, read the full game state, collect
dialogue and take screenshots. That turns playtesting into something an agent
can do on its own, deterministically and fast (thousands of frames per second
headless).

## How it works

```
 agent ──> tools/maniac ──(Unix socket)──> scummvm + agent bridge ──> game files
                │                                                      ▲
                └── playtest scripts, screenshots, state summaries     │
                                                                       │
 story.py + assets.py ──> stash compiler ──> ScummC + resources ──> engine build: scc, sld, cost, char
 bench: .scc + assets.py (SDK) ─────────────────────────────────┘    (+ the interface's machinery, and its
                                                                       default presentation or your own)
```

* **Toolchain** – `tools/bootstrap` builds everything from pinned, checksummed
  sources (`deps.lock`) into `toolchain/`, with nothing taken from the host
  but its compiler and SDK. ScummC is patched where it fails small games
  (`patches/`, each patch says why).
* **ScummVM** – only the SCUMM engine, patched (`patches/`) so an observer,
  our agent bridge (`engine/agent_bridge/`), can drive it and report what it
  draws and plays as data.
* **Engine** (`maniac.engine`, [docs/engine.md](docs/engine.md)) – builds
  any game written as ScummC and resources, on an interface's machinery
  written once and a presentation of the game's own or its default one.
  It is game-agnostic. Its resources (`maniac.engine.resources`) are made
  from code, so a game's art is produced by a script instead of GTK editors.
* **SDK** (`maniac.sdk`) – game-agnostic building blocks a game's
  implementation uses; `maniac sdk` prints their reference, with the
  engine's resource tools and the interface's headers.
* **Benches** (`maniac.benches`, [docs/studio.md](docs/studio.md#benches)) – a
  project's games each focused on one aspect, built and run to capture what
  it looks like (`maniac bench --help`).
* **Stash** (`maniac.stash`, [docs/stash/making-games.md](docs/stash/making-games.md))
  – a game described in Python, checked and compiled to ScummC on the
  interface, with a solver that proves it can be finished. Kept working until
  the Studio's domains take it over.
* **Runtime** – `tools/maniac` builds games, starts sessions (headless or in a
  window), sends bridge commands and replays playtests that assert on the
  game's state and on what is drawn and heard
  ([docs/bridge-protocol.md](docs/bridge-protocol.md)).

## Requirements

macOS on Apple Silicon, or Linux (glibc, x86_64 or aarch64), with a C/C++
compiler and the operating system's SDK
([docs/development.md](docs/development.md#host-requirements)), and about
2.2 GB of disk. Everything else is downloaded and built by `tools/bootstrap`.

## Quick start

From `server/`:

```sh
tools/bootstrap       # build the toolchain (first run takes a few minutes)
tools/test            # lint, unit tests, then build and replay the test games headless
```

Build and play Knock Knock the way an agent does:

```sh
tools/maniac describe tests/stash/fixtures/knock-knock  # the story: rooms, objects, what each verb does
tools/maniac start tests/stash/fixtures/knock-knock   # build, then launch headless; --window --realtime to watch
tools/maniac look                            # state, what is drawn, new dialogue
tools/maniac do "click_verb Use" "click_object door" "wait_idle 5000"
tools/maniac look
tools/maniac play tests/stash/fixtures/knock-knock/playtest.txt   # the scripted walkthrough
tools/maniac stop
```

To make your own game, start with [docs/stash/making-games.md](docs/stash/making-games.md).

## Documentation

* [docs/studio.md](docs/studio.md) – the Studio: its home and its server.
* [docs/engine.md](docs/engine.md) – what a game is for the engine.
* [docs/bridge-protocol.md](docs/bridge-protocol.md) – the agent bridge and
  playtests.
* [docs/stash/making-games.md](docs/stash/making-games.md) – making a game
  the stash's way.
* [docs/development.md](docs/development.md) – working on the server.

## Credits

* [ScummVM](https://www.scummvm.org/) – the engine we build on (GPL-3.0-or-later).
* [ScummC](https://github.com/AlbanBedel/scummc) by Alban Bedel and contributors – the SCUMM compiler (GPL-2.0-or-later).
* [eSpeak NG](https://github.com/espeak-ng/espeak-ng) by Reece H. Dunn and
  contributors, from eSpeak by Jonathan Duddington – speech for voiced lines
  (GPL-3.0-or-later).
* [FluidLite](https://github.com/divideconcept/FluidLite) by Robin Lobel, from
  FluidSynth by Peter Hanappe and others – General MIDI music (LGPL-2.1-or-later).
* *MuseScore General* SoundFont by S. Christian Collins, from FluidR3 by Frank
  Wen and FluidR3Mono by Michael Cowgill – the General MIDI instruments (MIT),
  downloaded from MuseScore's mirror at build time.
* [SDL](https://libsdl.org/), [FreeType](https://freetype.org/),
  [python-build-standalone](https://github.com/astral-sh/python-build-standalone),
  [Pillow](https://python-pillow.org/), [Ruff](https://docs.astral.sh/ruff/), GNU m4 and Bison, pkgconf, CMake, zlib.
* [Starlette](https://www.starlette.io/), [uvicorn](https://www.uvicorn.org/),
  [sse-starlette](https://github.com/sysid/sse-starlette),
  [watchfiles](https://github.com/samuelcolvin/watchfiles) and the packages they
  need (`deps.lock`) – the Studio's server;
  [fastjsonschema](https://github.com/horejsek/python-fastjsonschema) – checking projects.
* [Press Start 2P](https://fonts.google.com/specimen/Press+Start+2P) by
  CodeMan38 – the default game font (SIL Open Font License 1.1), downloaded from
  [google/fonts](https://github.com/google/fonts) at build time.

## License

[GPL-3.0-or-later](../LICENSE), as the whole repository.
