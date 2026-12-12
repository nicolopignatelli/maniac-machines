# Tests

```sh
tools/test                 # lint, unit tests, then every fixture
tools/test lint            # Ruff on all Python (rules in ruff.toml)
tools/test unit            # unit tests only
tools/test knock-knock     # one fixture (several names may be given)
tools/test --asan          # fixtures on the AddressSanitizer engine (see docs/development.md)
```

`tools/test` exits 0 when everything passes. It needs a bootstrapped
toolchain.

## Layout

The engine's tests and the stash's are apart, as the code is
([docs/development.md](../docs/development.md#the-packages-parts)): the
engine's test games are ScummC, written by hand, and use nothing of the
stash.

| Path | What |
|---|---|
| `run.py` | The runner behind `tools/test`. |
| `fixture.py` | One fixture from build to playtest, `check.py` and, for a story, the solver's engine check, calling the `maniac` package; `run.py` runs it in a process of its own per fixture. |
| `engine/unit/` | `unittest` modules for the engine's logic and file formats that don't need a running engine, mostly named after the module they test (`test_game.py`, `test_playtest.py`, ...). |
| `engine/fixtures/NAME/` | The engine's test games: ScummC on the interface and resources, built by the engine alone. |
| `stash/unit/` | `unittest` modules for the story model, its compiler, scenes, voices and the solver. |
| `stash/fixtures/NAME/` | Games written as a `story.py`, built by the stash's compiler (`maniac.stash.compile`). |
| `projects/unit/` | Projects: names and ids, their files, listing and creating them (also with `maniac projects`, from several processes), the changes the live updates tell. |
| `studio/unit/` | The Studio: the home's links and which home a command acts on, and the server end to end, on a port of its own: the command line creates, a subscriber to the live updates sees it, the API lists it, and changes made to the files directly show too. |
| `repository/test_repository.py` | Repository conventions: the SPDX header on every source file, what each part of the package may import, and what games may import (see `src/maniac/__init__.py`). |
| `helpers/` | What unit tests share: stand-ins for a running game (`fakes.py`: a symbol table, a fake bridge), the bridge's command table as `help` reports it (`protocol_spec.py`), independent decoders for charset, walkbox, indexed BMP and index files to compare our output with ScummC's (`scumm_formats.py`). |

## Unit tests

Plain standard-library `unittest`, run with the toolchain's Python, the
`maniac` package and `helpers/` on the import path. Where a resource writer
replaces one of ScummC's tools, the test compares the two: `make_charset`
against `char` on the same font, `write_boxes` against a box file saved by
ScummC's box editor (shipped with ScummC's sources). `save_zplane` is checked
by reading the BMP's palette indices directly, as ScummC does. The story
compiler is tested on the code it writes and on the mistakes it reports
(`test_story.py`); whether that code behaves is for the fixtures. The
solver's model, search, dead ends and kinds of move are tested on small
stories that need no scenes (`test_solve.py`); whether the engine plays as
the model says is for the stash fixtures' solver check. Tests that need the
toolchain skip themselves when it isn't bootstrapped.

## Fixture games

Each directory in `engine/fixtures/` and `stash/fixtures/` with a
`playtest.txt` is a test (their names are unique across both):

1. **Build** into `build/tests/NAME/`. An engine game: the engine prepares
   the output directory, the fixture's `assets.py` (if any) writes generated
   resources and `game.sch` into it, and the engine builds. A stash game:
   `maniac.stash.compile` does the same from its `story.py`.
2. **Start** it headless and frame-stepped, in a session under
   `build/tests/runs/`.
3. **Replay** `playtest.txt`; any failed expectation fails the test, and its
   output is shown.
4. **Check**, if the fixture has a `check.py`: it runs on the same session,
   whose run directory is its argument, and may use the server's internals,
   for checks a playtest can't express (comparing the whole shadow table with
   `maniac.engine.resources.assets.shadow_table`, say).
5. **Solve**, for a stash game: it starts again and runs the solver's engine
   check (see
   [stash/making-games.md](../docs/stash/making-games.md#can-it-be-finished-the-solver)),
   one move of each kind played and compared with the solver's model.

The engine's:

| Fixture | Covers |
|---|---|
| `scaling` | A walkbox with a `Scale`: the player smaller up a path, full size again on the lawn. The smallest whole game: one room, one object, one verb. |
| `scrolling` | A room wider than the screen: the camera following the player by single pixels and stopping at the room's edges, a cutscene panning to an actor and back (the interface's camera scripts), `approach`, regions in room coordinates, the camera after loading a save. |
| `cycles` | Colour cycles: their speed and direction, stopped and started by the game, staying stopped across visits and saves. |
| `transitions` | Room transitions step by step (`during`): an iris, a room pushing the last one out, dissolves; the interface's fades frame by frame, their level carried across rooms and brought back by saves. |
| `music` | General MIDI (the game's settings): a tune per room, looping, switching at the door and after loading a save. |
| `voices` | Lines spoken from recordings, named by `lines.json`, and the speaker's mouth moving with the recording, frame by frame (`maniac.engine.resources.lipsync`). |
| `right-click` | The interface's hooks: each kind of thing's verb on a right click (Talk to, Walk to through an exit, Pick up, Open, Look at, an item's own), shown highlighted under the pointer, a right click replacing a half-built sentence; the inventory, a second object after "with". |
| `dialogue-scroll` | A dialogue with more lines than the interface shows: the arrows beside them, scrolling a line at a time, `choose` scrolling to a line. |
| `depth` | `maniac.engine.resources.assets.layout_floor` against the engine: two props at different depths, nested z-planes, an actor moved behind, between and in front of them. |
| `light` | `maniac.engine.resources.assets.shadow_table` against the engine: a translucent actor over colour stripes; `check.py` compares the whole shadow table and the lit colours, and, over a stripe that cycles, that the table follows the colours while the light's pixels on screen don't. |
| `engine-warnings` | Engine warnings reaching playtests: a game that provokes one, and a playtest that expects it. |

The stash's:

| Fixture | Covers |
|---|---|
| `knock-knock` | A story through the stash's whole pipeline, and the worked example in `docs/stash/making-games.md`: the story compiler on the interface with the one-row layout (no items), a scene with generated art, costumes, walkboxes, z-planes and a light, charsets, symbol and state names, the sentence line, object states, cutscenes, speech and printed text, the end of the game, what is on screen (actor draws and poses, pixels, text) and what is heard (sound effects made with `maniac.engine.resources.sound`, played, waited for and stopped; a tune made with `maniac.engine.resources.music` looping on AdLib under them; their levels frame by frame; `check.py` records the knock in two runs and compares them). |
| `greenhouse` | A puzzle across rooms and saves: the classic verb grid, an inventory (items carried, lying in a room, given by actions), two-object verbs, a dialogue graph, two rooms with exits, conditions, a game action in ScummC; clicking inventory items and picking dialogue lines from playtests; saves bringing the puzzle back half way and at the start, and in a new session (`check.py`). |
| `verb-row` | The compact interface (`VerbRow`) with an inventory: where the story's layout puts the verbs and the slots, the row scrolling by its arrows, an item used through it; `check.py` compares every label the engine draws with the build's measure of it, which its overlap checks rely on. |
| `cutscenes` | Cutscenes skipped with Esc: `check.py` plays one through, then skips it at six points from the same save, and compares what each leaves (items, flags, counter, states, actors and their facing, camera, music, cycle, brightness, control) with playing it through. |
| `solvability` | The solver (`maniac.stash.solve`): a counter a condition compares, raised by a game action with an `effect`, an actor arriving when it reaches three, two items made into a third, a lying item, a dialogue with lines said once, a line offered on a condition and what follows the dialogue; its playtest is the solver's walkthrough (a unit test keeps them the same). |

### What goes where

* **Unit tests** for file formats and other logic that needs no engine, and
  for what the story compiler writes and the mistakes it reports.
* **A fixture per feature**: what one feature does in the engine gets a
  small game of its own. An engine or interface feature goes into
  `engine/fixtures/`, written in ScummC (`scaling` is the smallest to start
  from); a story feature into `stash/fixtures/`, written as a `story.py`. It
  covers the feature whole, including how it behaves across rooms and saves,
  and nothing else, so changing one feature leaves the others' playtests
  alone.
* **Whole games** only for what single features can't show: Knock Knock,
  the docs' worked example, and Greenhouse, a puzzle whose features depend
  on each other across rooms and saves. A new feature doesn't go into them.

To add one, create `engine/fixtures/NAME/` or `stash/fixtures/NAME/` with the
game's sources and a `playtest.txt`, and a `check.py` if a playtest can't
express the check; the playtest syntax is in
[docs/bridge-protocol.md](../docs/bridge-protocol.md#playtest-scripts). Keep
fixtures small and original, and assert on what the change is meant to do.
