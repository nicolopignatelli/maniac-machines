# Maniac Machines

*SCUMM once stood for "Script Creation Utility for Maniac Mansion".
This is the Script Creation Utility for Maniac **Machines**.*

A toolkit that lets an AI agent build **original point-and-click adventure
games that run on the real SCUMM engine** — compiled to SCUMM v6 bytecode with
[ScummC](https://github.com/AlbanBedel/scummc) and played, tested and inspected
in a purpose-built [ScummVM](https://www.scummvm.org/).

> **Status: early and experimental.** The toolchain, the asset pipeline, the
> game description layer and the agent control loop work end to end:
> [Knock Knock](tests/fixtures/knock-knock), a tiny original game described
> in a few dozen lines of Python, with art, walkboxes and font all generated
> from code, is built, played and verified by the harness, sound effects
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
 story.py + assets.py ──> maniac build ──> story compiler ──> ScummC: scc, sld, cost, char
                                               (+ standard library, your own .scc)
```

* **Toolchain** – `tools/bootstrap` builds everything from pinned, checksummed
  sources (`deps.lock`) into `toolchain/`, with `PATH` reset so nothing leaks in
  from the host (no Homebrew, no system Python). ScummC is patched to build
  on macOS and Linux, to reject room z-planes whose size doesn't match the room, to
  write a symbol table so the harness can use the names of a game's sources,
  and to fix game data it got wrong for small games (object and verb counts,
  scale slots, empty scripts, colour cycles, failing on a bad index instead
  of writing one).
* **Engine** – ScummVM with only the SCUMM engine, plus small patches
  (`patches/`): ScummC games get their own `scummc6` game id, the engine lets
  an observer watch it run (our bridge, `engine/agent_bridge/`), and it
  records what each actor, object and text draw puts on screen, so the bridge can
  report the picture as data.
* **Story** – a game is described in Python (`maniac.story`): rooms,
  objects, items, actors, dialogues and what each verb does. The build
  checks it (every mistake with its line) and compiles it to readable ScummC
  running on a standard library written once (`harness/maniac/lib/`): verbs
  and the sentence line, two-object sentences, inventory, dialogue lines,
  cutscenes. What actions can't say, a game writes as its own actions in
  ScummC.
* **Asset pipeline** – `maniac.assets` writes what ScummC reads (indexed
  images, costume frames, walkboxes, z-planes, charsets rendered from TrueType
  fonts, palettes for translucent light and shadow), so a game's art can be
  produced by a script instead of GTK editors. A `Scene` names a room's
  areas, points and lights; the story refers to them by name and never holds
  a coordinate.
* **Harness** – `tools/maniac` builds games, starts sessions (headless or in a
  window) and sends bridge commands, naming things as the game's sources do;
  playtest scripts assert on rooms, object states, inventory, variables,
  dialogue and on what is drawn: which actors are visible or behind scenery,
  their poses, text, any pixel.

## Requirements

* macOS on Apple Silicon with the Xcode Command Line Tools
  (`xcode-select --install`), or Linux (glibc, x86_64 or aarch64) with a
  C/C++ compiler and the development files of its display and audio systems
  ([the list](docs/development.md#host-requirements))
* ~2.2 GB of disk for downloads, sources and the built toolchain

Everything else is downloaded and built by `tools/bootstrap`.

## Quick start

```sh
tools/bootstrap       # build the toolchain (first run takes a few minutes)
tools/test            # lint, unit tests, then build and replay the test games headless
```

Build and play Knock Knock the way an agent does:

```sh
tools/maniac describe tests/fixtures/knock-knock  # the story: rooms, objects, what each verb does
tools/maniac start tests/fixtures/knock-knock   # build, then launch headless; --window --realtime to watch
tools/maniac look                            # state, what is drawn, new dialogue
tools/maniac do "click_verb Use" "click_object door" "wait_idle 5000"
tools/maniac look
tools/maniac play tests/fixtures/knock-knock/playtest.txt   # the scripted walkthrough
tools/maniac stop
```

`look` prints a compact summary, using the names of the game's sources and
reporting what is drawn as well as the game state. For example, once Knock
Knock's intro is over:

```
frame 106  room 3 Street  ego #2 at (120,154)  idle=True (convention) userput=1 cutscene=0 talking=False
screen 320x200, room view starts at y=0 height 176, scroll_x=0
objects in room (id symbol "name" state screen[x,y,w,h]):
    18 lamp "the street lamp"    st=0 [88, 32, 16, 136]
    19 door "the door"           st=0 [208, 80, 32, 56]
actors in room:
     1 light                     at (96,175) screen (96,175) moving=0
       drawn [64, 46, 65, 127]: 4885/4885 px visible, 0 behind scenery, 0 off screen; pose 15:0 (translucent)
     2 hero "you"                at (120,154) screen (120,154) moving=0
       drawn [115, 121, 11, 34]: 300/300 px visible, 0 behind scenery, 0 off screen; pose 15:0
     3 host                      at (224,126) screen (224,126) moving=0
       not drawn
verbs (id symbol "text" screen[x,y,w,h]):
     1 WalkTo "Walk to" [24, 189, 57, 9]
     2 LookAt "Look at" [128, 189, 56, 9]
     3 Use "Use" [240, 189, 25, 9]
inventory: (empty)
events since last check:
  [47] you: This is the place.
```

To make your own game, start with [docs/making-games.md](docs/making-games.md).

## Repository layout

| Path | Contents |
|---|---|
| `deps.lock` | Every third-party input, pinned by version, URL and sha256. |
| `tools/bootstrap` | Builds the toolchain into `toolchain/`. |
| `tools/linux` | Runs a command on Linux, in a Docker container (`tools/linux.Dockerfile`). |
| `tools/maniac` | Harness CLI (`build`, `describe`, `start`, `do`, `look`, `play`, `log`, `stop`). |
| `tools/test` | Test suite entry point. |
| `tools/export-patches` | Regenerates `patches/` after changing upstream code. |
| `patches/` | Our changes to ScummVM and ScummC, as `git format-patch` files. |
| `engine/agent_bridge/` | The bridge, compiled into ScummVM's SCUMM engine. |
| `harness/maniac/` | Python harness behind `tools/maniac`, the story layer (`story.py`, `storyc.py`, the ScummC standard library in `lib/`) and the asset pipeline (`assets.py`, `scene.py`, `charset.py`). |
| `tests/` | Test suite: unit tests and fixture games with playtests, a small one per feature (`knock-knock` and `greenhouse` are also the reference examples). |
| `docs/` | Game-making guide, protocol reference and development guide. |

Generated and git-ignored: `.cache/` (downloads), `build/` (sources, logs),
`toolchain/` (installed tools), `runs/` (game sessions: logs, screenshots, saves),
`games/` (a place for your own games, if you want them inside the checkout).

## Documentation

* [docs/making-games.md](docs/making-games.md) – how a game is put together:
  the story, generated assets (scenes, palettes, images, costumes, walkboxes,
  fonts, light), ScummC below the story, playtests and pitfalls.
* [docs/bridge-protocol.md](docs/bridge-protocol.md) – bridge commands, timing
  and input model, coordinates, playtest script syntax.
* [docs/development.md](docs/development.md) – how the bootstrap works, bumping
  dependencies, changing ScummVM/ScummC, adding bridge commands.
* [docs/todo.md](docs/todo.md) – what is planned between the roadmap's
  milestones.

## Roadmap

1. ~~A minimal original game produced end to end, with generated art~~
   ([Knock Knock](tests/fixtures/knock-knock)).
2. Asset pipeline: ~~palettes, room images, walk boxes, costumes, fonts,
   z-planes (actors walking behind scenery), translucent light and shadow,
   sound effects, music, rooms wider than the screen, voices with lip
   sync, actors smaller further back, colour cycling, room transitions and
   fades~~.
3. ~~A game description layer the agent edits, compiled to ScummC sources, with a
   standard library for verbs, inventory and dialogue~~ (`maniac.story`).
4. ~~Solvability checks on the puzzle graph and automated walkthroughs~~
   (`maniac solve`: dead ends fail the build; the engine check plays one
   move of each kind).
5. ~~Linux support~~ (x86_64 and aarch64; `tools/linux` runs it in Docker).

The steps in between are in [docs/todo.md](docs/todo.md).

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
* [Press Start 2P](https://fonts.google.com/specimen/Press+Start+2P) by
  CodeMan38 – the default game font (SIL Open Font License 1.1), downloaded from
  [google/fonts](https://github.com/google/fonts) at build time.
* *OpenQuest* by Michael Sheail, ported to ScummC, is used as a test fixture.
  It is downloaded with ScummC at build time and is not part of this repository.

Maniac Machines is not affiliated with or endorsed by LucasArts, Disney or the ScummVM
project. Games made with it should be original works.

## License

[GPL-3.0-or-later](LICENSE). The engine-side code must be, since it is compiled
into ScummVM; the rest of the repository uses the same license for simplicity.
