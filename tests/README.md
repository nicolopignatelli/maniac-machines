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
| `unit/` | `unittest` modules for logic and file formats that don't need a running engine, mostly named after the harness module they test (`test_game.py`, `test_playtest.py`, ...). |
| `unit/test_repository.py` | Repository conventions: the SPDX header on every source file, the harness layers and what games may import (see `harness/maniac/__init__.py`). |
| `unit/fakes.py` | Stand-ins for a running game (a symbol table, a fake bridge) shared by the harness tests. |
| `unit/protocol_spec.py` | The bridge's command table, read from `agent_bridge_commands.h` as `help` reports it, for tests that don't run the engine. |
| `unit/scumm_formats.py` | Independent decoders for charset, walkbox, indexed BMP and index files, used to compare our output with ScummC's. |
| `fixtures/NAME/` | A game the suite builds, starts headless and replays with `playtest.txt`. |

## Unit tests

Plain standard-library `unittest`, run with the toolchain's Python and the
harness on the import path. Where an asset writer replaces one of ScummC's
tools, the test compares the two: `make_charset` against `char` on the same
font, `write_boxes` against a box file saved by ScummC's box editor (shipped
with ScummC's sources). `save_zplane` is checked by reading the BMP's palette
indices directly, as ScummC does. The story compiler is tested on the code it
writes and on the mistakes it reports (`test_story.py`); whether that code
behaves is for the fixtures. Tests that need the toolchain skip themselves
when it isn't bootstrapped.

## Fixture games

Each directory in `fixtures/` with a `playtest.txt` is a test:

1. **Build** into `build/tests/NAME/`: with `build.sh OUT_DIR` if the fixture
   has one, otherwise with `maniac build`.
2. **Start** it headless and frame-stepped.
3. **Replay** `playtest.txt`; any failed expectation fails the test, and its
   output is shown.
4. **Check**, if the fixture has a `check.py`: it runs on the same session
   and may use the harness's internals, for checks a playtest can't express
   (comparing the whole shadow table with `maniac.assets.shadow_table`, say).

| Fixture | Covers |
|---|---|
| `knock-knock` | The toolkit's own pipeline from a story: `maniac build`, the story compiler and standard library with the one-row interface, a scene with generated art, costumes, walkboxes, z-planes and a light, charsets, symbol and state names, the sentence line, object states, cutscenes, speech and printed text, the end of the game, what is on screen (actor draws and poses, pixels, text) and what is heard (sound effects made with `maniac.assets.sound`, played, waited for and stopped; a tune made with `maniac.assets.music` looping in the street under them; their levels frame by frame; `check.py` records the knock in two runs and compares them). Also the worked example in `docs/making-games.md`. |
| `greenhouse` | The rest of a story: the classic verb grid, an inventory (items carried, lying in a room, given by actions), two-object verbs, a dialogue graph, two rooms with exits, conditions, a game action in ScummC; clicking inventory items and picking dialogue lines from playtests; a tune per room on General MIDI (`music="gm"`), switching at the door and back after loading a save; a garden wider than the screen: the camera following the player and stopping at the room's edges, a cutscene panning to the gardener and back, `approach`, regions in room coordinates, the camera after loading a save; voices: both actors speak (eSpeak NG), the gardener's "Here." from a recording assets.py makes, his mouth pinned frame by frame; depth and colour: the player smaller up a scaled path, the pond's water cycling, the shed's lamp cycling backward, stopped and started by a switch and staying off across visits and saves; transitions and fades: rooms coming by an iris (step by step, `during`), the garden pushing the shed out without the player in both, the shed dimming with its lamp off and the level carried into the garden, a sunset by dissolves and a tint, saves coming back at full brightness. |
| `depth` | `maniac.assets.layout_floor` against the engine: two props at different depths, nested z-planes, an actor moved behind, between and in front of them. |
| `light` | `maniac.assets.shadow_table` against the engine: a translucent actor over colour stripes; `check.py` compares the whole shadow table and the lit colours, and, over a stripe that cycles, that the table follows the colours while the light's pixels on screen don't. |
| `declared-idle` | A game that declares `awaitingPlayer` and so decides when it is idle, with input off. |
| `engine-warnings` | Engine warnings reaching playtests: a game that provokes one, and a playtest that expects it. |
| `openquest` | ScummC's OpenQuest example (downloaded with ScummC, not stored here), built with ScummC's own Makefile: verbs and the sentence line, inventory, cutscenes and a larger game. |

To add one, create `fixtures/NAME/` with the game's sources (or a `build.sh`)
and a `playtest.txt`, and a `check.py` if a playtest can't express the check;
the playtest syntax is in
[docs/bridge-protocol.md](../docs/bridge-protocol.md#playtest-scripts). Keep
fixtures small and original, and assert on what the change is meant to do.
A fixture that checks a rule `maniac.assets` copies from the engine (like
`depth` and `light`) should test it on its own, not through an example game.
