# To do

Work agreed or identified but not done yet. The [roadmap](../README.md#roadmap)
has the larger milestones; this list has the steps between them.

The order puts foundations first: an item comes after everything it builds
on, so nothing has to be changed twice. Strike items through when they are
done, and say where (a fixture, a module).

## 1. Sound and music

* ~~**Sound effects**~~: `maniac.assets.sound` (synthesis, WAV input,
  VOC output), `game.sound`, `play`/`stop`, the bridge mixing each frame's
  sound in stepped sessions (`sounds`, `audio`, `record`, sound events).
  Pinned in the Knock Knock fixture.
* ~~**Music**~~: `maniac.assets.music` (tunes from notes) and shipped
  `.mid` files, prepared for iMUSE (one track, a loop point); `game.music`,
  `room.music` and `play(tune, loop=True)` looping through iMUSE; AdLib by
  the Nuked OPL emulator. Pinned in the Knock Knock fixture.
* **A second music driver**: FluidLite with a General MIDI SoundFont,
  chosen per game (`Game(..., music="gm")`, default `"adlib"`) and per
  session (`maniac start --music`). Dependencies for every platform;
  compare the SoundFonts' licenses and sizes first. Check whether its
  output is the same on every platform; if not, GM playtests check levels,
  not digests.
* **Voice with lip sync.** Needs the sound pipeline.

## 2. Scenes: one revision of the scene contract

Each of these adds to what `assets.py` declares in a `Scene`, so they go
together and the format changes once:

* **Rooms wider than the screen**, with the camera following the player
  and scenes that scroll. Also settles room versus screen coordinates for
  everything after it.
* **Actor scaling**: actors smaller further back, from the walkboxes'
  scale slots.
* **Colour cycling**: animated palettes (fire, water, blinking lights).

## 3. Transitions

* **Palette fades and room transitions.** Builds on the scene revision
  (palettes, the camera in wide rooms) and on region pixel queries to test.

## 4. Story layer

Self-contained additions to the interface; nothing else depends on them:

* Catch overlapping interface labels at build time, measuring text widths
  from the charset.
* A right-click alternative verb (Look at, Talk to, Open by default).
* Scrolling for dialogue nodes with more lines than the interface shows.
* A test game using the compact verb row (`VerbRow`) with an inventory.

## 5. Solvability

* **Solvability checks** on the puzzle graph and automated walkthroughs
  (roadmap step 4), built on what story actions need and change. Last, so
  it covers every action the story has by then, and can use save and load
  to explore branches.

## Done

* ~~Harness primitives~~: `region` (many pixels at once: layers, tinted,
  colours, brightness, a digest; `mark` and `expect changed` in playtests),
  object and actor `classes`, and `save`/`load` through the engine's own
  requests, named and kept per game build (`maniac.saves`). Pinned in the
  Knock Knock, Light and Greenhouse fixtures.

* ~~Linux support~~ (roadmap step 5): `tools/bootstrap` on Linux x86_64 and
  aarch64, `tools/linux` to run it in Docker. Dependencies from here on are
  added for every platform at once.

* ~~Test games for the inventory and room changes~~
  ([Greenhouse](../tests/fixtures/greenhouse)).
* ~~A game description layer with a standard library~~ (`maniac.story`,
  roadmap step 3).
