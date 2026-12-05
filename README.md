# Maniac Machines

*SCUMM once stood for "Script Creation Utility for Maniac Mansion".
This is the Script Creation Utility for Maniac **Machines**.*

A toolkit that lets an AI agent build **original point-and-click adventure
games that run on the real SCUMM engine** — compiled to SCUMM v6 bytecode with
[ScummC](https://github.com/AlbanBedel/scummc) and played, tested and inspected
in a purpose-built [ScummVM](https://www.scummvm.org/).

> **Status: early and experimental.** The toolchain and the agent control loop
> work end to end on an existing ScummC example game. The game-authoring layer
> (game description → scripts and assets) is the next milestone. Only macOS on
> Apple Silicon is supported so far.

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
 game sources (.scc, images, sounds) ──> ScummC: scc, sld, cost, char, soun
```

* **Toolchain** – `tools/bootstrap` builds everything from pinned, checksummed
  sources (`deps.lock`) into `toolchain/`, with `PATH` reset so nothing leaks in
  from the host (no Homebrew, no system Python).
* **Engine** – ScummVM with only the SCUMM engine, plus two small patches
  (`patches/`): ScummC games get their own `scummc6` game id, and the engine
  gets hooks for the bridge (`engine/agent_bridge/`).
* **Harness** – `tools/maniac` starts a game session (headless or in a window)
  and sends bridge commands; playtest scripts assert on rooms, inventory,
  variables and dialogue.

## Requirements

* macOS on Apple Silicon
* Xcode Command Line Tools (`xcode-select --install`)
* ~2.2 GB of disk for downloads, sources and the built toolchain

Everything else is downloaded and built by `tools/bootstrap`.

## Quick start

```sh
tools/bootstrap       # build the toolchain (first run takes a few minutes)
tools/test            # build ScummC's OpenQuest example and playtest it headless
```

Drive a game yourself:

```sh
tests/build-openquest.sh
tools/maniac start build/games/scummc-examples/openquest   # add --window --realtime to watch
tools/maniac do "click 160 100" "wait_idle 5000"           # skip the title, play the intro
tools/maniac look                                          # screenshot + state + new dialogue
tools/maniac do "click_verb 9" "click_object 34" "wait_idle"
tools/maniac stop
```

`look` prints a compact summary such as:

```
frame 1839  room 7  ego #4 at (115,120)  idle=True userput=1 cutscene=0 talking=False
objects in room (id name state screen[x,y,w,h]):
    36 cabinet                  st=0 [128, 72, 32, 24]
    34 plant                    st=1 [104, 48, 24, 56]
    ...
verbs: 5:Give, 6:Pick up, 7:Use, 8:Open, 9:Examine, 10:Smell, 11:Talk to[dim], 12:Move, ...
inventory: 24:scanner
events since last check:
  [1771] Commander Zif: Keep me updated, ensign.
screenshot: runs/<session>/shots/0001.png
```

## Repository layout

| Path | Contents |
|---|---|
| `deps.lock` | Every third-party input, pinned by version, URL and sha256. |
| `tools/bootstrap` | Builds the toolchain into `toolchain/`. |
| `tools/maniac` | Harness CLI (`start`, `do`, `look`, `play`, `log`, `stop`). |
| `tools/test` | Test suite entry point. |
| `tools/export-patches` | Regenerates `patches/` after changing upstream code. |
| `patches/` | Our changes to ScummVM and ScummC, as `git format-patch` files. |
| `engine/agent_bridge/` | The bridge, compiled into ScummVM's SCUMM engine. |
| `harness/maniac/` | Python harness behind `tools/maniac`. |
| `tests/` | Example-game build script and playtest scripts. |
| `docs/` | Protocol reference and development guide. |

Generated and git-ignored: `.cache/` (downloads), `build/` (sources, logs),
`toolchain/` (installed tools), `runs/` (game sessions: logs, screenshots, saves).

## Documentation

* [docs/bridge-protocol.md](docs/bridge-protocol.md) – bridge commands, timing
  and input model, coordinates, playtest script syntax.
* [docs/development.md](docs/development.md) – how the bootstrap works, bumping
  dependencies, changing ScummVM/ScummC, adding bridge commands.

## Roadmap

1. A minimal original game produced end to end by an agent (one room, one
   actor, one object), with generated art.
2. Asset pipeline: palettes, room images and z-planes, walk boxes, costumes and
   fonts — without ScummC's GTK editors.
3. A game description layer the agent edits, compiled to ScummC sources, with a
   standard library for verbs, inventory and dialogue.
4. Solvability checks on the puzzle graph and automated walkthroughs.
5. Linux support.

## Credits

* [ScummVM](https://www.scummvm.org/) – the engine we build on (GPL-3.0-or-later).
* [ScummC](https://github.com/AlbanBedel/scummc) by Alban Bedel and contributors – the SCUMM compiler (GPL-2.0-or-later).
* [SDL](https://libsdl.org/), [FreeType](https://freetype.org/),
  [python-build-standalone](https://github.com/astral-sh/python-build-standalone),
  [Pillow](https://python-pillow.org/), GNU m4 and Bison, pkgconf, CMake.
* *OpenQuest* by Michael Sheail, ported to ScummC, is used as a test fixture.
  It is downloaded with ScummC at build time and is not part of this repository.

Maniac Machines is not affiliated with or endorsed by LucasArts, Disney or the ScummVM
project. Games made with it should be original works.

## License

[GPL-3.0-or-later](LICENSE). The engine-side code must be, since it is compiled
into ScummVM; the rest of the repository uses the same license for simplicity.
