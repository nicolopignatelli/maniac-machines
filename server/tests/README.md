# Tests

```sh
tools/test                 # lint, unit tests, then every fixture
tools/test lint            # Ruff on all Python (rules in ruff.toml)
tools/test unit            # unit tests only
tools/test knock-knock     # one fixture (several names may be given)
tools/test --asan          # fixtures on the AddressSanitizer engine (see docs/development.md)
```

`tools/test` exits 0 when everything passes and stops any running `maniac`
session. It needs a bootstrapped toolchain.

## Layout

| Path | What |
|---|---|
| `run.py` | The runner behind `tools/test`. |
| `fixture.py` | One fixture from build to playtest, `check.py` and the solver's engine check, calling the `maniac` package; `run.py` runs it in a process of its own per fixture. |
| `unit/` | `unittest` modules for logic and file formats that don't need a running engine, mostly named after the module they test (`test_game.py`, `test_playtest.py`, ...). |
| `unit/test_repository.py` | Repository conventions: the SPDX header on every source file, the package's layers and what games may import (see `src/maniac/__init__.py`). |
| `unit/fakes.py` | Stand-ins for a running game (a symbol table, a fake bridge) shared by the unit tests. |
| `unit/protocol_spec.py` | The bridge's command table, read from `agent_bridge_commands.h` as `help` reports it, for tests that don't run the engine. |
| `unit/scumm_formats.py` | Independent decoders for charset, walkbox, indexed BMP and index files, used to compare our output with ScummC's. |
| `fixtures/NAME/` | A game the suite builds, starts headless and replays with `playtest.txt`. |

## Unit tests

Plain standard-library `unittest`, run with the toolchain's Python and the
`maniac` package on the import path. Where an asset writer replaces one of ScummC's
tools, the test compares the two: `make_charset` against `char` on the same
font, `write_boxes` against a box file saved by ScummC's box editor (shipped
with ScummC's sources). `save_zplane` is checked by reading the BMP's palette
indices directly, as ScummC does. The story compiler is tested on the code it
writes and on the mistakes it reports (`test_story.py`); whether that code
behaves is for the fixtures. The solver's model, search, dead ends and kinds
of move are tested on small stories that need no scenes (`test_solve.py`);
whether the engine plays as the model says is for the fixtures' solver
check. Tests that need the toolchain skip themselves
when it isn't bootstrapped.

## Fixture games

Each directory in `fixtures/` with a `playtest.txt` is a test:

1. **Build** into `build/tests/NAME/`: with `build.sh OUT_DIR` if the fixture
   has one, otherwise with `maniac build`.
2. **Start** it headless and frame-stepped.
3. **Replay** `playtest.txt`; any failed expectation fails the test, and its
   output is shown.
4. **Check**, if the fixture has a `check.py`: it runs on the same session
   and may use the server's internals, for checks a playtest can't express
   (comparing the whole shadow table with `maniac.sdk.assets.shadow_table`, say).
5. **Solve**, if it has a `story.py`: it starts again and runs the solver's
   engine check (`maniac solve --check`; see
   [making-games.md](../docs/making-games.md#can-it-be-finished-the-solver)),
   one move of each kind played and compared with the solver's model.

| Fixture | Covers |
|---|---|
| `knock-knock` | The toolkit's own pipeline from a story, and the worked example in `docs/making-games.md`: `maniac build`, the story compiler and standard library with the one-row interface (no items), a scene with generated art, costumes, walkboxes, z-planes and a light, charsets, symbol and state names, the sentence line, object states, cutscenes, speech and printed text, the end of the game, what is on screen (actor draws and poses, pixels, text) and what is heard (sound effects made with `maniac.sdk.assets.sound`, played, waited for and stopped; a tune made with `maniac.sdk.assets.music` looping on AdLib under them; their levels frame by frame; `check.py` records the knock in two runs and compares them). |
| `greenhouse` | A puzzle across rooms and saves: the classic verb grid, an inventory (items carried, lying in a room, given by actions), two-object verbs, a dialogue graph, two rooms with exits, conditions, a game action in ScummC; clicking inventory items and picking dialogue lines from playtests; saves bringing the puzzle back half way and at the start, and in a new session (`check.py`). |
| `scrolling` | A room wider than the screen: the camera following the player by single pixels and stopping at the room's edges, a cutscene panning to an actor and back, `approach`, regions in room coordinates, the camera after loading a save. |
| `voices` | Lines spoken by eSpeak NG and from a recording, and the speaker's mouth moving with the recording, frame by frame. |
| `scaling` | A walkbox with a `Scale`: the player smaller up a path, full size again on the lawn. |
| `cycles` | Colour cycles: their speed and direction, stopped and started by the story, staying stopped across visits and saves. |
| `transitions` | Room transitions step by step (`during`): an iris, a room pushing the last one out, dissolves; fades frame by frame, their level carried across rooms and brought back by saves. |
| `verb-row` | The compact interface with an inventory: where `VerbRow` puts the verbs and the slots, the row scrolling by its arrows, an item used through it; `check.py` compares every label the engine draws with the build's measure of it, which its overlap checks rely on. |
| `right-click` | The right mouse button: each kind of thing's verb (Talk to, Walk to through an exit, Pick up, Open, Look at, an item's own), shown highlighted under the pointer, a right click replacing a half-built sentence. |
| `dialogue-scroll` | A dialogue node with more lines than the interface shows: the arrows beside them, scrolling a line at a time, `choose` scrolling to a line. |
| `cutscenes` | Cutscenes skipped with Esc: `check.py` plays one through, then skips it at six points from the same save, and compares what each leaves (items, flags, counter, states, actors and their facing, camera, music, cycle, brightness, control) with playing it through. |
| `solvability` | The solver (`maniac.build.solve`): a counter a condition compares, raised by a game action with an `effect`, an actor arriving when it reaches three, two items made into a third, a lying item, a dialogue with lines said once, a line offered on a condition and what follows the dialogue; its playtest is the solver's walkthrough (a unit test keeps them the same). |
| `music` | General MIDI (`music="gm"`): a tune per room, switching at the door and after loading a save. |
| `depth` | `maniac.sdk.assets.layout_floor` against the engine: two props at different depths, nested z-planes, an actor moved behind, between and in front of them. |
| `light` | `maniac.sdk.assets.shadow_table` against the engine: a translucent actor over colour stripes; `check.py` compares the whole shadow table and the lit colours, and, over a stripe that cycles, that the table follows the colours while the light's pixels on screen don't. |
| `declared-idle` | A game that declares `awaitingPlayer` and so decides when it is idle, with input off. |
| `engine-warnings` | Engine warnings reaching playtests: a game that provokes one, and a playtest that expects it. |
| `openquest` | ScummC's OpenQuest example (downloaded with ScummC, not stored here), built with ScummC's own Makefile: verbs and the sentence line, inventory, cutscenes and a larger game. |

### What goes where

* **Unit tests** for what the compiler writes and the mistakes it reports,
  and for file formats and other logic that needs no engine.
* **A fixture per feature**: what one feature does in the engine gets a
  small game of its own (`scrolling`, `cycles`, ...), written as a
  `story.py` when it is a story feature, in ScummC when it checks an engine
  rule `maniac.sdk.assets` copies (`depth`, `light`). It covers the feature
  whole, including how it behaves across rooms and saves, and nothing else,
  so changing one feature leaves the others' playtests alone.
* **Whole games** only for what single features can't show: Knock Knock,
  the docs' worked example, and Greenhouse, a puzzle whose features depend
  on each other across rooms and saves. A new feature doesn't go into them.

To add one, create `fixtures/NAME/` with the game's sources (or a `build.sh`)
and a `playtest.txt`, and a `check.py` if a playtest can't express the check;
the playtest syntax is in
[docs/bridge-protocol.md](../docs/bridge-protocol.md#playtest-scripts). Keep
fixtures small and original, and assert on what the change is meant to do.
See [What goes where](#what-goes-where) for which kind of test a change needs.
