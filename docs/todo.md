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
* ~~**A second music driver**~~: General MIDI on FluidLite with the
  MuseScore General SoundFont, chosen per game (`Game(..., music="gm")`,
  default `"adlib"`, written to `game.json`) and per session (`maniac
  start --music`); the bridge reports the `music_driver` the engine picked.
  Pinned in the `music` fixture.
* ~~**Voice with lip sync**~~: `voice=Voice(...)` on actors, recordings
  in the game's `voices/` (named by `tools/maniac voices`), eSpeak NG for
  the lines without one (`maniac.voice`); the build writes the voices and
  their mouth times into the SOU file, and the engine moves the speaker's
  mouth (`talkStart`/`talkStop`). The bridge reports the `voice` playing,
  voice events and each actor's `anim`, and drives the speech clock in
  stepped sessions. Pinned in the `voices` fixture.

## 2. Scenes

* ~~**Rooms wider than the screen**~~: scenes up to 3272 wide scroll by single pixels, the
  camera following the player (`pan_to` and `follow` in cutscenes); the
  bridge reports the camera and what is `on_screen`, idle waits for the
  camera to stop, `pixel`/`region` take room coordinates, and the harness's
  `approach` walks toward what is off screen. Settled the coordinates: the
  scene and the story in room coordinates, what is on screen in screen
  coordinates (docs/bridge-protocol.md#coordinates). It needed no change to
  the scene format. Pinned in the `scrolling` fixture.

One revision of the scene contract (scene format 2): each of these adds to
what `assets.py` declares in a `Scene`, so they went together and the
format changed once:

* ~~**Actor scaling**~~: a walkbox's `scale` is a size or a `Scale` (a size
  by row) in one of the room's 4 scale slots; the build checks that sizes
  stay in range within a box and agree where boxes meet. Pinned in the
  `scaling` fixture.
* ~~**Colour cycling**~~: `Palette.cycle` and `Scene.cycle` (a range, a
  delay, a direction); the story starts and stops them (`room.cycle`,
  `start`, `stop`, `is_running`), keeping them stopped across visits. The
  bridge reports each cycle's steps (protocol 7, from an engine observer
  patch); `expect cycle` in playtests. A light can't fall on cycling
  colours: the engine doesn't redraw it when they move (pinned in the
  `light` fixture). Pinned in the `cycles` fixture.

## 3. Transitions

* ~~**Palette fades and room transitions**~~: `Transition(leave, enter)`
  for the game, an exit or a `go_to` (the engine's iris, box wipes,
  dissolves, scrolls, cut; `none` keeps the room left on screen for the
  next to push out, without the player); `screen_out`/`screen_in` in a
  room; `fade(level)` to a brightness or a tint, a step a frame, the level
  kept across rooms. The engine tells the bridge about each effect's steps
  (protocol 8, an observer patch), which keeps what each step showed
  (`transitions`, `pixel`/`region ... during`); `expect transition` in
  playtests. Found on the way: box wipes asserted on a room view lower than
  200 (patched), and the engine doesn't load a colour with every channel 252
  or more past entry 15 (Palette and the scene build refuse it). Pinned in
  the `transitions` fixture. Not offered: the transition speed
  (`VAR_FADE_DELAY`), dimming the room but not the interface.

## 4. Story layer

Self-contained additions to the interface; nothing else depends on them:

* ~~Catch overlapping interface labels at build time~~: the build measures
  every label with the game's charset as the engine does
  (`maniac.charset.read_charset`; the engine ignores the first letter's x
  offset) and fails on labels that overlap or run off the screen: verbs,
  the sentence line at its longest, inventory slots and arrows, dialogue
  lines and their arrows. Pinned in the `verb-row` fixture (`check.py`
  compares every label drawn with the measure).
* ~~A right-click alternative verb~~: `thing.right_click(verb)`, else Talk
  to, Walk to (exits), Pick up (items lying), Open (objects that open) or
  Look at; the verb shows highlighted under the pointer (`Colors.right`).
  Pinned in the `right-click` fixture.
* ~~Scrolling for dialogue nodes~~: a node offers any number of lines;
  arrows beside the rows scroll them a line at a time (`Layout.line_arrows`),
  and `choose` scrolls to a line. Pinned in the `dialogue-scroll` fixture.
* ~~Skippable cutscenes~~: Esc skips the rest of a cutscene, and the
  override does at once what the actions from there on would still have
  done (each action numbered; a condition passed keeps its branch). A
  cutscene can't hold `talk` or another cutscene. `expect not_said` in
  playtests. Pinned in the `cutscenes` fixture (skipped at six points,
  compared with playing it through).
* ~~A test game using the compact verb row with an inventory~~: the
  `verb-row` fixture.

## 5. Solvability

* ~~**Solvability checks** on the puzzle graph and automated walkthroughs~~
  (roadmap step 4): `maniac.solve` models a story as the library runs it
  and maps every state from the start; `maniac build` fails on a dead end
  or an ending nothing reaches and warns about what nothing reaches;
  `maniac solve` prints the walkthrough (`--playtest` writes it). Game
  actions in ScummC say what they do with `effect=`. The engine check
  (`--check`, run by `tools/test` on every story fixture) plays the
  walkthrough and one move of each kind (a move and the values it reads),
  with saves to jump between states, and compares the game with the model
  through the bridge (protocol 9: `object` reads any object's state). It
  found the dialogue handing the player control for two frames before the
  actions after `talk` ran; the library now hands it back from there.
  Testing [solvability](../tests/fixtures/solvability).
* Later: compare what each move reads in the model with what the compiled
  code reads, so the engine check's kinds of move rest on the code, not
  only on the model.

## Done

* ~~One fixture per feature~~: Greenhouse split into `scrolling`, `voices`,
  `scaling`, `cycles`, `transitions` and `music`; it keeps the puzzle across
  rooms and saves (tests/README.md#what-goes-where).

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
