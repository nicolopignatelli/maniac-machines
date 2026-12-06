# Tests

```sh
tools/test                 # lint, unit tests, then every fixture
tools/test lint            # Ruff on all Python (rules in ruff.toml)
tools/test unit            # unit tests only
tools/test knock-knock     # one fixture (several names may be given)
```

`tools/test` exits 0 when everything passes and stops any running `maniac`
session. It needs a bootstrapped toolchain.

## Layout

| Path | What |
|---|---|
| `run.py` | The runner behind `tools/test`. |
| `unit/` | `unittest` modules for logic and file formats that don't need a running engine: one `test_MODULE.py` per harness module. |
| `unit/test_repository.py` | Repository conventions: the SPDX header on every source file, the harness layers and what games may import (see `harness/maniac/__init__.py`). |
| `unit/fakes.py` | Stand-ins for a running game (a symbol table, a fake bridge) shared by the harness tests. |
| `unit/scumm_formats.py` | Independent decoders for charset, walkbox and indexed BMP files, used to compare our output with ScummC's. |
| `fixtures/NAME/` | A game the suite builds, starts headless and replays with `playtest.txt`. |

## Unit tests

Plain standard-library `unittest`, run with the toolchain's Python and the
harness on the import path. Where an asset writer replaces one of ScummC's
tools, the test compares the two: `make_charset` against `char` on the same
font, `write_boxes` against a box file saved by ScummC's box editor (shipped
with ScummC's sources). `save_zplane` is checked by reading the BMP's palette
indices directly, as ScummC does. Tests that need the toolchain skip themselves when it
isn't bootstrapped.

## Fixture games

Each directory in `fixtures/` with a `playtest.txt` is a test:

1. **Build** into `build/tests/NAME/`: with `build.sh OUT_DIR` if the fixture
   has one, otherwise with `maniac build`.
2. **Start** it headless and frame-stepped.
3. **Replay** `playtest.txt`; any failed expectation fails the test, and its
   output is shown.

| Fixture | Covers |
|---|---|
| `knock-knock` | The toolkit's own pipeline: `maniac build`, generated art, costumes, walkboxes, z-planes and charsets, symbol names, verbs and a sentence line, a translucent actor (light), object states, speech and printed text, and what is on screen (actor draws and poses, pixels, text). Also the worked example in `docs/making-games.md`. |
| `engine-warnings` | Engine warnings reaching playtests: a game that provokes one, and a playtest that expects it. |
| `openquest` | ScummC's OpenQuest example (downloaded with ScummC, not stored here), built with ScummC's own Makefile: verbs and the sentence line, inventory, cutscenes and a larger game. |

To add one, create `fixtures/NAME/` with the game's sources (or a `build.sh`)
and a `playtest.txt`; the playtest syntax is in
[docs/bridge-protocol.md](../docs/bridge-protocol.md#playtest-scripts). Keep
fixtures small and original, and assert on what the change is meant to do.
