# To do

Work agreed or identified but not done yet. The [roadmap](../README.md#roadmap)
has the larger milestones; this list has the steps between them.

The order puts foundations first: an item comes after everything it builds
on, so nothing has to be changed twice. Strike items through when they are
done, and say where (a fixture, a module).

## 1. Platform

* **Linux support** (roadmap step 5). Every dependency added from here on
  (sound and music will bring some) is then added for both platforms at
  once instead of ported later.

## 2. Harness primitives

What later features are verified with, so their tests can be written
through the bridge from the start:

* **Pixel queries over a region**, not only a point: fades, colour cycling,
  scrolling and scaling change many pixels at once.
* **Object classes** in the bridge's state.
* **Save and load** as bridge commands, so playtests can resume from a
  state, and the walkthroughs of step 7 can explore branches.

## 3. Sound and music

* **Sound and music.** A build pipeline for sounds and music (ScummC's
  `.voc` and `.mid` resources), story actions to play them, and bridge
  events so playtests can check what was played. Design first.
* **Voice with lip sync.** Needs the sound pipeline.

## 4. Scenes: one revision of the scene contract

Each of these adds to what `assets.py` declares in a `Scene`, so they go
together and the format changes once:

* **Rooms wider than the screen**, with the camera following the player
  and scenes that scroll. Also settles room versus screen coordinates for
  everything after it.
* **Actor scaling**: actors smaller further back, from the walkboxes'
  scale slots.
* **Colour cycling**: animated palettes (fire, water, blinking lights).

## 5. Transitions

* **Palette fades and room transitions.** Builds on the scene revision
  (palettes, the camera in wide rooms) and on region pixel queries to test.

## 6. Story layer

Self-contained additions to the interface; nothing else depends on them:

* Catch overlapping interface labels at build time, measuring text widths
  from the charset.
* A right-click alternative verb (Look at, Talk to, Open by default).
* Scrolling for dialogue nodes with more lines than the interface shows.
* A test game using the compact verb row (`VerbRow`) with an inventory.

## 7. Solvability

* **Solvability checks** on the puzzle graph and automated walkthroughs
  (roadmap step 4), built on what story actions need and change. Last, so
  it covers every action the story has by then, and can use save and load
  to explore branches.

## Done

* ~~Test games for the inventory and room changes~~
  ([Greenhouse](../tests/fixtures/greenhouse)).
* ~~A game description layer with a standard library~~ (`maniac.story`,
  roadmap step 3).
