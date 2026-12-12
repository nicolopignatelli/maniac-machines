# Developing the server

How to work on the server: its commands, its rules, how the toolchain is
built and tested. Run every command from `server/`. The rules for the whole
repository are in the [root AGENTS.md](../../AGENTS.md); making games is
[stash/making-games.md](stash/making-games.md).

## Commands

```sh
tools/bootstrap                     # build toolchain/ from deps.lock (idempotent)
tools/bootstrap --rebuild scummvm   # after editing engine/agent_bridge/
tools/test [lint|unit|FIXTURE...]   # Ruff, unit tests, build and replay tests/{engine,stash}/fixtures/*
tools/test --asan [FIXTURE...]      # fixtures on the engine built with AddressSanitizer
                                    # (tools/bootstrap --rebuild scummvm_asan first)
tools/maniac build PATH             # compile a game (assets.py, story.py, char, cost, scc, sld)
tools/maniac describe PATH          # a game's story.py at a glance
tools/maniac solve PATH [--check]   # can it be finished? walkthrough, dead ends; --check plays it in the session
tools/maniac voices PATH            # a story's lines: how each is voiced, its recording's name
tools/maniac start|do|look|play|log|stop   # start --music adlib|gm overrides the game's music
tools/maniac projects list|create NAME   # the projects in the Studio's home (docs/studio.md)
tools/maniac serve [--home DIR]     # the Studio's server, for the app; links the home for agents
tools/export-patches scummvm|scummc|espeak-ng # after committing changes in build/src/<name>-<ver>/
tools/linux tools/bootstrap|tools/test   # the same on Linux, in Docker (own toolchain volume)
```

## Rules

* **Vendor everything.** Every input is pinned in `deps.lock` (version, URL,
  sha256) and built by `tools/bootstrap`, for every platform (macOS arm64,
  Linux x86_64 and aarch64). Nothing comes from the host beyond the
  [host requirements](#host-requirements): no Homebrew, no system Python.
  Bundled third-party material (fonts, ...) is pinned together with its
  license.
* **Fix problems with tooling, not workarounds.** If an upstream tool gets in
  the way, patch it (see below); if the agent can't observe or do something,
  extend the bridge or the server.
* **Upstream changes live in `patches/`, our own engine code in `engine/`.**
  They are commits in `build/src/<name>-<version>/` exported with
  `tools/export-patches`. Keep patches small and focused; put logic in
  `engine/agent_bridge/`.
* **Input goes through the bridge's queue.** Input injected through the
  bridge is queued one action per frame; clicks hover for a frame first.
  Don't bypass the queue.
* **Check what is seen and heard through the bridge.** Rendering through
  `drawn`, `pixel`, `text` (see
  [bridge-protocol.md](bridge-protocol.md#what-is-on-screen)), sound through
  `sounds`, sound events and `audio`
  ([what is heard](bridge-protocol.md#what-is-heard)), pinned down in
  playtests. If something can only be checked by looking at a screenshot or
  listening to a recording, that is a gap: extend the bridge. Screenshots
  and recordings remain for judging the art.
* **Game assets are generated from code** (`assets.py` using
  `maniac.engine.resources.assets`) or shipped as files in the game directory; nothing is
  borrowed from example or test fixtures.
* **Changes come with tests** ([tests/README.md](../tests/README.md#what-goes-where)):
  unit tests for logic and file formats, a fixture playtest for behaviour
  across the whole pipeline, in a small fixture of the feature's own rather
  than in Knock Knock or Greenhouse.

## The package's parts

`src/maniac/` has parts, listed in its `__init__.py` with what each may
import:

* `engine/`, game-agnostic ([engine.md](engine.md)): `resources/` (SCUMM's
  formats), `build/` (a game's ScummC and resources to game data, on the
  interface in `build/lib/`; the files a build leaves beside the data) and
  `runtime/` (sessions, the bridge client, names, the driver, playtests,
  the `look` summary). It never imports the stash, and it never runs eSpeak
  NG, which is a Studio utility.
* `stash/`: what describes or reasons about a game, kept working until the
  Studio's domains take it over ([stash/making-games.md](stash/making-games.md)):
  the story model and its compiler, scenes, voices, the solver and its
  engine check, and `compile_game`, which turns a game directory into the
  engine's build input.
* `projects/`: the games made in the Studio, a domain in the Studio's
  shape ([studio.md](studio.md)): its model, its files, the use cases
  (`services.py`, which the command line uses too) and what the server
  serves of it (`routes.py`, `events.py`).
* `studio/`: the Studio ([studio.md](studio.md)): its home, with the links
  agents need, and its server, putting the domains together for the app:
  the HTTP app, live updates.
* `toolchain.py`: where the vendored tools are, for the engine and the stash.
* `__main__.py`: the command line.

`tests/repository/test_repository.py` checks that each part imports only
what it may, and that games import only their API (`maniac.ENGINE_GAME_API`
for the engine's test games, `maniac.STASH_GAME_API` for the stash's); a new
module goes into one of the parts.

The interface is the engine's: what every game shares belongs there, in
ScummC (`engine/build/lib/maniac.scc`), configured per game through
`game.sch` and the hooks a game gives it. The stash's story compiler
(`stash/storyc.py`) writes a game's ScummC on it from the story model
(`stash/story.py`, plain data). Behaviour belongs in the interface when
every game shares it, in the compiler when it follows from a story.

Checks follow the same split: checks on compiled data belong in ScummC (a
patch, like the z-plane size check), checks on resource conventions in the
engine (`maniac.engine.resources.assets.check_costume`), which a build
reports as warnings.

## Host requirements

The toolkit runs on macOS on Apple Silicon and on Linux (glibc) on x86_64
and aarch64. From the host it takes only the compiler and the operating
system's own SDK, which on Linux includes the development files of the
display and audio systems:

| | macOS | Linux |
|---|---|---|
| Compiler, `make` | Xcode Command Line Tools | `cc`, `c++`, `make` (Debian/Ubuntu: `build-essential`) |
| Tools | `curl`, `tar`, `git`, `shasum` (part of macOS) | `curl`, `tar`, `xz`, `git`, `sha256sum` |
| Windows and sound | Cocoa, CoreAudio (in the Command Line Tools' SDK) | X11, Wayland, EGL, xkbcommon, libdecor, ALSA, PulseAudio, PipeWire |

`tools/bootstrap` checks for these before building and names what is
missing. On Debian or Ubuntu the Linux list is:

```sh
sudo apt-get install build-essential ca-certificates curl git xz-utils \
    libx11-dev libxext-dev libxcursor-dev libxi-dev libxfixes-dev libxrandr-dev libxss-dev \
    libwayland-dev libegl-dev libxkbcommon-dev libdecor-0-dev \
    libasound2-dev libpulse-dev libpipewire-0.3-dev
```

SDL loads the display and audio libraries at run time, so the engine also
runs where they are missing, headless (the tests and agents' sessions need
no display). SDL is configured with exactly these and nothing else of the
host's, and the bootstrap fails if it left any of them out.

## Linux

`tools/linux` runs a command on Linux from any machine with Docker, in a
Debian container with the host requirements above (`tools/linux.Dockerfile`),
the whole checkout mounted at `/work` and `/work/server` as its working
directory:

```sh
tools/linux tools/bootstrap          # the Linux toolchain (a few minutes the first time)
tools/linux tools/test               # the tests on it
tools/linux                          # a shell
tools/linux --arch x86_64 tools/test # the other architecture, emulated (slow)
```

The container has no display; `xvfb-run` gives it a virtual one to try a
windowed session (`xvfb-run -a tools/maniac start GAME --window`). It runs
with an init process as PID 1 (`docker run --init`), as a Linux host has:
engines outlive `maniac start`, and an orphan nobody reaps would stay a
zombie, which the server takes for a running engine.

The container's `toolchain/`, `build/` and `runs/` are Docker volumes, one
set per architecture (`docker volume ls | grep maniac-server`), so they
don't replace the host's; downloads in `.cache/` are shared. On a Mac with
Apple Silicon the container runs aarch64 natively.

What differs between the platforms is the bootstrap (other binaries, other
host requirements), the compiler (gcc on Linux, clang on macOS; the bridge
is built with `-Werror`, and each warns about different things) and SDL's
drivers. The server and the games behave the same. So run the tests on
Linux after changing `tools/bootstrap`, `deps.lock`, a patch or the bridge,
not after every change. aarch64 is enough for that: x86_64 runs the same
code with its own binaries in `deps.lock`, and emulating it takes about an
hour, so it is tested only now and then.

A new or changed patch reaches a tree only when it is unpacked again: run
`tools/linux tools/bootstrap --reset scummvm` (or `scummc`), as on any
machine whose tree predates the patch.

## Bootstrap

`tools/bootstrap` builds these steps in order, each once:

| Step | What | How |
|---|---|---|
| `m4`, `bison` | ScummC's parser generator | autotools |
| `pkgconf` | lets ScummVM find our SDL3 | autotools, `pkg-config` symlink |
| `cmake` | needed to build SDL3 | official prebuilt binary |
| `zlib` | compression (saves, the GUI) for ScummVM | its configure, static |
| `sdl3` | ScummVM's backend | CMake, shared library; on Linux with the host's display and audio systems |
| `freetype` | TTF fonts for ScummC's `char` | autotools, static |
| `fluidlite` | the General MIDI synthesizer behind ScummVM's `fluidsynth` music driver (games with `music="gm"`) | CMake, static, SF3 through its bundled stb_vorbis |
| `espeak-ng` | eSpeak NG, the speech synthesizer that voices lines without a recording (`maniac.stash.voice`), with its voices and dictionaries in `share/espeak-ng-data` | CMake, static; no audio output, MBROLA or sonic (a patch keeps it from downloading sonic) |
| `python` | the server's runtime + every wheel in `deps.lock`: Pillow, Ruff, Starlette, uvicorn, sse-starlette, watchfiles and what they need | python-build-standalone, wheels from PyPI, then `pip check` |
| `fonts` | fonts games render charsets from, with their licenses | files from google/fonts at a pinned commit |
| `soundfonts` | the General MIDI SoundFont FluidLite plays (MuseScore General, MIT), with its license | files from MuseScore's download mirror |
| `scummc` | `scc sld cost char soun midi` + headers | ScummC's configure/make |
| `scummvm` | `scummvm` (SCUMM engine only) + data files | ScummVM's configure/make |
| `scummvm_asan` | `scummvm-asan`: the same engine with AddressSanitizer (optional, only with `--rebuild scummvm_asan`) | a git worktree of the scummvm tree, configured `--enable-asan` |

The script resets `PATH` to `toolchain/bin:/usr/bin:/bin:/usr/sbin:/sbin`,
clears compiler/linker environment variables, and points `PKG_CONFIG_LIBDIR`
at the toolchain, so a build can't accidentally pick up host libraries
(only the `sdl3` step also looks at the host's, for the display and audio
systems). ScummVM is configured with every optional library off except the
toolchain's.

Directories:

* `.cache/downloads/` – verified downloads (`NAME-VERSION-FILE`)
* `build/src/NAME-VERSION/` – extracted sources
* `build/stamps/` – `NAME.unpacked`, `NAME.built` markers
* `build/logs/NAME.log` – full output of each step (the last 40 lines are
  printed on failure)
* `toolchain/` – the install prefix (`bin/`, `lib/`, `share/scummvm/`,
  `share/scummc/include/`, `share/maniac/fonts/`, `share/espeak-ng-data/`,
  `opt/python`, `opt/cmake`)

Options:

```sh
tools/bootstrap                    # build what isn't built yet
tools/bootstrap --rebuild scummvm  # re-run a step's build (incremental make)
tools/bootstrap --reset scummc     # wipe a step's sources and rebuild from scratch
tools/bootstrap --print-hashes     # download everything, print sha256s
```

ScummVM's `configure` only re-runs when its arguments change (the arguments
are recorded in `.maniac-configure` in the source tree).

## Bumping a dependency

`deps.lock` has a row per input: name, version, platform, sha256 and URL.
Sources are for platform `any`; binaries (Python, the wheels, CMake) have
one row per platform (`macos-arm64`, `linux-x86_64`, `linux-aarch64`), all
at the same version, which `tests/repository/test_repository.py` checks.

1. Edit the entries in `deps.lock`: version, URLs, and set sha256 to `-`.
2. `tools/bootstrap --print-hashes` (it downloads every platform's files),
   copy the new hashes into `deps.lock`.
3. `tools/bootstrap --reset NAME` and fix any patch that no longer applies
   (see below), then `tools/test`, and the same on Linux (`tools/linux`).

For ScummVM and ScummC the URL is a GitHub archive of a specific commit; the
version column is informational.

## Changing ScummVM, ScummC or eSpeak NG

Their source trees under `build/src/` are git repositories: the pristine
upstream code is tagged `upstream`, and each file in `patches/` is one commit
on top (applied with `git am`). To change a patch or add one:

```sh
cd build/src/scummvm-2026.4.0
# edit, then either amend an existing patch commit...
git commit --amend            # (or an interactive fixup of an older one)
# ...or add a new one with a descriptive message
git commit -am "SCUMM: Explain what and why"
cd -
tools/export-patches scummvm  # rewrites patches/scummvm-*.patch (or scummc, espeak-ng)
tools/bootstrap --rebuild scummvm
```

Commit messages become the patch descriptions, so explain *why*.

## Working on the agent bridge

The engine knows the bridge only as an *observer*: our ScummVM patch adds
`engines/scumm/observer.h`, an interface the engine calls at a few points
(start of init, each frame, talk, printed text, room entered, saves and
loads, sounds started and stopped), and has its
`module.mk` include the object list in `engine/agent_bridge/module.mk`.
`tools/bootstrap` links each file of `engine/agent_bridge/` into
`engines/scumm/agent_bridge/` of the tree (a real directory, so build output
stays out of this repository), so after editing them:

```sh
tools/bootstrap --rebuild scummvm   # recompiles the bridge and relinks (seconds)
tools/test
```

The bridge's files, by job:

| File | Job |
|---|---|
| `agent_bridge.{h,cpp}` | Lifetime, the frame loop and time control, idleness (the camera at rest included), events, error and warning handling |
| `agent_bridge_commands.h` | The command table: names, arguments with their kinds, reply fields |
| `bridge_commands.cpp` | Argument checking, dispatch, `help`, one handler per command |
| `bridge_transport.cpp` | The socket: clients, command lines in, JSON lines out |
| `bridge_state.cpp` | Game state: actors, objects, verbs, inventory, scripts, the camera |
| `bridge_screen.cpp` | What is on screen: layers, pixels, text, palette |
| `bridge_input.cpp` | Input queued the way a player's arrives |
| `bridge_sound.cpp` | What is heard: the sounds playing, mixing each frame's sound, `audio`, `record` |
| `bridge_png.cpp` | Screenshots |
| `bridge_json.h` | `JsonWriter`: all JSON is built with it, never by hand |
| `bridge_util.{h,cpp}` | Shared helpers: command-line tokens, numbers, SCUMM text as plain text |

Sound is mixed by the bridge in stepped sessions: another patch makes the
SDL backend open no audio device when `SCUMM_AGENT_MIXER=manual` is set
(`maniac start` sets it for stepped sessions), and after each frame the
bridge calls the mixer for as many samples as the frame lasts in game time.
So sound keeps pace with the game however fast it is stepped, and the bridge
can measure it (see
[What is heard](bridge-protocol.md#what-is-heard)).

The bridge is a `friend` of `ScummEngine`, so it can read engine state
directly. It is compiled with `FORBIDDEN_SYMBOL_ALLOW_ALL` because it uses
POSIX sockets and stdio, and with `-Werror`: ScummVM's own code may warn,
the bridge's may not.

To add a command:

1. Declare it in `agent_bridge_commands.h`: its handler, its arguments
   (`NAME:kind`, `[NAME:kind]`, `[word]`), its reply fields and what it does.
   Arguments are checked before the handler runs.
2. Write the handler in `bridge_commands.cpp` (reply with `reply()` /
   `replyError()`; input must go through `queueAction()` so it is released
   one action per frame).
3. Add its row to the command table in `docs/bridge-protocol.md`;
   `tests/engine/unit/test_protocol.py` fails until the two agree. An argument of
   kind `object`, `verb`, `var` or `bitvar` takes names in `tools/maniac`
   with no change to the Python.
4. Changing what a client must understand? Bump `kBridgeProtocol` and
   `maniac.engine.runtime.bridge.PROTOCOL` together.
5. Cover it in a fixture playtest under `tests/engine/fixtures/` (see `tests/README.md`).

## Testing

```sh
tools/test                 # everything
tools/test lint            # Ruff on all Python
tools/test unit            # unit tests only (seconds)
tools/test knock-knock     # one fixture game
```

Memory errors in the engine (an overflow corrupting the heap) show up as
crashes now and then, far from their cause. To find them, build the engine a
second time with AddressSanitizer and run the fixtures on it:

```sh
tools/bootstrap --rebuild scummvm_asan   # toolchain/bin/scummvm-asan (a few minutes)
tools/test --asan                        # every fixture on it; or name some
```

A fixture fails when its engine log has an AddressSanitizer report, which
names the faulty access and where the memory came from. Do this after
changing the engine patches or the bridge, and when a test fails only now and
then. (Its first run found three overflows, all from game data ScummC wrote
for small games; see `patches/scummc-*`.) `MANIAC_ENGINE=scummvm-asan` makes
any `tools/maniac start` use it.

Ruff (pinned in `deps.lock`, installed into the toolchain's Python) lints
every Python file with the rules in `ruff.toml`; `toolchain/bin/ruff check
--fix .` applies its safe fixes. Repository conventions no tool checks by
itself, such as the SPDX header on every source file, are unit tests in
`tests/repository/test_repository.py`.

Unit tests (`tests/engine/unit/`, `tests/stash/unit/`, `tests/projects/unit/`,
`tests/studio/unit/`) cover logic and file formats, checking our writers
against ScummC's own tools and data; the Studio's run the command line as
agents do and the server on a port of its own, with a subscriber to its live
updates. Fixture
games (`tests/engine/fixtures/`, `tests/stash/fixtures/`) are
built, started headless and replayed through their `playtest.txt`, exercising
the whole pipeline. `tests/README.md` explains how to add either.

## Troubleshooting

* **Build step failed** – read `build/logs/NAME.log`.
* **Engine exited or crashed** – `tools/maniac log` shows the engine's output
  for the current session (also in `runs/current/engine.log`). Script errors
  are reported as `{"event":"fatal",...}` instead of opening ScummVM's
  debugger.
* **Headless rendering errors** – headless sessions must use the software
  surface renderer; `maniac start` configures it (see the protocol doc).
* **Socket path too long** – Unix socket paths are capped (104 bytes on
  macOS, 108 on Linux); `maniac` uses `/tmp/maniac-UID-RANDOM.sock`.
* **Missing host requirements** – `tools/bootstrap` lists them with the
  Debian/Ubuntu package that has each (see [Host requirements](#host-requirements)).
