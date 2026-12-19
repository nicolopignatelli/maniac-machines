# Agent bridge protocol

Our ScummVM build (`toolchain/bin/scummvm`) contains an *agent bridge*
(`engine/agent_bridge/`) that lets a program drive a running SCUMM game.
The environment variables that enable and configure it are listed at the
top of `engine/agent_bridge/agent_bridge.h`. `maniac start` sets them, and
configures headless runs (`maniac.engine.runtime.session.start`).

## Wire format

* The client sends one command per line. Arguments are separated by spaces;
  double quotes hold an argument with spaces.
* The engine answers each command with exactly one JSON line:
  `{"ok":true,"frame":N,...}` or `{"ok":false,"frame":N,"error":"..."}`.
* Strings are the engine's bytes, those past ASCII as `\u00XX` escapes:
  files' paths in UTF-8, the game's text in the Studio's code page
  (`maniac.engine.resources.text`), as the engine draws it.
* Lines with an `"event"` key are notifications nobody asked for:
  * `hello` on connect, with the `protocol` version, the `game` and the
    `mode`. The server refuses an engine that speaks another version.
  * `fatal` when the engine hits a script or engine error; the process then
    exits. A command that was waiting for frames gets
    `{"ok":false,...,"fatal":true}` first. Errors while the game starts,
    before the bridge is up, end the process too (instead of opening
    ScummVM's debugger), and `maniac start` reports them.
* One client at a time. Disconnecting is fine; the engine waits for the next
  client (in stepped mode the game is frozen meanwhile).

## Time

* **stepped** mode: the game only advances on `step` / `wait_idle`. A *frame*
  is one iteration of the SCUMM main loop (one `scummLoop`, ~1/15 s of game
  time at the default `VAR_TIMER_NEXT` of 4 jiffies). The engine does not
  sleep between frames, so stepping is as fast as the CPU allows.
* **realtime** mode: the game runs at normal speed; commands are served
  between frames.

Game logic is deterministic in stepped mode given the same inputs and `seed`,
and so is sound: a stepped session has no audio device, and the bridge mixes
each frame's sound itself, as long as the frame lasts in game time (see
[What is heard](#what-is-heard)). A sound lasts the same number of frames on
every run, however fast the game is stepped. Realtime sessions play sound
through the audio device, to be listened to.

## Input

Input commands (`mouse`, `click*`, `key`) do not act immediately: they append
*actions* to a queue, and the bridge releases **one action per frame**, the way
a real player's input arrives. A click is two actions — the pointer moves on
one frame and the button is pressed and released on the next — because game
scripts commonly track the hovered object from the pointer position and read
it when the click arrives. So `click_verb 9` followed by `click_object 34`
takes four frames to deliver. `wait_idle` never reports idle while input is
still queued; `step` delivers queued input as it runs.

## Commands

The bridge describes its own commands: `tools/maniac do help` lists each
one's arguments with their kinds, its reply fields and what it does. They
are declared in one table, `engine/agent_bridge/agent_bridge_commands.h`,
which the bridge dispatches from and `help` reports. The bridge checks
arguments before running a command, and a reply's error says what was wrong.

Arguments of kind `object`, `verb`, `var` and `bitvar` are numbers;
`tools/maniac` also takes names for them (see
[Names instead of numbers](#names-instead-of-numbers)).

### Coordinates

* *Screen* coordinates are the 320x200 frame the player sees. The room view
  starts at `screen.main_top` and is `screen.main_h` high; verbs/inventory are
  below it.
* *Room* coordinates are what scripts use (`putActorAt`, object positions),
  and what a game's scenes declare. `screen_x = room_x - screen.scroll_x`,
  `screen_y = room_y + screen.main_top`.
* The rule: the scene and the story are in room coordinates; what is on
  screen (`pixel`, `region`, `drawn` rectangles, `text`, `mouse`, `click`,
  verbs) is in screen coordinates. `click_room`, `pixel ... room` and
  `region ... room` take room coordinates for what the room view shows, so
  a spot of a scrolling room can be named wherever the camera is.
* Objects report both (`x,y,w,h` in room space and `screen:[x,y,w,h]`), plus
  `walk:[x,y]`, the room point actors walk to for the object's current state,
  and `on_screen`: whether the room view shows the point `click_object`
  clicks. Actors in the room report `on_screen` too.
* A room wider than the screen scrolls: `camera.x` is the room column at the
  screen's centre, between `camera.min_x` and `camera.max_x` (half a screen
  in from the room's edges); `screen.scroll_x` is the room column at the
  screen's left edge. `camera.mode` is `follow` (it follows the actor
  `camera.follows`, scrolling once they near the screen's edge), `pan` (it
  scrolls to `camera.dest_x` on a script's say and stays) or `normal`;
  `camera.moving` says it moved during the last frame or still has
  somewhere to go. In ScummC games the room scrolls by single pixels (the
  engine, patched; originally v6 scrolled by columns of 8), and following
  an actor the camera keeps their pace: walking on past three quarters of
  the screen, they keep their place on screen while the room scrolls; once
  they stop, it centres them at the same pace. Panning, it moves up to 8
  pixels a frame.
* Actors are listed when they have a costume or are in the current room
  (invisible actors without a costume can still speak). Each reports its
  `walkbox` and the `zplane` the engine clips it against when drawing: 0
  means in front of all scenery, *n* means hidden behind the pixels of the
  room's z-plane *n* (it follows the walkbox's mask).
* Verbs report `name`, the text as the engine draws it: codes such as
  `%v{verb} %n{object}` in a sentence line or a dialogue choice are expanded.
  Their `mode` is `visible`, `dimmed` or `hidden` (which includes verbs put
  away with `saveVerbs`); `pointed` means the pointer is on it (as the
  engine finds the verb a click hits), `highlighted` that it is drawn in
  its `hicolor` for that (a text verb with one); `clipped` that the
  screen's right edge cuts its text (the engine doesn't wrap a verb);
  `object` is the object whose picture an image verb
  shows (an inventory slot's item; 0 for other verbs).

### Idle

`wait_idle`, the `idle` flag and playtests' `expect idle` ask whether the
game waits for the player. The engine has no such notion, so the bridge
goes by how the interface every game runs on is scripted: no cutscene runs,
input is enabled (`userPutOn()`), nobody talks, no sentence is pending and
the player's actor stands still. Nor is the game idle while injected input
is still queued, nor while the camera moves (a frame moved it): clicks in
room coordinates (`click_room`, `click_object`) become screen points when
they are queued, so the room must hold still under them.

### What is on screen

The engine composes each frame from layers: the room background with the
objects drawn into it, the actors over that in the order the engine draws
them (each clipped by its z-plane), and text on top. Our ScummVM records what
each actor, object and text draw put on screen (a patch, see
`patches/`), so the bridge can report the picture as data. Checking rendering
doesn't need a screenshot:

* Each actor's `drawn` is its last costume draw, or `null` if it isn't on
  screen (not in the room, hidden, no costume): `rect` (screen bounding box of
  the pixels written), `written` (pixels the draw put on screen), `visible`
  (those not covered by actors drawn later or by text), `hidden` (pixels its
  z-plane hid: scenery in front of it), `outside` (pixels off the screen),
  `order` (draw order: higher is drawn later, so in front), `limbs` (the
  picture each limb drew, `[limb, picture]` with pictures numbered in the
  order the `.scost` lists them for that limb) and `translucent` (shadow mode:
  it recolours what is under it). Actors also report `visible` (shown or
  hidden by script), `scale` (x, y; 255 is full size: in a walkbox with a
  scale, smaller further back, and walking slower by as much) and `anim`:
  the animation the engine last started on it, by its role in the costume
  (`init`, `walk`, `stand`, `talkStart`, `talkStop`) or its number. While an
  actor talks, `talkStart` is its mouth open and `talkStop` closed (see
  [Voices](#voices)).
* Objects report `drawn`: the engine drew the object's current image and it
  is still on screen (most of the pixels its last draw changed hold what it
  wrote). An object whose state shows the background as painted, or whose
  parent hides it, is not drawn.
* `text` is the text in the room view: speech, and text printed onto the
  room: `pixels`, its bounding `rect` and the palette `colors` it uses, in
  ascending order (an outlined font's outline colour, often 0, comes first).
  Verb text is in `verbs`.
* `pixel X Y` names the topmost layer at a point: `text`; `actor` (with
  `actor`); `object` (with `object`: a pixel the object's draw changed and
  which still holds what it wrote; transparent parts of its image are
  background); `background`; or `verbs` below the room view (with `verb` if
  it is inside one). In the room view, `tinted_by` lists the translucent
  actors recolouring the point, whatever the layer.
* `region X Y W H` describes many pixels at once, for what changes many:
  fades, colour cycling, scrolling. `layers` counts the pixels each layer
  shows (as `pixel` names them), `tinted` those translucent actors recolour,
  `actors` and `objects` the pixels each one shows (keyed by number), and
  `indices` the pixels of each palette index. `brightness` has the `mean`,
  `min` and `max` luma (0-255) of the colours shown, and `digest` is a hash
  of those colours, row by row: equal digests, same picture.
* `cycles` are the room's colour cycles: each moves the colours of a
  palette range one place every `delay` ticks of 1/60 s (towards the end of
  the range, or the start if `backward`). `running` is false once a script
  stopped it (delay 0), and `steps` counts the steps the engine took since
  the room was entered or a game loaded.
* Fades and colour cycles change the palette, not the picture: `pixel`'s
  `rgb`, `region`'s `brightness` and `digest`, and `palette` show them frame
  by frame, while the indices stay.

### Screen effects

A room change takes the room on screen away by one effect (phase `leave`)
and shows the next by another (`enter`): an iris, box wipes, dissolves,
scrolls, a cut. Scripts choose them with `screenEffect`, and run them
without changing room with the kernel functions `fadeOut` and `fadeIn`
(the story's `Transition`, `screen_out` and `screen_in`). The engine runs an
effect within one frame, waiting a little between its steps, so a stepped
session would only see the screen before and after. Our ScummVM tells the
bridge when an effect starts, shows a step and ends (a patch, see
`patches/`), and the bridge keeps the screen as shown at each step of the
last effect of each phase.

* `transitions` in `state` has the last effect of each phase, `leave` and
  `enter` (`null` before the first), with the frame it ran in and the
  screens it showed (`steps`; 0 when there was nothing to show, such as
  `none`). Each one is also a `transition` event. The effects' names are in
  `screenEffectName` (`engine/agent_bridge/bridge_screen.cpp`).
* `pixel` and `region` take `during PHASE STEP` (from 1) for what that step
  showed, in screen coordinates. The layers belong to what is drawn now, so
  these replies leave them out.

### What is heard

The engine tells the bridge which sounds start and stop, and in stepped
sessions the bridge mixes each frame's sound itself (how, and the patches
behind it: the top of `engine/agent_bridge/bridge_sound.cpp`).

* `sounds` (also in `state`) lists the sounds playing, in the order they
  started: `kind` is `effect` (digitised sound, a VOC), `music` (MIDI played
  by iMUSE, the music system) or `unknown`; `since` is the frame it started,
  `frames` how many frames it has played, counting that one, and `plays` how
  many times it was started while it kept playing.
* `music_driver` is the device the engine plays music on, as it picked it at
  start: `adlib` or `fluidsynth`, `none` before music is set up. It is what
  plays, not what was asked for: they differ when the device asked for is
  missing.
* Sound events: `start` (a script started it, or started it again; or it
  started some other way, such as music that resumed with a loaded game),
  `stop` (a script stopped it, or all sounds) or `end` (it ran to its end).
  A sound shorter than the frame it started in starts and ends in that
  frame.
* `audio` measures the mixer's output, with every sound playing at its
  volume, so it tells whether something was heard, not which sound it was:
  `sounds` says that. `digest` is a hash of the samples: equal digests, same
  sound.
* `record` writes what is mixed to a WAV file, for listening to the result:
  how it sounds is for the ear, as a screenshot is for the eye; that it
  plays is for `sounds` and `audio`.

What plays the music is the game's choice (`Game(..., music=)`, see
`maniac.engine.build.settings`) or the session's (`maniac start --music
adlib|gm`); `maniac.engine.runtime.session.music_config` has what each writes
into the session's configuration. They differ in what a playtest can pin
down:

* `adlib` (the default), the emulated AdLib by the Nuked OPL emulator,
  computes in integers: 30 seconds of Knock Knock recorded on macOS (arm64)
  and Linux (aarch64) are the same file, sample for sample.
* `gm`, General MIDI on FluidLite with the toolchain's SoundFont, computes in
  floating point: a run repeats itself exactly on one machine, but 30
  seconds recorded on macOS and Linux differ by rounding (at most 2 in
  32767 per sample, peaks within 1). Check its levels with a margin in
  playtests that must pass everywhere, not its `digest`.

#### Voices

A voiced line (see [stash/making-games.md](stash/making-games.md#voices)) carries a
voice in its text: where the voice starts in the game's SOU file, which the
engine plays on its speech channel as it shows the text. Text and voice both
show: sessions run with subtitles on, so `said` reads every line.

* The `talk` event of a voiced line has its `voice` (that offset); the
  server adds the line it speaks, from the build's `lines.json`.
* `voice` (in `state` and `sounds`) is the voice playing, or null, with who
  says it and since which frame; voice events say when one starts and ends
  (it ran out, or was cut short by the next line or a skip).
* While a voice plays, the engine switches the speaker's animation between
  `talkStart` (mouth open) and `talkStop` (closed) at the times the build
  wrote ahead of the voice, in ticks of 1/60 s; actors report it as `anim`.
  The engine times them by its speech clock. When the bridge feeds the
  mixer, it advances that clock by each frame's game time too, so the
  mouth moves on the same frames on every run: on frame N of a voice (its
  `frames`), at 30 frames a second, the engine reads 2 × (N − 1) ticks. The
  voice ends as the bridge mixes its last samples, after a frame; the engine
  closes the mouth during the next one.

## The command line

`tools/maniac` wraps the protocol: `do` sends commands, `look` summarises
the state, `play` replays a playtest (`tools/maniac --help`; the loop of
using them is in [stash/making-games.md](stash/making-games.md#3-the-loop)).
It goes through `maniac.engine.runtime.driver`, whose `Driver.run` says what
it adds to the bridge's commands: names, upscaled screenshots, `choose`,
`approach`, named saves.

### Names instead of numbers

The bridge speaks numbers; the server translates the names of the game's
sources. `maniac build` has ScummC's linker write `symbols.json` next to the
game data (`maniac.engine.build.symbols`). With it, `tools/maniac do` and
playtests accept a name for any argument whose kind (in `help`) names a
thing: a variable's symbol for `var` and `bitvar`; for `object` and `verb`,
a symbol or the name the player sees (`click_object the door`,
`click_verb "Look at"`). Replies come back labelled with names too.
`maniac.engine.runtime.game` has the rules (which of two things with one
name wins) and the labels.

### Saves

`tools/maniac` names saves: `save NAME` saves the game under a name
(replacing a save of that name), `load NAME` loads it; `maniac saves` lists
them. Saves are kept per build of the game, and a save from another build is
never loaded (why: `maniac.engine.runtime.saves`). To get back to a point
after changing the story, replay a playtest instead.

### Playtest scripts

A playtest is a plain text walkthrough: one command per line, `#` comments,
and expectations that check what the game shows, says and plays:

```
wait_idle
click_verb PickUp            # a verb symbol, its number, or its text
click_object key             # an object symbol, the name shown ("the key") or its number
wait_idle
expect has key
expect said "a rusty key"    # speech, case-insensitive substring
expect actor you drawn.hidden > 0     # any field of an actor's state
expect region 0 0 320 144 brightness.max < 8
expect played knock          # a script started the sound
expect idle
```

Every expectation is in the docstring of `maniac.engine.runtime.playtest`
(`src/maniac/engine/runtime/playtest.py`). `maniac play` exits 0 if all
expectations hold, 1 on failure, 2 if the engine crashed (`--keep-going`
reports every failure instead of stopping at the first).
