# Maniac Machines – notes for coding agents

This repository is the Maniac Machines Studio, for making original SCUMM v6
adventure games together with a coding agent. It has two pieces, each with
its own stack, dependencies, tools and tests:

* `server/` – the headless Studio: its home (where projects live and agents
  work, with a command line), its server (the app's backend), the toolchain,
  the SDK games are written with, the build, the solver and the runtime that
  plays games through the engine's agent bridge. `server/home/AGENTS.md` is
  not for you here: it is the guide the Studio gives agents in its home.
* `app/` – the GUI. It talks to the server only through the server's API,
  never its internals.

**Before changing anything under `server/`, read
[server/docs/development.md](server/docs/development.md).** It has the
commands (run them from `server/`) and the server's own rules.
**Before changing anything under `app/`, read [app/README.md](app/README.md).**

## Rules for the whole repository

* Vendor everything: never install host packages (no `brew install`, no
  system Python). Each piece pins its inputs, with checksums, in its own
  lockfile and builds them with its own tools.
* When something blocks you, fix it with tooling (a patch, a new command, a
  feature) rather than working around it.
* Changes come with tests, in the suite of the piece they change.
* Every source file carries a GPL-3.0-or-later SPDX header.
* Docs point, never repeat: what the code, a lockfile or the tree already
  says (formats, APIs, events, file lists, dependencies) is pointed to, not
  copied. Docs hold only what a reader needs and can't find there: what a
  piece is, how to run it, the decisions and their reasons.
* Games are user data and live outside the repository (`games/` in the
  checkout is git-ignored); test games live in the pieces' test suites.
* Games made with the Studio must be original: no recreations of existing
  games, characters or art.
