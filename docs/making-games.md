# Making a game

This guide walks through building a SCUMM v6 game with Maniac Machines, using
[Knock Knock](../tests/fixtures/knock-knock) — the smallest complete game: one
room, one hero, one door, one joke — as the running example. Read its source
files (`knockknock.scc`, `assets.py`, `hero.scost`, `playtest.txt`) alongside
this page. Knock Knock is also a fixture of the test suite (`tools/test
knock-knock`), so it is guaranteed to build and play with the current toolkit.

Games made with the toolkit must be original works: no recreations of
existing games, their characters, art or music.

## 1. Setup

**Where games live.** Anywhere: every command takes the game's directory.
Keep your games in their own repositories, or in `games/` inside this
checkout, which git ignores.

**What a game depends on.** Three things from the toolkit, which stay stable:
`maniac.assets` (the only module a game's `assets.py` imports), the playtest
language (below), and the `tools/maniac` command line. Everything else in
`harness/maniac/` is the toolkit's own business and may change.

## 2. The game directory and the build

| File | Role |
|---|---|
| `*.scc` | Scripts and room definitions, in ScummC's C-like language. Each file compiles to one room object file; all are linked together. |
| `*.sch` | Headers shared between `.scc` files (optional). |
| `*.scost` | Costume (actor animation) definitions; `assets.py` may write them too. |
| `assets.py` | Draws images, walkboxes, charsets and anything else generated, into the output directory (optional). |
| hand-made assets | `.bmp .gif .box .voc .mid .char .cost` files are copied to the output directory, keeping subdirectories. |
| `playtest.txt` | A walkthrough the harness can replay (see [Playtests](#6-playtests)). |

`maniac build GAME_DIR [-o OUT]` runs, in order: `assets.py OUT`, ScummC's
`char` for any charset a script names that nothing made, `cost` for every
`.scost` (yours and those `assets.py` wrote; a name written both ways is an
error), `scc` for every `.scc` and `sld` to link. A failing step prints the
exact command and the tool's output; the JSON it prints on success lists the
steps and any `warnings` (costume palettes over colour 13, see
[Pitfalls](#8-pitfalls)).

Everything lands in the output directory (`build/games/NAME/` by default):
the game data (`scummc6.000`, `scummc6.001`), what `assets.py` wrote,
`NAME_anim.sch` for each costume (its animations' numbers, as
`NAME_anim_walk` and so on), `symbols.json` (the number of every name in the
scripts, see [Playtests](#6-playtests)) and the license of any bundled font
used. The scripts are compiled with the game directory and the output
directory on the include path, so a header `assets.py` wrote is
`#include "scene.sch"` like any other.

## 3. The loop

```sh
tools/maniac build path/to/my-game         # compile into build/games/my-game (-o DIR elsewhere)
tools/maniac start path/to/my-game         # (re)build and launch headless, frame-stepped
tools/maniac look                          # the state, what is drawn, new events
tools/maniac do "click_verb Use" "click_object door" "wait_idle 5000"
tools/maniac play path/to/my-game/playtest.txt
tools/maniac log                           # the engine's output (-n N lines)
tools/maniac stop
```

* `start` builds a directory of sources before launching it; a directory
  that already holds compiled game data is launched as is. `--window
  --realtime` shows it in a window at normal speed, to play it yourself.
* `do` sends [bridge commands](bridge-protocol.md#commands), one per
  argument, and prints each reply as JSON. Names work where the bridge
  takes numbers (see [Playtests](#6-playtests)). `screenshot [PATH]` saves
  the frame (and an upscaled copy; `--scale N` sets its factor).
* `look` summarises the game state and what is drawn: each actor's visible
  and hidden pixels and pose, which objects are drawn, where text is, the
  verbs, new dialogue and engine warnings. `look --shot` also saves a
  screenshot. Check behaviour through the state and pin it down in
  playtests; screenshots are for judging how the art looks.
* `play` replays a playtest and exits 0 when everything holds (`--keep-going`
  reports every failure instead of stopping at the first).

## 4. Scripts

SCUMM games bring their own user interface: the engine only reports clicks
and keys to scripts. `knockknock.scc` shows a complete small set. ScummC's
function reference is in `build/src/scummc-*/man/functions/*.xml` (one file
per function); the engine variables are declared in
`toolchain/share/scummc/include/scummVars6.s`.

### main and the handlers

* **`main`** is started by the engine. It points the engine at the game's
  scripts (`VAR_VERB_SCRIPT`, `VAR_SENTENCE_SCRIPT`, `VAR_CUTSCENE_START_SCRIPT`,
  `VAR_CUTSCENE_END_SCRIPT`), sets the height of the room view
  (`setScreen(0, height)`; the rows below are for the verbs, and 200 gives the
  room the whole screen), selects a charset, creates the player's actor and
  sets `VAR_EGO`, sets up the verbs and the cursor, enables input
  (`cursorOn(); userPutOn();`) and starts the first room.
* **The input handler** (`VAR_VERB_SCRIPT`) receives `(area, cmd, button)` for
  every click and key: area 1 is a verb (`cmd` is its id; a verb's key gives
  the same), 2 the room, 4 a key. Knock Knock remembers the chosen verb, and
  a click on an object queues `doSentence(currentVerb, obj, 0, 0)`; a click
  anywhere else walks there.
* **The sentence handler** (`VAR_SENTENCE_SCRIPT`) runs queued sentences:
  walk to the object, then start the object's code for that verb.
* **Cutscene start/end scripts** hide the cursor and block input while a
  `cutscene() { ... }` block runs, and restore them afterwards.

Global scripts live inside a `room` block (any room); `local script` belongs
to its room, and `local script entry()` runs each time the room is entered.
A script must be declared before it is used.

### Verbs

Verbs are the engine's on-screen buttons: text (or an image) at a position,
with colours for normal, highlighted (under the pointer: the engine does it)
and dimmed. `setCurrentVerb(v); initVerb(); setVerbName("Look at");
setVerbXY(x, y); ... setVerbOn(); redrawVerb();` creates one. Inventory and
dialogue choices are verbs too.

A verb's text can show variables: Knock Knock's sentence line is a verb named
`"%v{currentVerb} %n{hoverObj}"` (the name of the verb in `currentVerb`, then
of the object in `hoverObj`), kept up to date by a script that watches the
pointer with `getObjectAt` and calls `redrawVerb()` when the object under it
changes. While it would only say "Walk to", the default, it is switched off
(`setVerbOff()`), so it appears when a click will do something. Size the verb
area to what it holds: Knock Knock's two rows take 24 rows of the screen.

### Rooms and objects

A room declares its background (`image`), z-planes (`zplane`), walkboxes
(`boxd`), charsets (`chset`), costumes (`cost`), objects and scripts.

```c
object door {
    x = DOOR_X; y = DOOR_Y; w = DOOR_W; h = DOOR_H;  // room coordinates, multiples of 8
    hs_x = DOOR_HS_X; hs_y = DOOR_HS_Y;  // walk-to point, relative to x/y
    dir = NORTH;                         // which way actors face on arrival
    name = "the door";
    states = { { DOOR_HS_X, DOOR_HS_Y, "door_open.bmp" } };
    state = 0;
    verb(int vrb, int objA, int objB) { case LookAt: ... case Use: ... }
}
```

(Knock Knock's numbers come from `scene.sch`, which its `assets.py` writes:
see [Numbers for the scripts](#numbers-for-the-scripts).) State 0 shows the
background as painted; state *n* draws the *n*-th image of `states`, each with
its own walk-to point. Paint the default look into the background and give
objects images only for the states that change it. An object without
`states` (Knock Knock's street lamp) is just a clickable, named area of the
background. Objects of class `ClassUntouchable` are ignored by `getObjectAt`;
Knock Knock uses one to hold the cursor picture.

After changing an object's state that alters where actors can walk, update
the boxes with `setBoxFlags` and call `createBoxMatrix()`.

### Actors and walking

Three settings decide how a walk looks, and they have to agree:

* **Frame rate.** `VAR_TIMER_NEXT` is how many 60 Hz ticks each game frame
  lasts: 2 gives 30 frames a second, 4 (the default) gives 15.
* **Walk speed.** `setActorWalkSpeed(x, y)` is how many pixels the actor
  moves per frame, horizontally and vertically.
* **Animation speed.** `setActorAnimSpeed(n)` shows the next picture of the
  current animation every *n* frames. The default, 0, advances it on every
  frame: far too fast for a walk cycle, the legs blur while the actor moves
  at a normal pace.

Choose the animation speed so the feet keep pace with the ground. One cycle
of the walk animation covers two steps; if the feet are *s* pixels apart in
the stride pictures, a cycle should take `2s / x` frames, so

    n = 2s / (x * pictures in the cycle)

Knock Knock's hero has a four-picture cycle with feet 12 px apart and walks
2 px a frame at 30 frames a second: a new picture every 3 frames (its
`main` shows the arithmetic). Four pictures per cycle is the useful minimum;
with two, the legs only snap between together and apart. The animation speed
applies to every animation of that actor, talking included, and `initActor()`
resets both speeds, so set them after it.

### Speech and printed text

Speech (`egoSay`, `actorSay`) appears over the speaker, in its talk colour,
and disappears after a delay; `waitForMessage()` waits for it. The engine
wraps lines to the space between the speaker and the nearer screen edge, so
speakers near an edge get narrow columns. An actor without a costume is an
invisible speaker (Knock Knock's voice behind the door). Text that must stay
on screen, like "THE END", is drawn with the `printText` opcodes, which
ScummC names `cursorPrintBegin/At/Color/Center/End` and `cursorPrint("...")`.

### Idle: when the game waits for the player

`wait_idle`, `wait_until` and `expect idle` need to know when the game is
ready for the next action. By default the harness goes by a convention:
input is enabled, no cutscene runs, nobody talks, no sentence is pending and
the player's actor stands still. A game that never calls `userPutOn()` never
becomes idle by it.

A game that waits for the player in other ways (input left on during a
dialogue, say) can decide itself: declare a variable or bit variable named
`awaitingPlayer` and keep it nonzero exactly while the game waits for the
player. The harness then goes by it alone (the `declared-idle` test fixture
does this with input off for good). See
[Idle](bridge-protocol.md#idle).

## 5. Assets from code

`maniac.assets`, imported by `assets.py`, writes everything ScummC reads:

```python
from maniac.assets import (Box, Palette, Prop, check_size, coverage, layout_floor, make_charset,
                           paste, save_bmp, save_zplane, shadow_table, sprite, write_boxes,
                           write_defines, write_still_costume)
```

`maniac build` runs it as `assets.py OUT_DIR`; everything it writes goes in
`OUT_DIR`.

### Palette

A room has one 256-colour palette, taken from its background image. Object
images, the cursor and text all index into it. A workable layout:

| Indices | Use |
|---|---|
| 0–15 | The EGA colours (`Palette()` starts with them); text colours like 15 (white) and 14 (yellow) come from here. |
| 16– | Scene colours: `pal.add("brick", (122, 52, 44))`, `pal.ramp("sky", dark, light, 8)`. |
| 224–239 | Costume colours (see below). |
| 255 | The cursor's transparent colour. |

### Images

Draw with Pillow on a mode `"P"` image whose pixel values are palette
indices, then `save_bmp(img, OUT / "street.bmp", pal)`. Room and object
images need widths and heights that are multiples of 8 (`check_size` tells
you early). `sprite(rows, key, outline=None)` turns ASCII art into an image,
handy for characters and small props, and `paste` composites with index 0 as
transparent.

### Costumes

A costume picture is an indexed BMP with its own 16- or 32-entry palette;
pixel value *i* is drawn with room colour `first + i`, where
`palette([first-last])` in the `.scost` file sets `first`. Pixel 0 is
transparent. So: put the actor's colours in the room palette at 224 and up,
and draw the frames with values 1, 2, 3, ... (`save_bmp(..., ncolors=16)`).

`hero.scost` defines the animations the engine plays by itself (`init`,
`walk`, `stand`, `talkStart`, `talkStop`) for directions `E W N S`;
`flags = FLIP;` lets the engine mirror east-facing frames for west.

For a picture that never moves (a prop, a light), `assets.py` can write the
costume itself: `write_still_costume(OUT / "light.scost", "light_cone.bmp",
position)` defines `init` and `stand` showing that picture, its top left
corner at `position` from the actor's feet, in room colours 224–239 unless
`colors=(first, last)` says otherwise.

### Walkboxes

Actors walk inside boxes. `write_boxes(OUT / "street.box", [Box.rect(x1, y1,
x2, y2)])` writes the file a room uses as `boxd = "street.box";`. Boxes
connect when they share an edge segment (the same x for vertical edges, the
same y for horizontal ones); the route matrix between them is computed for
you. A named box (`Box.rect(..., name="porch")`) becomes a symbol scripts can
use, e.g. with `setBoxFlags`.

### Depth: walking behind scenery

Actors are drawn over the room's background, so anything painted into it, a
lamp post, a pillar, a table, is behind them unless the room says otherwise.
For scenery standing on a rectangular floor, describe each piece as a `Prop`
and let `layout_floor` produce the walkboxes and the z-planes together:

```python
lamp = Image.new("P", (W, H), 0)
street_lamp(ImageDraw.Draw(lamp), 1, 1)          # the same code as the background
floor = layout_floor(FLOOR, [Prop(LAMP_BASE, lamp)])
write_boxes(OUT / "street.box", floor.boxes)
for n, plane in enumerate(floor.zplanes, 1):
    save_zplane(plane, OUT / f"street_z{n}.bmp")
```

and list the planes in the room, plane 1 first:
`zplane = { "street_z1.bmp" };`. `FLOOR` is the walkable area and a prop's
footprint (`LAMP_BASE`) is where it stands on the floor, both as inclusive
room coordinates. Actors walk around a prop, are hidden behind it while their
feet are further back than its front edge, and are drawn over it from there
on. The mask is a room-sized image, non-zero where the prop is drawn; drawing
it with the same function as the background keeps the two from drifting
apart.

How it works, for rooms that need something else:

* **Z-planes** are masks the size of the room (the build fails on any other
  size): every set pixel is scenery that can cover actors. `save_zplane`
  writes one from a Pillow image (any non-zero pixel is set).
* **Box masks** say which plane covers the actors standing in a box:
  `Box.rect(..., mask=n)` hides them behind plane *n*'s pixels; mask 0 (the
  default) keeps them in front of everything.
* The engine clips an actor against **one** plane only, so a plane must hold
  *everything* in front of the boxes that use it. `layout_floor` therefore
  nests them: plane 1 holds the nearest props, plane 2 those and the next
  nearest, and so on; props at the same depth share a plane. A room can have
  at most 7. (The `depth` test fixture checks this against the engine.)

### Light and shadow: translucent actors

SCUMM v6 can't blend colours, but it can recolour: an actor in *shadow mode*
doesn't paint its own pixels, it replaces each pixel under it with that
pixel's entry in the room's *shadow table*. A table that darkens makes
shadows; one that brightens makes light. Knock Knock's street lamp casts its
light this way, and the hero is lit when he stands in it. From its
`assets.py`:

```python
LIGHT = (330, 300, 220)                      # red, green, blue scale; 256 = unchanged
under = {colours of the background inside the cone} | {the hero's colours}
first, last = pal.shade("lit", sorted(under), LIGHT)     # before saving the room image
write_still_costume(OUT / "light.scost", "light_cone.bmp", (x0 - LIGHT_X, y0 - LIGHT_Y))
write_defines(OUT / "scene.sch", {"LIGHT_FIRST": first, "LIGHT_LAST": last, ...})
```

and from its room's entry script:

```c
setRoomShadow(LIGHT_RED, LIGHT_GREEN, LIGHT_BLUE, LIGHT_FIRST, LIGHT_LAST);
setCurrentActor(light);
initActor();
setActorCostume(lightCost);       // one picture: the cone; its colours don't matter
setActorShadowMode(32);           // every pixel of the costume recolours
setActorIgnoreBoxes();
putActorAt(light, LIGHT_X, LIGHT_Y, Street);
```

How the engine builds the table decides what you have to provide:

* `setRoomShadow(r, g, b, first, last)` scales every palette colour by
  r/256, g/256, b/256 and picks the **nearest colour among entries
  first..last**. Without the right colours in that range, light turns things
  the wrong hue. `Palette.shade` adds exactly the colours the engine will
  look for; `shadow_table` computes the table the engine will build. (The
  `light` test fixture checks it against the engine.)
* Scaling multiplies, so black stays black: light shows on lit surfaces, not
  on a night sky.
* There is one table per room, rebuilt from the room's palette. Room changes
  reset it, so call `setRoomShadow` in the room's entry script.
* Actors are drawn in order of their y position, and a translucent actor
  recolours only what is drawn before it. Stand it on the last row of the
  room view to light everyone on the floor.

### Text and fonts

Text needs a charset. `make_charset` renders a TrueType font into one:

```python
make_charset(OUT / "text.char", "press-start-2p", 8, style="outline", line_gap=2)
```

and the room declares it with `chset font @ 1 = "text.char";`.

* Fonts are rendered without anti-aliasing, so use pixel fonts at their
  design size or a multiple of it. The toolchain ships **Press Start 2P**
  (8 px, SIL Open Font License 1.1); its license file is copied next to the
  build output. Any other `.ttf`/`.otf` works by path.
* `style="outline"` (default) or `"shadow"` keeps text readable over busy
  backgrounds; the outline uses room colour `outline_color` (default 0).
* A bitmap font in ScummC's BMP layout (`NAME.bmp`) is compiled automatically
  when a script refers to `"NAME.char"` and nothing else made it.

### Numbers for the scripts

Positions and other numbers `assets.py` works out reach the scripts through a
header: `write_defines(OUT / "scene.sch", {"DOOR_X": 208, ...})` writes
`#define`s, and the script includes it. Knock Knock lays its scene out from a
few lines in `assets.py` (the top of the pavement, the wall, the lamp, the
door) and puts every position its script needs in `scene.sch`, so moving
something is one edit. Object declarations take the defines as they take
numbers; compute anything else in `assets.py`.

## 6. Playtests

A playtest is a walkthrough with assertions; `maniac play` exits 0 when it
passes. Knock Knock's `playtest.txt` is a complete one.

```
wait_idle 3000                # the intro
expect room Street
expect bitvar introDone 1
expect said "This is the place."
click_verb Use
click_object door
wait_until 600 object door state 1
expect object door drawn true
wait_idle 5000
expect printed "THE END"
expect idle
```

**Names.** Refer to things by the names of your scripts: the numbers are
assigned by the linker. `maniac build` saves the mapping as `symbols.json`,
and the harness looks names up there: rooms, objects, actors, verbs,
variables, bit variables, scripts and named walkboxes. Objects, actors and
verbs can also be given by the name the player sees (`click_object the door`).

**Lines.** One bridge command or expectation per line. `#` starts a comment
at the beginning of a word, outside quotes; quote arguments with spaces.

**Expectations.**

* `room`, `var`, `bitvar`, `state OBJ`, `has`, `lacks`, `idle`: the game's
  state. `var` and `bitvar` compare for equality.
* `said TEXT` and `printed TEXT`: something said or printed so far in the
  playtest contains TEXT (case ignored). Anything earlier counts, so check a
  line soon after the step that causes it.
* `actor`, `verb`, `object REF FIELD [OP] VALUE`, `pixel X Y FIELD ...`,
  `text FIELD ...`, `game FIELD ...` (the whole state): any field of what the
  bridge reports, a dotted path reaching inside (`drawn.hidden`, `rect.1`),
  compared as text or with `== != < <= > >=`.
* `warned TEXT`: the engine warned. Any engine warning no `expect warned`
  accounts for fails the playtest.
* `wait_until MAX EXPECTATION` runs the game a frame at a time until the
  expectation holds, instead of guessing a number of frames.

**Rendering.** What the engine drew is part of the state, so rendering is
asserted like anything else: whether scenery hides an actor (`expect actor
hero drawn.hidden > 0`), which pose it shows (`drawn.limbs`), which layer is
on top at a point (`expect pixel X Y layer background`), where text is and
in which colours (`expect text ...`). See
[What is on screen](bridge-protocol.md#what-is-on-screen).

The full command and expectation reference is in
[bridge-protocol.md](bridge-protocol.md#playtest-scripts).

## 7. Debugging

* **Build errors** print the failing tool's command and output; `warnings`
  in the build's JSON are things that compile but rarely do what was meant.
* **The engine crashed or exited**: `tools/maniac log` shows its output.
  Script errors also come back as `{"event":"fatal",...}` and end the
  session; an error while the game starts ends it at once, and `start` shows
  it.
* **Engine warnings** (the engine let a script do something wrong) are
  events: `look` shows them, playtests fail on them.
* **What is running**: `tools/maniac do scripts` lists the live script slots
  by name; `do events` drains dialogue, printed text, room changes and
  warnings; `do var NAME` reads any variable.
* **The game never becomes idle**: see [Idle](#idle-when-the-game-waits-for-the-player).

## 8. Pitfalls

* `voice` is a ScummC keyword (it declares sounds); don't name an actor that.
* Image sizes and object positions must be multiples of 8.
* An actor walks over scenery it should pass behind: the scenery needs a
  z-plane and the boxes behind it a mask. See
  [Depth](#depth-walking-behind-scenery).
* Legs a blur while the actor walks at a normal pace: no animation speed is
  set. See [Actors and walking](#actors-and-walking).
* Part of an actor is invisible, or changes colour near a translucent actor:
  costume pixels that map to room colour 13 are drawn through the shadow
  table even without shadow mode (the engine's convention for costume
  shadows), and the table is "unchanged" until a script sets one, so those
  pixels show what is behind the actor. Keep costume palettes
  (`palette([first-last])`) clear of 13 unless that is what you want;
  `maniac build` warns when one isn't.
* Light that comes out the wrong colour: the shadow table's range is missing
  the lit colour of something under it. Build the range with
  `Palette.shade` from everything the light can fall on, actors included.

## 9. References

* [bridge-protocol.md](bridge-protocol.md): every bridge command, the state
  and what is on screen, the playtest reference.
* ScummC's function reference: `build/src/scummc-*/man/functions/*.xml`;
  engine variables: `toolchain/share/scummc/include/scummVars6.s`.
* [development.md](development.md): working on the toolkit itself.
