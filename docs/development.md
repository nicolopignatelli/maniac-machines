# Development guide

## Principles

* **Vendor everything.** Every input is pinned in `deps.lock` (version, URL,
  sha256) and built by `tools/bootstrap`. Don't rely on Homebrew, system
  Python or other host tools beyond the Xcode Command Line Tools, `curl`,
  `tar`, `git` and `shasum`.
* **Fix problems with tooling, not workarounds.** If an upstream tool gets in
  the way, patch it (see below); if the agent can't observe or do something,
  extend the bridge or the harness.
* **Upstream changes live in `patches/`, our own engine code in `engine/`.**
  Keep patches small and focused; put logic in `engine/agent_bridge/`.

## The harness's layers

`harness/maniac/` is one package with layers, listed in its `__init__.py`:
`base` (paths, the symbol table format), `authoring` (`assets`, `charset`:
what games' asset scripts use), `build`, `runtime` (sessions, the bridge
client, names, the driver, playtests, the `look` summary) and the `cli`. A
module imports only from its own layer and the ones it builds on; authoring
and runtime never import each other. Games depend only on `maniac.assets`,
the playtest language and the `tools/maniac` command line, so everything else
can change without breaking them. `tests/unit/test_repository.py` checks
both; a new module needs a layer in `maniac.LAYERS`.

Checks follow the same split: checks on compiled data belong in ScummC (a
patch, like the z-plane size check), checks on asset conventions in the
authoring layer (`maniac.assets.check_costume`), which `maniac build` reports
as warnings.

## Bootstrap

`tools/bootstrap` builds these steps in order, each once:

| Step | What | How |
|---|---|---|
| `m4`, `bison` | ScummC's parser generator | autotools |
| `pkgconf` | lets ScummVM find our SDL3 | autotools, `pkg-config` symlink |
| `cmake` | needed to build SDL3 | official prebuilt binary |
| `sdl3` | ScummVM's backend | CMake, shared library |
| `freetype` | TTF fonts for ScummC's `char` | autotools, static |
| `python` | harness runtime + Pillow, Ruff | python-build-standalone, wheels from PyPI |
| `fonts` | fonts games render charsets from, with their licenses | files from google/fonts at a pinned commit |
| `scummc` | `scc sld cost char soun midi` + headers | ScummC's configure/make |
| `scummvm` | `scummvm` (SCUMM engine only) + data files | ScummVM's configure/make |

The script resets `PATH` to `toolchain/bin:/usr/bin:/bin:/usr/sbin:/sbin`,
clears compiler/linker environment variables, and points `PKG_CONFIG_LIBDIR`
at the toolchain, so a build can't accidentally pick up host libraries.

Directories:

* `.cache/downloads/` – verified downloads (`NAME-VERSION-FILE`)
* `build/src/NAME-VERSION/` – extracted sources
* `build/stamps/` – `NAME.unpacked`, `NAME.built` markers
* `build/logs/NAME.log` – full output of each step (the last 40 lines are
  printed on failure)
* `toolchain/` – the install prefix (`bin/`, `lib/`, `share/scummvm/`,
  `share/scummc/include/`, `share/maniac/fonts/`, `opt/python`, `opt/cmake`)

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

1. Edit the entry in `deps.lock`: version, URL, and set sha256 to `-`.
2. `tools/bootstrap --print-hashes`, copy the new hash into `deps.lock`.
3. `tools/bootstrap --reset NAME` and fix any patch that no longer applies
   (see below), then `tools/test`.

For ScummVM and ScummC the URL is a GitHub archive of a specific commit; the
version column is informational.

## Changing ScummVM or ScummC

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
tools/export-patches scummvm  # rewrites patches/scummvm-*.patch
tools/bootstrap --rebuild scummvm
```

Commit messages become the patch descriptions, so explain *why*.

## Working on the agent bridge

`engine/agent_bridge/agent_bridge.{h,cpp}` are symlinked into
`engines/scumm/` of the ScummVM tree, so after editing them:

```sh
tools/bootstrap --rebuild scummvm   # recompiles the bridge and relinks (seconds)
tools/test
```

The bridge is a `friend` of `ScummEngine`, so it can read engine state
directly. It is compiled with `FORBIDDEN_SYMBOL_ALLOW_ALL` because it uses
POSIX sockets and stdio.

To add a command:

1. Implement it in `AgentBridge::execute()` (reply with `reply()` /
   `replyError()`; input must go through `queueAction()` so it is released one
   action per frame).
2. Add it to `kHelp` and document it in `docs/bridge-protocol.md`.
3. If useful, add a harness convenience in `harness/maniac/` and an
   assertion in playtest scripts.
4. Cover it in a fixture playtest under `tests/fixtures/` (see `tests/README.md`).

## Testing

```sh
tools/test                 # everything
tools/test lint            # Ruff on all Python
tools/test unit            # unit tests only (well under a second)
tools/test knock-knock     # one fixture game
```

Ruff (pinned in `deps.lock`, installed into the toolchain's Python) lints
every Python file with the rules in `ruff.toml`; `toolchain/bin/ruff check
--fix .` applies its safe fixes. Repository conventions no tool checks by
itself, such as the SPDX header on every source file, are unit tests in
`tests/unit/test_repository.py`.

Unit tests (`tests/unit/`) cover logic and file formats, checking our writers
against ScummC's own tools and data. Fixture games (`tests/fixtures/`) are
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
* **Socket path too long** – macOS limits Unix socket paths to 103 bytes;
  `maniac` uses `/tmp/maniac-UID-RANDOM.sock`.
