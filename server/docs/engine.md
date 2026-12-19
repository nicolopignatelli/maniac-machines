# The engine

`maniac.engine` builds point-and-click games into SCUMM v6 data and runs
them in our ScummVM, where the agent bridge plays and observes them. It is
game-agnostic: it knows SCUMM, not stories. What a game is about (its plot,
characters, puzzles) is decided elsewhere and reaches the engine as ScummC
and resources; today the stash's compiler writes them from a `story.py`
([stash/making-games.md](stash/making-games.md)), and the engine's own test
games are written by hand (`tests/engine/fixtures/`).

```
game directory (ScummC, resources) ──build──> game data ──session──> ScummVM + agent bridge
                  ▲                                                       │
   generated resources and ScummC, from a caller                playtests, the bridge protocol
```

Every game the engine builds runs on **the interface**: verbs and the
sentence line, the inventory, dialogue lines, cutscenes, the camera, fades
and the end of the game, written once in ScummC (`build/lib/`). A game
configures it and adds its own verbs; it never replaces it.

## A game

A game is a directory of ScummC sources and the resources they name; the
files it holds, and what a caller may add to the output directory before
the build, are listed in `build/pipeline.py`. The smallest whole game is
[tests/engine/fixtures/scaling](../tests/engine/fixtures/scaling): one room,
one object, one verb.

## The interface

The interface is in two parts, each two files in
`src/maniac/engine/build/lib/`. Its **machinery** (`maniac.sch`, what it and
a game share; `maniac.scc`, how it works) turns clicks into sentences and
runs them, and keeps track of what is under the pointer, of the player's
items and of the lines a dialogue offers: the same in every game. Its
**presentation** shows all of that, the verbs, the sentence, the items and
the lines: a `room Ui` whose scripts the machinery calls when something
changes (`maniac.sch` lists them and when). The engine has one, the default
presentation (`default.sch`, `default.scc`); a game that declares its own
`room Ui` in its sources is built with that one instead (the `own-ui` test
game). A game meets the interface in three places:

* **`game.sch`**, the game's header: it includes `maniac.sch` and its
  presentation's header, defines the constants they read and declares the
  game's own verbs, actors, variables and rooms.
  `maniac.engine.build.interface` lists the constants with their defaults,
  and its `write_header()` writes the file.
* **Hooks**: scripts of the game's own the interface calls (`HOOK_*` in
  `maniac.sch`), given with `Lib::hook()` before `Lib::start()`. The room
  whose `main(int bootParam)` script starts the game sets up the screen,
  the charset and the actors, sets `VAR_EGO`, gives its hooks, then calls
  `Lib::start()` before its first `startRoom`.
* **`Lib` scripts** the game calls: dialogue, the camera, fades, showing the
  interface, the end of the game.

Objects answer verbs with their own `verb(...)` handlers, as in any ScummC
game; the interface walks the player to them first. The test games in
`tests/engine/fixtures/` each show a part of the interface in use
(`dialogue-scroll`, `transitions`, `scrolling`, `right-click`, `own-ui`, ...).

### Text

A game's sources are UTF-8, and its text goes into its data in one code
page, the same for every game: Windows-1252, but for the three characters
the engine can't take at their own bytes (`maniac.engine.resources.text`).
A SCUMM charset draws by byte, so the build, the charsets and the bridge
all go by that code page (the `text` test game). One code page keeps a
game's fonts, its text and what the bridge reads of it in step, with no
choice to make per game; a game in a language it doesn't cover needs the
Studio to grow another.

### When the player has control

The bridge's `idle` (`wait_idle`, `expect idle`) goes by how the interface
is scripted: no cutscene runs, input is on, nobody talks, no sentence is
pending, the player's actor stands still and the camera doesn't move (see
[bridge-protocol.md](bridge-protocol.md)). A game keeps to it by waiting
for its own lines (`waitForMessage()`) and turning input off only in
cutscenes.

## Resources, building, running

Each part's docstrings say what it does and how to call it:

* `maniac.engine.resources`: SCUMM's own formats written from code, one
  module per kind (`assets`, `charset`, `text`, `sound`, `music`, `lipsync`).
* `maniac.engine.build.pipeline`: `prepare()` then `build()`, a game
  directory to game data, `symbols.json` and the voices; a failing step
  raises `BuildError` with the tool's output.
* `maniac.engine.runtime`: `session` starts and stops the engine on a built
  game, `driver` talks to its bridge by the game's names, `playtest`
  replays a playtest. The bridge's commands and events are in
  [bridge-protocol.md](bridge-protocol.md); the command line on top of all
  this is `tools/maniac --help`.
