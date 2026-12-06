# Making a game

This guide walks through building a SCUMM v6 game with Maniac Machines, using
[Knock Knock](../tests/fixtures/knock-knock) — the smallest complete game: one
room, one hero, one door, one joke — as the running example. Read its three
source files alongside this page; together they are about 650 lines.

Games made with the toolkit must be original works: no recreations of
existing games, their characters, art or music.

Knock Knock is also a fixture of the test suite (`tools/test knock-knock`),
so it is guaranteed to build and play with the current toolkit.

## What a game depends on

A game uses three things from the toolkit, which stay stable: `maniac.assets`
(the only module its `assets.py` imports), the playtest language, and the
`tools/maniac` command line. Everything else in `harness/maniac/` is the
toolkit's own business and may change.

## Where games live

Anywhere: every command takes the game's directory. Keep your games in their
own repositories, or in `games/` inside this checkout, which git ignores.
Build output goes to `build/games/NAME/` unless you pass `-o DIR`.

## The loop

```sh
tools/maniac build path/to/my-game            # compile sources into build/games/my-game
tools/maniac start path/to/my-game            # (re)build and launch headless, frame-stepped
tools/maniac look                             # state, what is drawn, new events (--shot: + screenshot)
tools/maniac do "click_verb Use" "click_object door" "wait_idle 5000" screenshot
tools/maniac play path/to/my-game/playtest.txt
tools/maniac stop
```

`start` builds a directory of sources before launching it; a directory that
already holds compiled game data (`scummc6.000`) is launched as is. Add
`--window --realtime` to watch and play it yourself.

`look` reports what is drawn as well as the game state: each actor's visible
and hidden pixels and pose, which objects are drawn, where text is. Turn what
you check into playtest expectations (see Playtests). Screenshots
(`look --shot`, or `screenshot` in `do` and playtests) remain the way to
judge how the art looks.

## Anatomy of a game directory

| File | Role |
|---|---|
| `*.scc` | Scripts and room definitions, in ScummC's C-like language. Each file compiles to one room object file; all are linked together. |
| `*.sch` | Headers shared between `.scc` files (optional). |
| `*.scost` | Costume (actor animation) definitions, written by hand or by `assets.py` (`write_still_costume` for a picture that never moves). `NAME.scost` also produces `NAME_anim.sch` with the animation numbers. |
| `assets.py` | Draws generated images, walkboxes and charsets into the output directory (optional). |
| hand-made assets | `.bmp .gif .box .voc .mid .char .cost` files are copied to the output directory, keeping subdirectories. |
| `playtest.txt` | A walkthrough the harness can replay (see below). |

`maniac build` runs, in order: `assets.py OUT_DIR`, ScummC's `char` for any
charset still missing, `cost` for every `.scost` (yours and those `assets.py` wrote), `scc` for every `.scc` and
`sld` to link, which also writes `symbols.json` (see Playtests). Everything lands in `build/games/NAME/` (or `-o DIR`); a failing
step prints the exact command and the tool's output.

## Scripts: the minimum a game needs

SCUMM games bring their own user interface: the engine only reports clicks
and keys to scripts. `knockknock.scc` shows the smallest working set:

* **`main`** is started by the engine. It points the engine at the game's
  scripts (`VAR_VERB_SCRIPT`, `VAR_SENTENCE_SCRIPT`, `VAR_CUTSCENE_START_SCRIPT`,
  `VAR_CUTSCENE_END_SCRIPT`), sets the height of the room view
  (`setScreen(0, 176)`: rows 176-199 are left for the verbs; `setScreen(0,
  200)` gives the room the whole screen), selects a charset, creates the
  player's actor and sets `VAR_EGO`, sets up the verbs and the cursor,
  enables input (`cursorOn(); userPutOn();`) and starts the first room.
* **The input handler** (`VAR_VERB_SCRIPT`) receives `(area, cmd, button)` for
  every click and key: area 1 is a verb (`cmd` is its id; a verb's key gives
  the same), 2 the room, 4 a key. Knock Knock remembers the chosen verb, and a
  click on an object queues `doSentence(currentVerb, obj, 0, 0)`; a click
  anywhere else walks there.
* **The sentence handler** (`VAR_SENTENCE_SCRIPT`) runs queued sentences: walk
  to the object, then start the object's code for that verb.
* **Verbs** are the engine's on-screen buttons: text (or an image) at a
  position, with colours for normal, highlighted (under the pointer: the
  engine does this itself) and dimmed. `setCurrentVerb(v); initVerb();
  setVerbName("Look at"); setVerbXY(x, y); ... setVerbOn(); redrawVerb();`
  creates one. A verb's text can show variables: Knock Knock's sentence line
  is a verb named `"%v{currentVerb} %n{hoverObj}"` (the name of the verb in
  `currentVerb`, then of the object in `hoverObj`), kept up to date by a
  script that watches the pointer with `getObjectAt` and calls `redrawVerb()`
  when the object under it changes; while it would only say "Walk to", the
  default, it is switched off (`setVerbOff()`), so it appears when a click
  will do something. Inventory and dialogue choices are verbs too. Size the
  verb area to what it holds: Knock Knock's two rows (sentence line, three
  verbs) take 24 rows of the screen.
* **Cutscene start/end scripts** hide the cursor and block input while a
  `cutscene() { ... }` block runs, and restore them afterwards.
* **Rooms** declare their background (`image`), walkboxes (`boxd`), charsets
  (`chset`), costumes (`cost`), objects and a `local script entry()` that runs
  each time the room is entered.

The harness considers the game *idle* — ready for the next action — when input
is enabled, no cutscene runs, nobody talks, no sentence is pending and the
player's actor stands still. A game that never calls `userPutOn()` never
becomes idle and `wait_idle` will time out.

ScummC's function reference is in `build/src/scummc-*/man/functions/*.xml`
(one file per function); the engine variables are declared in
`toolchain/share/scummc/include/scummVars6.s`.

## Assets from code

`maniac.assets` (importable from `assets.py`) writes everything ScummC reads:

```python
from maniac.assets import (Box, Palette, Prop, check_size, coverage, layout_floor,
                           make_charset, paste, save_bmp, save_zplane, shadow_table,
                           sprite, write_boxes, write_defines, write_still_costume)
```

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

Draw with Pillow on a mode `"P"` image whose pixel values are palette indices,
then `save_bmp(img, OUT / "street.bmp", pal)`. Room and object images need
widths and heights that are multiples of 8 (`check_size` tells you early).
`sprite(rows, key, outline=None)` turns ASCII art into an image — handy for
characters and small props — and `paste` composites with index 0 as
transparent.

### Objects

```c
object door {
    x = 208; y = 48; w = 32; h = 56;    // room coordinates, multiples of 8
    hs_x = 22; hs_y = 62;               // walk-to point, relative to x/y
    dir = NORTH;                        // which way actors face on arrival
    name = "the door";
    states = { { 22, 62, "door_open.bmp" } };
    state = 0;
    verb(int vrb, int objA, int objB) { case LookAt: ... case Use: ... }
}
```

State 0 shows the background as painted; state *n* draws the *n*-th image
of `states` (each with its own walk-to point). Paint the default look into the
background and give objects images only for the states that change it. An
object without `states` (Knock Knock's street lamp) is just a clickable,
named area of the background.
Objects of class `ClassUntouchable` are ignored by `getObjectAt` — Knock Knock
uses one to hold the cursor picture.

### Costumes

A costume picture is an indexed BMP with its own 16- or 32-entry palette;
pixel value *i* is drawn with room colour `first + i`, where
`palette([first-last])` in the `.scost` file sets `first`. Pixel 0 is
transparent. So: put the actor's colours in the room palette at 224 and up,
and draw the frames with values 1, 2, 3, ... (`save_bmp(..., ncolors=16)`).

`hero.scost` defines the animations the engine plays by itself — `init`,
`walk`, `stand`, `talkStart`, `talkStop` — for directions `E W N S`.
`flags = FLIP;` lets the engine mirror east-facing frames for west.

### Walking: speed and animation

Three settings decide how a walk looks, and they have to agree with each
other:

* **Frame rate.** `VAR_TIMER_NEXT` is how many 60 Hz ticks each game frame
  lasts: 2 gives 30 frames a second, 4 (the default) gives 15.
* **Walk speed.** `setActorWalkSpeed(x, y)` is how many pixels the actor moves
  per frame, horizontally and vertically.
* **Animation speed.** `setActorAnimSpeed(n)` makes the actor's costume show
  the next picture of its current animation every *n* frames. The default, 0,
  advances it on every frame, which is far too fast for a walk cycle at
  30 frames a second: a two-picture cycle then swaps the legs 30 times a
  second while the actor itself moves at a normal pace.

Choose the animation speed so the feet keep pace with the ground. One cycle
of the walk animation covers two steps; if the feet are *s* pixels apart in
the stride pictures, a cycle should take `2s / x` frames, so

    n = 2s / (x * pictures in the cycle)

Knock Knock's hero has a four-picture cycle (near leg forward, far leg
passing, far leg forward, near leg passing) with feet 12 px apart, walks 2 px
a frame at 30 frames a second, and so uses `setActorAnimSpeed(3)`: a new
picture every 3 frames, 10 a second. Four pictures per cycle is the useful
minimum; with two, the legs only snap between together and apart.

The animation speed applies to every animation of that actor, talking
included. `initActor()` resets both speeds (walk speed to 8, 2; animation
speed to 0), so set them after it.

### Walkboxes

Actors walk inside boxes. `write_boxes(OUT / "street.box", [Box.rect(8, 142, 312, 172)])`
writes the file a room uses as `boxd = "street.box";`. Boxes connect when
they share an edge segment (the same x for vertical edges, the same y for
horizontal ones); the route matrix between them is computed for you. A named
box (`Box.rect(..., name="bridge")`) becomes a symbol scripts can use, e.g.
with `setBoxFlags`.

### Depth: walking behind scenery

Actors are drawn over the room's background, so anything painted into it — a
lamp post, a pillar, a table — is behind them unless the room says otherwise.
For scenery standing on a rectangular floor, describe each piece as a `Prop`
and let `layout_floor` produce the walkboxes and the z-planes together:

```python
lamp = Image.new("P", (W, H), 0)
street_lamp(ImageDraw.Draw(lamp), 1, 1)          # same code as the background
floor = layout_floor((8, 142, 312, 172), [Prop((90, 160, 101, 165), lamp)])
write_boxes(OUT / "street.box", floor.boxes)
for n, plane in enumerate(floor.zplanes, 1):
    save_zplane(plane, OUT / f"street_z{n}.bmp")
```

and list the planes in the room, plane 1 first:
`zplane = { "street_z1.bmp" };`. A prop's *footprint* is where it stands on
the floor (inclusive room coordinates). Actors walk around it, are hidden
behind the prop while their feet are further back than its front edge, and
are drawn over it from there on. The mask is a room-sized image, non-zero
where the prop is drawn; drawing it with the same function as the background
keeps the two from drifting apart.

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
  at most 7.

Check the result in playtests from what the engine drew: `expect actor hero
drawn.hidden > 0` (scenery hides part of him) and `expect pixel 96 146 layer
background` (at that point the lamp is in front). The bridge also reports each
actor's `walkbox` and the `zplane` the engine clips it against.

### Light and shadow: translucent actors

SCUMM v6 can't blend colours, but it can recolour: an actor in *shadow mode*
doesn't paint its own pixels, it replaces each pixel under it with that
pixel's entry in the room's *shadow table*. A table that darkens makes
shadows; one that brightens makes light. Knock Knock's street lamp casts its
light this way, and the hero is lit when he stands in it:

```python
LIGHT = (330, 300, 220)                      # red, green, blue scale; 256 = unchanged
CONE = [(90, LAMP_TOP + 12), (101, LAMP_TOP + 12), (128, FLOOR[3]), (64, FLOOR[3])]
under = {colours of the background inside CONE} | {the hero's colours}
first, last = pal.shade("lit", sorted(under), LIGHT)     # before saving the room image
# the cone, as a costume of one picture placed from the same numbers
write_still_costume(OUT / "light.scost", "light_cone.bmp", (x0 - LIGHT_X, y0 - LIGHT_Y))
write_defines(OUT / "scene.sch", {"LIGHT_FIRST": first, "LIGHT_LAST": last, ...})
```

```c
#include "scene.sch"
// in the room's entry script:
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
  the wrong hue. `Palette.shade` adds exactly the colours the engine will look
  for; `shadow_table` computes the table the engine will build, to check it
  in `assets.py` or a test.
* Scaling multiplies, so black stays black: light shows on lit surfaces, not
  on a night sky.
* There is one table per room, rebuilt from the room's palette. Room changes
  reset it, so call `setRoomShadow` in the room's entry script.
* Actors are drawn in order of their y position, and a translucent actor
  recolours only what is drawn before it. Put it at the bottom of the room
  view (Knock Knock's stands at y = 175, below the floor) to light everyone
  on the floor.
* Numbers computed in `assets.py` reach the scripts through a header:
  `write_defines` writes `#define`s that the `.scc` includes. Knock Knock's
  `scene.sch` carries every position its script needs (the door, the lamp,
  where the hero starts), so a layout change is made once, in `assets.py`.

Playtests see it: the translucent actor's `drawn.translucent` is true, and
`pixel` lists it in `tinted_by` (`expect pixel 80 152 tinted_by_symbols.0
light`) and gives the colour shown (`rgb`).

### Text and fonts

Text needs a charset. `make_charset` renders a TrueType font into one:

```python
make_charset(OUT / "text.char", "press-start-2p", 8, style="outline", line_gap=2)
```

and the room declares it with `chset font @ 1 = "text.char";`.

* Fonts are rendered without anti-aliasing, so use pixel fonts at their design
  size or a multiple of it. The toolchain ships **Press Start 2P** (8 px,
  SIL Open Font License 1.1); its license file is copied next to the build
  output. Any other `.ttf`/`.otf` works by path.
* `style="outline"` (default) or `"shadow"` keeps text readable over busy
  backgrounds; the outline uses room colour `outline_color` (default 0).
* A bitmap font in ScummC's BMP layout (`NAME.bmp`) is compiled automatically
  when a script refers to `"NAME.char"` and nothing else made it.

Speech (`egoSay`, `actorSay`) appears over the speaker, in its talk colour,
and disappears after a delay; `waitForMessage()` waits for it. The engine
wraps lines to the space between the speaker and the nearer screen edge, so
speakers near an edge get narrow columns. An actor without a costume is an
invisible speaker (Knock Knock's voice behind the door). Text that must stay
on screen, like "THE END", is drawn with the `printText` opcodes, which ScummC
names `cursorPrintBegin/At/Color/Center/End` and `cursorPrint("...")`.

## Playtests

A playtest is a walkthrough with assertions; `maniac play` exits 0 when it
passes. Refer to things by the names of your scripts — the numbers are
assigned by the linker. `maniac build` saves the mapping as `symbols.json`
next to the game data, and the harness looks names up there: rooms, objects,
actors, verbs, variables, bit variables, scripts and named walkboxes. Objects,
actors and verbs can also be given by the name the player sees (`"the door"`).

```
wait_idle 3000                # intro
expect room Street
expect bitvar introDone 1
expect said "This is the place."
expect state door 0
click_verb Use
click_object door
wait_idle 5000
expect said "Who's there?"
expect printed "THE END"
expect idle
screenshot
```

Engine warnings (a script did something wrong that the engine let pass) show
up in `look` and fail a playtest unless an `expect warned "..."` line
accounts for them, so a mistake doesn't go unnoticed in the engine log.

Rendering can be asserted too, from what the engine drew rather than from a
screenshot: whether an actor is behind scenery (`expect actor hero
drawn.hidden > 0`), which pose it shows (`drawn.limbs`), what is on screen at
a point (`expect pixel 96 146 layer background`), where text is and in which
colour (`expect text ...`). `wait_until MAX EXPECTATION` runs the game until
something happens, instead of guessing a number of frames. Knock Knock's
playtest uses all of these.

The full command and expectation list is in
[bridge-protocol.md](bridge-protocol.md#playtest-scripts) (see also
[What is on screen](bridge-protocol.md#what-is-on-screen)).

## Pitfalls

* `voice` is a ScummC keyword (it declares sounds); don't name an actor that.
* Image sizes and object positions must be multiples of 8.
* An actor walks over scenery it should pass behind: the scenery needs a
  z-plane and the boxes behind it a mask. See
  [Depth](#depth-walking-behind-scenery).
* Legs a blur while the actor walks at a normal pace: no animation speed is
  set, so the walk cycle advances every frame. See
  [Walking](#walking-speed-and-animation).
* Global scripts must live inside a `room` block; `local script` belongs to
  that room only.
* Object and actor ids come from the linker; scripts use symbols, playtests
  use names.
* After changing an object's state that alters where actors can walk, update
  boxes with `setBoxFlags` and call `createBoxMatrix()`.
* Part of an actor is invisible, or changes colour near a translucent actor:
  costume pixels that map to room colour 13 are drawn through the shadow
  table even without shadow mode (the engine's convention for costume
  shadows), and the table is "unchanged" until a script sets one, so those
  pixels show what is behind the actor. Keep costume palettes
  (`palette([first-last])` in the `.scost`) clear of index 13 unless that is
  what you want; `maniac build` warns when one isn't.
* Light that comes out the wrong colour: the shadow table's range is missing
  the lit colour of something under it. Build the range with `Palette.shade`
  from everything the light can fall on, actors included.
