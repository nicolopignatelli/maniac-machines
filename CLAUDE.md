# Maniac Machines – notes for coding agents

Toolkit for agents to build original SCUMM v6 adventure games (ScummC compiler +
our own ScummVM with an agent bridge). Games are described in Python
(`story.py` with `maniac.story`, `assets.py` with `maniac.assets`) and compiled
to ScummC on a standard library (`harness/maniac/lib/`). Start with README.md, then
docs/making-games.md (making games), docs/development.md (working on the
toolkit) and docs/bridge-protocol.md; planned work is in docs/todo.md.

## Commands

```sh
tools/bootstrap                     # build toolchain/ from deps.lock (idempotent)
tools/bootstrap --rebuild scummvm   # after editing engine/agent_bridge/
tools/test [lint|unit|FIXTURE...]   # Ruff, unit tests, build and replay tests/fixtures/*
tools/test --asan [FIXTURE...]      # fixtures on the engine built with AddressSanitizer
                                    # (tools/bootstrap --rebuild scummvm_asan first)
tools/maniac build PATH             # compile a game (assets.py, story.py, char, cost, scc, sld)
tools/maniac describe PATH          # a game's story.py at a glance
tools/maniac solve PATH [--check]   # can it be finished? walkthrough, dead ends; --check plays it in the session
tools/maniac voices PATH            # a story's lines: how each is voiced, its recording's name
tools/maniac start|do|look|play|log|stop   # start --music adlib|gm overrides the game's music
tools/export-patches scummvm|scummc|espeak-ng # after committing changes in build/src/<name>-<ver>/
tools/linux tools/bootstrap|tools/test   # the same on Linux, in Docker (own toolchain volume)
```

## Rules

* Never install host packages (no `brew install`, no system Python). New
  dependencies go into `deps.lock` with a sha256 and a `tools/bootstrap` step,
  for every platform (macOS arm64, Linux x86_64 and aarch64). The only host
  inputs are those in docs/development.md#host-requirements.
* When something blocks you, fix it with tooling (a patch, a bridge command, a
  harness feature) rather than working around it.
* Upstream changes are commits in `build/src/<name>-<version>/` exported to
  `patches/`; engine logic belongs in `engine/agent_bridge/`.
* Input injected through the bridge is queued one action per frame; clicks
  hover for a frame first. Don't bypass the queue.
* Game assets are generated from code (`assets.py` using `maniac.assets`) or
  shipped as files in the game directory; nothing is borrowed from example or
  test fixtures. Bundled third-party material (fonts, ...) is pinned in
  `deps.lock` together with its license.
* Check rendering through the bridge (`drawn`, `pixel`, `text`; see
  docs/bridge-protocol.md#what-is-on-screen) and pin it down in playtests.
  If something can only be checked by looking at a screenshot, that is a gap
  in the harness: extend the bridge. Screenshots remain for judging the art.
  Sound likewise: `sounds`, sound events and `audio` (see
  docs/bridge-protocol.md#what-is-heard); recordings are for the ear.
* Toolkit changes come with tests (tests/README.md#what-goes-where): unit
  tests for logic and file formats, a fixture playtest for behaviour across
  the whole pipeline, in a small fixture of the feature's own rather than
  in Knock Knock or Greenhouse.
* Games are user data and live outside the repository (`games/` in the
  checkout is git-ignored); fixture games for tests live in `tests/fixtures/`.
* Every source file carries a GPL-3.0-or-later SPDX header.
* Games created with this toolkit must be original: no recreations of existing
  games, characters or art.
