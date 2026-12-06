# To do

Work agreed or identified but not done yet, roughly in the order it will be
picked up. The [roadmap](../README.md#roadmap) has the larger milestones;
this list has the steps between them. Strike items through when they are
done, and say where (a fixture, a module).

## Next

* **Sound and music.** A build pipeline for sounds and music (ScummC's
  `.voc` and `.mid` resources), story actions to play them, and bridge
  events so playtests can check what was played. Design first.

## Engine features through the toolkit

Things the SCUMM engine can do that games can't reach yet from a story or
`assets.py`:

* **Rooms wider than the screen**, with the camera following the player
  and scenes that scroll.
* **Palette fades and room transitions.**
* **Actor scaling**: actors smaller further back, from the walkboxes'
  scale slots.
* **Colour cycling**: animated palettes (fire, water, blinking lights).
* **Voice with lip sync.**

## Harness

* **Save and load** as bridge commands, so playtests can resume from a
  state.
* **Object classes** in the bridge's state.
* **Pixel queries over a region**, not only a point.

## Story layer

* A test game using the compact verb row (`VerbRow`) with an inventory.
* Catch overlapping interface labels at build time, measuring text widths
  from the charset.
* A right-click alternative verb (Look at, Talk to, Open by default).
* Scrolling for dialogue nodes with more lines than the interface shows.

## Roadmap steps

* **Solvability checks** on the puzzle graph and automated walkthroughs
  (roadmap step 4), built on what story actions need and change.
* **Linux support** (roadmap step 5).

## Done

* ~~Test games for the inventory and room changes~~
  ([Greenhouse](../tests/fixtures/greenhouse)).
* ~~A game description layer with a standard library~~ (`maniac.story`,
  roadmap step 3).
