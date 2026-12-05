# Maniac Machines – notes for coding agents

Toolkit for agents to build original SCUMM v6 adventure games (ScummC compiler +
our own ScummVM with an agent bridge). Start with README.md, then
docs/development.md and docs/bridge-protocol.md.

## Commands

```sh
tools/bootstrap                     # build toolchain/ from deps.lock (idempotent)
tools/bootstrap --rebuild scummvm   # after editing engine/agent_bridge/
tools/test                          # build OpenQuest + headless playtest
tools/maniac start|do|look|play|log|stop
tools/export-patches scummvm|scummc # after committing changes in build/src/<name>-<ver>/
```

## Rules

* Never install host packages (no `brew install`, no system Python). New
  dependencies go into `deps.lock` with a sha256 and a `tools/bootstrap` step.
* When something blocks you, fix it with tooling (a patch, a bridge command, a
  harness feature) rather than working around it.
* Upstream changes are commits in `build/src/<name>-<version>/` exported to
  `patches/`; engine logic belongs in `engine/agent_bridge/`.
* Input injected through the bridge is queued one action per frame; clicks
  hover for a frame first. Don't bypass the queue.
* Every source file carries a GPL-3.0-or-later SPDX header.
* Games created with this toolkit must be original: no recreations of existing
  games, characters or art.
