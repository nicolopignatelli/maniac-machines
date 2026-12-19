# Tests

`tools/test` runs them (its usage: the top of `tools/test`); it needs a
bootstrapped toolchain and exits 0 when everything passes.

There are two kinds: **unit tests** (plain `unittest`, for logic and file
formats that need no running engine) and **fixture games**, each built,
played headless through its `playtest.txt` and checked against the engine
(how: `fixture.py`). Every test module, fixture and helper says at its top
what it covers.

The engine's tests and the stash's are apart, as the code is
([docs/development.md](../docs/development.md#the-packages-parts)): the
engine's test games are ScummC written by hand and use nothing of the stash.
Where one of our resource writers replaces one of ScummC's tools, its unit
test compares the two on the same input.

## What goes where

* **Unit tests** for file formats and other logic that needs no engine, and
  for what the story compiler writes and the mistakes it reports.
* **A fixture per feature**: what one feature does in the engine gets a
  small game of its own. An engine or interface feature goes into
  `engine/fixtures/`, written in ScummC (`scaling` is the smallest to start
  from); a story feature into `stash/fixtures/`, written as a `story.py`. It
  covers the feature whole, including how it behaves across rooms and saves,
  and nothing else, so changing one feature leaves the others' playtests
  alone.
* **A bench fixture per capture type**: `benches/fixtures/NAME/` is a bench
  (see `maniac bench --help`) whose folder name is its aspect; the suite runs
  it in a project of its own (`tests/bench.py`) and its `check.py` checks
  the record it leaves, given the project's folder.
* **Whole games** only for what single features can't show: Knock Knock,
  the docs' worked example, and Greenhouse, a puzzle whose features depend
  on each other across rooms and saves. A new feature doesn't go into them.

To add a fixture, create `engine/fixtures/NAME/` or `stash/fixtures/NAME/`
(names unique across both) with the game's sources and a `playtest.txt`
(its syntax: [docs/bridge-protocol.md](../docs/bridge-protocol.md)), and a
`check.py` if a playtest can't express the check. Keep fixtures small and
original, and assert on what the change is meant to do.
