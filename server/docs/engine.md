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

A game directory holds:

| File | What it is |
|---|---|
| `game.sch` | The game's header: it configures the interface and declares the game's verbs, actors, variables and rooms (see [The interface](#the-interface)). |
| `*.scc` | ScummC: one room per file, its objects and scripts. One room's `main(int bootParam)` script is where the game starts. |
| `*.sch` | Other headers the `.scc` files share. |
| `*.scost` | Costume definitions (ScummC's `cost`). |
| `*.bmp`, `*.box`, `*.char`, `*.voc`, `*.wav`, `*.mid`, ... | Resources the scripts name. |

A caller may write more into the output directory before the build:
generated resources and ScummC, `game.sch` itself (the test games' `assets.py`
writes it with `write_header`), the game's settings (`game.json`, see
`build/settings.py`: what plays its music) and its voices' names
(`lines.json`, see `build/lines.py`). The smallest whole game is
[tests/engine/fixtures/scaling](../tests/engine/fixtures/scaling): one room,
one object, one verb.

## The interface

### game.sch

`game.sch` starts with `#include "maniac.sch"`, the interface's own header,
then defines the constants the interface reads, then declares the game's own
verbs, actors, variables and rooms. `maniac.engine.build.interface.header()`
and `write_header()` write it with a default for every constant a game
doesn't give:

| Constant | Default | What it is |
|---|---|---|
| `LAST_ACTION` | 1 | The last action verb: the game's own verbs are 2..`LAST_ACTION` (1 is Walk to). |
| `FIRST_BUTTON` | 2 | The first verb with a button (1 when Walk to has one). |
| `INV_SLOTS`, `INV_COLUMNS` | 0, 1 | Inventory slots shown, and how many side by side (0: no inventory). |
| `CHOICE_LINES` | 4 | Dialogue lines shown at once (at most 8). |
| `INV_VERB` | 0 | The verb a click on an item uses while none is picked. |
| `VIEW_HEIGHT` | 200 | The height of the room view; the interface is drawn below it. |
| `VERB_COLOR`, `RIGHT_COLOR` | 7, 15 | A verb button's colour, and the colour of the verb a right click would use. |
| `ITEMS_ROOM` | 0 | The room holding the objects the player can carry (0: none). |

ScummC's preprocessor knows `#include` and `#define` only, and a `#define`
takes the rest of its line: comments go on lines of their own.

The interface owns some verbs, so a game's numbers start after them: `WalkTo`
(1), `SentenceLine` (40), the inventory's slots and arrows (`InvSlot0`..,
`InvUp`, `InvDown`), the dialogue lines and their arrows (`Choice0`..,
`ChoiceUp`, `ChoiceDown`), and the hidden verbs naming prepositions ("with")
from `PREP_VERBS` (72).

### Starting

The game's `main` script sets up the screen, the charset and the actors,
sets `VAR_EGO`, gives the interface its hooks and starts it:

```c
Lib::hook(HOOK_SETUP_INTERFACE, setupInterface);
Lib::start();
startRoom(Lawn);
```

`Lib::start()` takes over the engine's input, sentence, inventory and
cutscene scripts, makes the interface's own verbs (`Lib::defaultInterface`:
Walk to with no button, the sentence line and the dialogue lines with their
arrows below the room view, the inventory's slots and arrows not yet
placed), then runs the game's `HOOK_SETUP_INTERFACE`, and turns input on.

### Hooks

Scripts of the game's own that the interface calls, given with
`Lib::hook(HOOK_..., script)` before `Lib::start()`. A hook answers in
`libResult`; one the game doesn't give has its default:

| Hook | Arguments | What it answers or does | Default |
|---|---|---|---|
| `HOOK_SETUP_INTERFACE` | | Create the game's verbs; place the interface's own where the game wants them. | nothing more |
| `HOOK_PREP_OF` | `vrb` | The hidden preposition verb of `vrb`: it takes a second object. | 0 |
| `HOOK_NEEDS_TARGET` | `vrb, obj` | 1 when `vrb` on the item `obj` waits for a second object. | 1 |
| `HOOK_ACTOR_HANDLES` | `vrb, act` | 1 when the actor `act` answers `vrb`. | 0 |
| `HOOK_ACTOR_VERB` | `vrb, act, objB` | The actor's answer. | nothing |
| `HOOK_DEFAULT_REPLY` | `vrb, objA, objB` | What the player says when nothing handles a sentence. | nothing |
| `HOOK_RIGHT_VERB` | `obj` | The verb a right click on `obj` uses. | `WalkTo` |

Objects answer verbs with their own `verb(...)` handlers, as in any ScummC
game; the interface walks the player to them first.

### What a game calls

| Script | What it does |
|---|---|
| `Lib::beginDialogue()`, `offer(id)`, `showChoices()`, `hideChoices()`, `endDialogue()` | A dialogue: offer each line (`offer` makes its verb current; give it its text with `setVerbName`), show them, wait while `chosenLine` is 0, act on it, offer again; `-1` means the player scrolled: offer the lines again. [tests/engine/fixtures/dialogue-scroll](../tests/engine/fixtures/dialogue-scroll) is one. |
| `Lib::cameraOn(act)`, `panTo(x, speed)`, `follow(act, speed)`, `cameraAt(x)` | The camera in rooms wider than the screen; callers wait while `panTo` and `follow` run. |
| `Lib::besideActor(act, target)` | Put `act` where walking to `target` leaves them. |
| `Lib::fade(r, g, b, frames)` | The screen's brightness by channel, over `frames` frames (it stays across rooms); callers wait while it runs. |
| `Lib::showInterface(show)` | Show or hide the verbs, sentence line and inventory. |
| `Lib::endGame()` | The game is over: the interface goes away, clicks do nothing more. |

Leaving a room for one that comes in with a screen effect needs the old
room left on screen for a frame: set `leavingRoom`, call `userPutOff()` and
`breakScript()` before `startRoom` (see
[tests/engine/fixtures/transitions](../tests/engine/fixtures/transitions)).

### When the player has control

The bridge's `idle` (`wait_idle`, `expect idle`) goes by how the interface
is scripted: no cutscene runs, input is on, nobody talks, no sentence is
pending, the player's actor stands still and the camera doesn't move (see
[bridge-protocol.md](bridge-protocol.md#idle)). A game keeps to it by
waiting for its own lines (`waitForMessage()`) and turning input off only
in cutscenes.

## Resources

`maniac.engine.resources` writes SCUMM's own formats from code:

* `assets`: palettes (with colour cycles and the shadow tables of
  translucent light), indexed BMPs, z-planes, walkboxes with their scales and
  names (named boxes become symbols), still costumes, `#define` headers,
  and drawing helpers (`sprite`, `paste`, `layout_floor`).
* `charset`: TrueType fonts rendered into SCUMM charsets.
* `sound`: sound effects, synthesized or read from WAV, written as VOC.
* `music`: tunes written as MIDI, and MIDI prepared for iMUSE.
* `lipsync`: when a voice's mouth is open, and the mouth times the engine
  reads (a voice is declared `voice NAME = { "LINE.voc", times... };`).

## Building

`maniac.engine.build.pipeline`:

* `prepare(game_dir, out_dir)` empties the output directory (keeping its
  saves) and copies the game's resources into it.
* `build(game_dir, out_dir, sources=None, states=None, settings=None)`
  compiles: charsets, costumes, sounds, every `.scc` (the game's, the
  `sources` a caller wrote, and the interface), then links the game data,
  `symbols.json` (the number of every name) and the voices. `states` names
  the states of objects in the symbol table; `settings` go into `game.json`.
  A failing step raises `BuildError` with the tool's output.

## Running

`maniac.engine.runtime.session.start(out_dir, runs)` starts the engine on a
built game, in a new run directory under `runs` named by the session's id;
several sessions may run at once, and `stop(session)` ends one. `drive(session)`
connects to its bridge and names things with the game's symbols; `play()`
replays a playtest. The bridge's commands and events are in
[bridge-protocol.md](bridge-protocol.md). `tools/maniac` keeps one session at
a time, the current one, in `runs/`.
