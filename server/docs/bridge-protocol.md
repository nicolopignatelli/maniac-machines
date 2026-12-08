# Agent bridge protocol

Our ScummVM build (`toolchain/bin/scummvm`) contains an *agent bridge*
(`engine/agent_bridge/`) that lets a program drive a running SCUMM game.

It is enabled by environment variables:

| Variable              | Meaning                                                        |
|-----------------------|----------------------------------------------------------------|
| `SCUMM_AGENT_SOCKET`  | Unix socket path to listen on (max 103 bytes). Required.       |
| `SCUMM_AGENT_START`   | `stepped` (default) or `realtime`.                             |

`maniac start` sets these for you. For headless runs it also sets
`SDL_VIDEO_DRIVER=dummy`, `SDL_AUDIO_DRIVER=dummy` and `SDL_RENDER_DRIVER=software`,
and writes `gfx_mode=surfacesdl` and `vsync=false` to the session's ScummVM config
(without vsync, stepped frames are not throttled to the display refresh rate).

## Wire format

* Client sends one command per line (`\n`-terminated). Arguments are separated
  by spaces; use double quotes for arguments containing spaces.
* Engine answers each command with exactly one JSON line:
  `{"ok":true,"frame":N,...}` or `{"ok":false,"frame":N,"error":"..."}`.
* Unsolicited notifications carry an `"event"` key:
  * `{"event":"hello","protocol":9,"game":"scummc6","mode":"stepped","frame":0}` on connect.
    The server refuses an engine that speaks another protocol version.
  * `{"event":"fatal","frame":N,"error":"..."}` when the engine hits a
    script/engine error (the process then exits); a command that was waiting
    for frames gets `{"ok":false,...,"fatal":true}` first. Errors while the game starts, before the
    bridge is up, end the process too (instead of opening ScummVM's
    debugger), and `maniac start` reports them.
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

The bridge describes its own commands: `help` lists each one's arguments,
with their kinds, and its reply fields, from the table in
`engine/agent_bridge/agent_bridge_commands.h`; a unit test keeps this table in
step with it. Arguments of kind `object`, `verb`, `var` and `bitvar` are
numbers; `tools/maniac` also takes names for them (see
[Names instead of numbers](#names-instead-of-numbers)). The bridge checks
arguments before running a command, and a reply's error says what was wrong.

| Command | Reply fields | Notes |
|---|---|---|
| `ping` | `pong` | Checks the connection. |
| `help` | `protocol commands` | The protocol version and, for each command, its arguments (name, kind, optional) and reply fields. `tools/maniac` uses it to know which arguments it may give as names. |
| `quit` |  | Ends the game. |
| `mode stepped\|realtime` | `mode` | Stepped: the game only advances on step and wait_idle. Realtime: it runs at normal speed. |
| `step [N]` |  | Runs N frames (default 1), replies after the last one. |
| `idle_source convention\|var\|bitvar [N]` | `idle_source` | What says the game waits for the player: the convention, or game variable (or bit variable) N being nonzero. `tools/maniac` sets it when it connects (see [Idle](#idle)). |
| `wait_idle [MAX]` | `idle` | Runs frames until the game waits for the player (see [Idle](#idle)) for 2 consecutive frames, or MAX frames pass (default 600; `idle:false`). |
| `state` | `mode room ego screen camera mouse flags actors objects verbs inventory text sounds music_driver voice cycles transitions` | Full snapshot. |
| `actors` | `actors` | Subset of `state`. |
| `objects` | `objects` | Subset of `state`. |
| `verbs` | `verbs` | Subset of `state`. |
| `inventory` | `inventory` | Subset of `state`. |
| `scripts` | `scripts` | Live script slots. |
| `events` | `events` | Drains the event log; every event has a `frame`: `{"type":"talk","actor","actor_name","text"}` (speech; actor -1 for text not tied to an actor; with `voice` when the line is spoken aloud), `{"type":"print","slot","text"}` (text drawn onto the screen, e.g. with `printText`), `{"type":"room","room"}`, `{"type":"save"\|"load","slot","ok","file"}` (every save and load, also a player's from the menu), `{"type":"sound","sound","kind","action"}` (a sound starts, is stopped or ends: see [What is heard](#what-is-heard)), `{"type":"voice","voice","actor","action"}` (a line's voice starts or ends: see [Voices](#voices)), `{"type":"transition","phase","effect","name","steps"}` (a screen effect ran: see [Screen effects](#screen-effects)), `{"type":"warning","text"}` (the engine let a script do something wrong, e.g. start the code of an object that isn't there; warnings from before the client connected are kept for it). |
| `text` | `text` | Text in the room view, as in `state`. |
| `pixel X Y [room] [during] [leave\|enter] [STEP]` | `x y index rgb layer` | What is on screen at a point (screen coordinates; room coordinates with `room`, when the room view shows it): the palette `index` and `rgb` shown, and the `layer` that drew it (see [What is on screen](#what-is-on-screen)). The reply's `x y` are screen coordinates. With `during leave\|enter STEP`, what step STEP of the last screen effect of that phase showed, without `layer` (see [Screen effects](#screen-effects)). |
| `region X Y W H [room] [during] [leave\|enter] [STEP]` | `x y w h pixels layers tinted actors objects indices brightness digest` | What is on screen in a rectangle (screen coordinates; room coordinates with `room`; it must all be on screen): see [What is on screen](#what-is-on-screen). With `during leave\|enter STEP`, what a step of the last screen effect of that phase showed: `pixels indices brightness digest` only. |
| `palette` | `palette shadow cycles` | The 256 colours in use, the shadow table translucent actors map colours through, and the room's colour cycles (see [What is on screen](#what-is-on-screen)). |
| `sounds` | `sounds music_driver voice` | The sounds playing, the device music plays on and the voice playing, as in `state`: see [What is heard](#what-is-heard). |
| `audio [FRAMES]` | `frames samples rate ms peak rms silent digest` | The sound mixed during the last FRAMES frames (default 1, at most 3600). Stepped sessions only: see [What is heard](#what-is-heard). |
| `record start\|stop [PATH]` | `path samples rate ms` | `record start PATH` writes everything mixed from then on to a WAV file (16-bit stereo); `record stop` finishes it. Stepped sessions only. |
| `screenshot PATH` | `path` | Writes the current frame as an RGB PNG at native resolution (cursor not included). |
| `mouse X Y` | `x y` | Queues a pointer move (screen coordinates). |
| `click X Y [right]` | `x y` | Queues a move, then a press + release on the following frame. |
| `click_room X Y [right]` | `x y` | Same, in room coordinates (accounts for scrolling and the verb bar offset). |
| `click_object ID [right]` | `x y` | Clicks the centre of an object or an actor's body, when it is on screen (`on_screen`); an object not in the room (an inventory item) where a visible verb shows its picture. Errors if neither, or off screen: in a room wider than the screen, walk toward it first (the server's `approach`). |
| `click_verb ID` | `x y` | Clicks the centre of a visible verb. |
| `key KEY` |  | Single character, or `esc enter space tab backspace f1..f12`. |
| `object ID` | `id state owner classes` | An object's state, owner and classes from the engine's tables for every object: any object, in any room (`objects` and `state` list only the current room's). |
| `var N` | `var value` | Global SCUMM variables. |
| `setvar N V` | `var value` | Sets a global variable. |
| `bitvar N` | `bitvar value` | Bit variables. |
| `setbitvar N V` | `bitvar value` | Sets a bit variable. |
| `seed N` | `seed` | Reseeds the engine RNG. |
| `save SLOT [NAME]` | `slot file` | Saves the game in slot 1-99, through the engine's own request (as its menu does), during the next frame; replies once it is written. `NAME` (at most 31 characters) is the description in the file. The server names saves instead (see [Saves](#saves)). |
| `load SLOT` | `slot file` | Loads the game in a slot, during the next frame. Input still queued is dropped, and what earlier frames drew is forgotten. |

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
* `screen.room_w` and `screen.room_h` are the room's size. A room wider than
  the screen scrolls: `camera.x` is the room column at the screen's centre,
  between `camera.min_x` and `camera.max_x` (half a screen in from the
  room's edges); `screen.scroll_x` is the room column at the screen's left
  edge (`camera.x` minus half a screen). `camera.mode` is `follow` (it
  follows the actor `camera.follows`, scrolling once they near the screen's
  edge), `pan` (it scrolls to `camera.dest_x` on a script's say and stays)
  or `normal`; `camera.moving` says it moved during the last frame or still
  has somewhere to go. In ScummC games the room scrolls by single pixels
  (the engine, patched; originally v6 scrolled by columns of 8), and
  following an actor the camera keeps their pace: walking on past three
  quarters of the screen, they keep their place on screen while the room
  scrolls; once they stop, it centres them at the same pace. Panning, it
  moves up to 8 pixels a frame.
* Actors are listed when they have a costume or are in the current room
  (invisible actors without a costume can still speak). Besides position and
  `facing`, `moving` and `top`/`bottom` (screen rows of the drawn costume),
  each reports its `walkbox` and the `zplane` the engine clips it against
  when drawing: 0 means in front of all scenery, *n* means hidden behind the
  pixels of the room's z-plane *n* (it follows the walkbox's mask).
* Verbs report `name`, the text as the engine draws it: codes such as
  `%v{verb} %n{object}` in a sentence line or a dialogue choice are expanded.
  Also `mode` (`visible`, `dimmed`, or `hidden`, which includes verbs put
  away with `saveVerbs`), `rect` in screen coordinates, `highlighted` (the
  pointer is on it, so it is drawn in `hicolor`), the colours `color`,
  `hicolor`, `dimcolor`, `bkcolor`, its `charset`, `key`, `image` (an
  image verb rather than text) and `object`: the object whose picture an
  image verb shows (an inventory slot's item; 0 for other verbs).

### Idle

`wait_idle`, the `idle` flag and playtests' `expect idle` ask whether the
game waits for the player. The engine has no such notion, so by default the
bridge goes by a convention of how games are scripted: no cutscene runs,
input is enabled (`userPutOn()`), nobody talks, no sentence is pending and
the player's actor stands still. A game that waits for the player in other
ways (input left on during a dialogue, say) can say so itself: declare a
variable or bit variable named `awaitingPlayer` and keep it nonzero exactly
while the game waits for the player. When `tools/maniac` connects to a game
that declares it, it tells the bridge (`idle_source`), and then only that
variable counts. Either way, the game is not idle while injected input is
still queued, nor while the camera moves (a frame moved it): clicks in room
coordinates (`click_room`, `click_object`) become screen points when they
are queued, so the room must hold still under them. `state` reports which
applies as `flags.idle_source`.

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
  hidden by script), `scale` (x, y; 255 is full size), `elevation`, `shadow`
  (shadow mode), `anim_speed` and `anim`: the animation the engine last
  started on it, by its role in the costume (`init`, `walk`, `stand`,
  `talkStart`, `talkStop`) or its number. While an actor talks, `talkStart`
  is its mouth open and `talkStop` closed (see [Voices](#voices)).
* Objects report `drawn`: the engine drew the object's current image and it
  is still on screen (most of the pixels its last draw changed hold what it
  wrote). An object whose state shows the background as painted, or whose
  parent hides it, is not drawn.
* `text` is the text in the room view: speech, and text printed onto the
  room: `pixels`, its bounding `rect` and the palette `colors` it uses, in
  ascending order (an outlined font's outline colour, often 0, comes first).
  Verb text is in `verbs`.
* `region X Y W H` describes many pixels at once, for what changes many:
  fades, colour cycling, scrolling. `layers` counts the pixels each layer
  shows (`background`, `object`, `actor`, `text`, `verbs`, as `pixel` would
  name them), `tinted` those translucent actors recolour, `actors` and
  `objects` the pixels each one shows (keyed by number), and `indices` the
  pixels of each palette index. `brightness` has the `mean`, `min` and `max`
  luma (0-255) of the colours shown, and `digest` is a hash of those
  colours, row by row: equal digests, same picture. A palette change (a
  fade, colour cycling) changes the colours and the digest but not the
  indices.
* Objects, actors and inventory items report their `classes`, the numbers
  (1-32) of the classes they are in; the server adds `class_names`.
* `pixel X Y` names the topmost layer at a point: `text`; `actor` (with
  `actor`); `object` (with `object`: a pixel the object's draw changed and
  which still holds what it wrote; transparent parts of its image are
  background); `background`; or `verbs` below the room view (with `verb` if
  it is inside one). In the room view, `tinted_by` lists the translucent
  actors recolouring the point, whatever the layer.
* `cycles` are the room's colour cycles: each moves the colours of a
  palette range one place every `delay` ticks of 1/60 s (towards the end of
  the range, or the start if `backward`). A cycle reports its `number`
  (1-16; the server adds its `symbol`, the scene's name for it), `colors`
  (first and last palette index), `delay`, `running` (false once a script
  stopped it: delay 0) and `steps`, the steps the engine took since the
  room was entered or a game loaded. A step changes the colours `pixel`,
  `region` and `palette` report, not the indices.
* An actor's `scale` is the size the engine draws it at: in a walkbox with
  a scale, smaller further back (and walking slower by as much).
* Fades change the palette, not the picture: `pixel`'s `rgb`, `region`'s
  `brightness` and `digest`, and `palette` show them frame by frame.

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
  `enter` (`null` before the first): `phase`, `effect` (the engine's number),
  `name`, `frame` (the frame it ran in) and `steps` (the screens it showed;
  0 when there was nothing to show, such as `none`). Each one is also a
  `transition` event.
* Names: `none` (0: the room stays on screen until the next is drawn over
  it), `iris` (1), `box_from_top_left` (2), `box_from_bottom_right` (3),
  `box_to_top_left` (4), `inverse_iris` (5) and `horizontal_wipe` (6) (both
  made for other games' room heights; they leave parts of a 144-row view
  untouched), `dissolve_blocks` (128), `cut` (129), `scroll_right`,
  `scroll_left`, `scroll_down`, `scroll_up` (130-133, entering only: the new
  room pushes what was shown out), `dissolve` (134, pixel by pixel) and
  `dissolve_columns` (135).
* `pixel` and `region` take `during PHASE STEP` (from 1) for what that step
  showed, in screen coordinates. The layers belong to what is drawn now, so
  these replies leave them out.

### What is heard

The engine tells the bridge when a script starts or stops a sound (a patch,
see `patches/`); after each frame the bridge also asks it which sounds still
play, so a sound that ran out is reported too.

* `sounds` (also in `state`) lists the sounds playing, in the order they
  started: `id` (the sound resource), `kind` (`effect`: digitised sound, a
  VOC; `music`: MIDI played by iMUSE, the music system; `unknown`), `since` (the
  frame it started), `frames` (how many frames it has played, counting that
  one) and `plays` (how many times it was started while it kept playing).
  The server adds each one's `symbol`.
* `music_driver` (also in `state`) is the device the engine plays music on,
  as it picked it at start (a patch keeps it): `adlib` (the emulated AdLib)
  or `fluidsynth` (General MIDI on FluidLite), `none` before music is set
  up. It is what plays, not what was asked for: they differ when the device
  asked for is missing.
* Sound events: `action` is `start` (a script started it, or started it
  again; or it started some other way, such as music that resumed with a
  loaded game), `stop` (a script stopped it, or all sounds) or `end` (it
  ran to its end). A sound started during a frame that is shorter than the
  frame starts and ends in that frame.
* `audio [FRAMES]` measures what was mixed, both channels, over the last
  FRAMES frames: `samples` per channel at `rate` (`ms` of game time),
  `peak` and `rms` level (0-32767), `silent` (the peak is 0), and `digest`,
  a hash of the samples: equal digests, same sound. This is the mixer's
  output, with every sound playing at its volume, so it tells whether
  something was heard, not which sound it was: `sounds` says that.
* `record start PATH` and `record stop` write what is mixed to a WAV file,
  for listening to the result (how it sounds is for the ear, as a
  screenshot is for the eye; that it plays is for `sounds` and `audio`).

The bridge mixes the sound itself when the engine is started with
`SCUMM_AGENT_MIXER=manual` (another patch: the backend then opens no audio
device), which `maniac start` does for stepped sessions. After each frame
it mixes as many samples as the frame lasts in game time (`VAR_TIMER_NEXT`
ticks of 1/60 s). `audio` and `record` need it; `sounds` and the events
work in any session. What plays the music is the game's choice (`Game(..., music=)`, which
the build writes into `game.json`, see `maniac.base.settings`), or the session's
(`maniac start --music adlib|gm`); `maniac start` writes it into the
session's configuration:

* `adlib` (the default): the emulated AdLib, by the Nuked OPL emulator
  (`music_driver=adlib`, `opl_driver=nuked`), which computes in integers:
  30 seconds of Knock Knock recorded on macOS (arm64) and Linux (aarch64)
  are the same file, sample for sample.
* `gm`: General MIDI on FluidLite (`music_driver=fluidsynth`) with the
  toolchain's SoundFont, MuseScore General (`soundfont=`). It computes in
  floating point: a run repeats itself exactly on one machine, but 30
  seconds recorded on macOS and Linux differ by rounding (at most 2 in
  32767 per sample, peaks within 1). Check its levels with a margin in
  playtests that must pass everywhere, not its `digest`.

#### Voices

A voiced line (see [making-games.md](making-games.md#voices)) carries a
voice in its text: where the voice starts in the game's SOU file, which the
engine plays on its speech channel as it shows the text. Text and voice both
show: sessions run with subtitles on, so `said` reads every line.

* The `talk` event of a voiced line has its `voice` (that offset). The
  server adds `line`, the story's name for the line, its `text` and
  `source` (`recording` or `espeak`), from the build's `lines.json`.
* `voice` (in `state` and `sounds`) is the voice playing, or null: `voice`,
  `actor` (who says it), `since` (the frame it started) and `frames` (how
  many it has played, counting that one); the server adds `line`, `text`,
  `source` and `actor_symbol`.
* Voice events: `action` `start` (the voice began to play) or `end` (it
  ended, ran out or was cut short by the next line or a skip).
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
the state, `play` replays a playtest. Its commands and options are described
in [making-games.md](making-games.md#3-the-loop) (and by `tools/maniac
--help`).

`screenshot` without a path saves to `runs/current/shots/NNNN.png`, upscaled 3x
for easier viewing (`NNNN@1x.png` is the native frame).

### Names instead of numbers

The bridge speaks numbers; the server translates the names of the game's
sources. `maniac build` has ScummC's linker write `symbols.json` next to the
game data (`sld -symbols`): every room, object, actor, verb, class,
variable, bit variable, array, script, local script, costume, charset,
sound, colour cycle, voice and named walkbox with its number. With it, `tools/maniac do` and playtests accept a
name for any argument whose kind (in `help`) names a thing:

| Kind | Names |
|---|---|
| `var`, `bitvar` | variable symbols (`setbitvar introDone 1`) |
| `object` | object or actor symbols, else the name shown in the game (`click_object door`, `click_object the door`) |
| `verb` | verb symbols, else the verb's text (`click_verb LookAt`, `click_verb "Look at"`) |

When two rooms declare the same name, the current room's wins; `Room::name`
picks another. An object name shared by an item lying in a room and the
same item in the inventory (as stories compile them) means the one the
player can reach: the object in the room while it is touchable, else the
one the player carries. Replies are labelled too: `room_name`; a `symbol` on
objects, actors, verbs, inventory items and scripts; `walkbox_name` on
actors standing in a named walkbox; `state_name` on objects of a story
(the build adds the story's state names to `symbols.json`); and on `pixel`
replies `actor_symbol`, `object_symbol`, `verb_symbol` and
`tinted_by_symbols`; `class_names` on objects, actors and inventory items
(the class symbol, `ClassUntouchable`, else its number); a `symbol` on the
sounds playing.

### Saves

`tools/maniac` names saves: `save NAME` saves the game under a name
(replacing a save of that name), `load NAME` loads it; `maniac saves` lists
them. The name is the description in the save file, so a save a player made
from the engine's menu (in a windowed session) has its name too.

Saves are kept with the built game, in `GAME/saves/BUILD/`, where `BUILD`
identifies the game data; `maniac build` leaves `saves/` alone. A save only
fits the build that made it: loaded into other game data, its scripts and
resource numbers would be stale, which the engine doesn't check. So each
build has its own directory, a save from another build is never loaded,
and a rebuild that changes nothing keeps its saves. To get back to a point
after changing the story, replay a playtest instead.

### Playtest scripts

Plain text, one bridge command per line, `#` comments, plus expectations:

```
wait_idle
click_verb PickUp     # or click_verb 3, or click_verb "Pick up"
click_object key       # object symbol, shown name ("the key") or number
wait_idle
expect has key
expect said "a rusty key"     # speech, case-insensitive substring
expect not_said "Bye"         # nobody said anything containing this (so far)
expect printed "THE END"      # text drawn onto the screen
expect state door 1           # object state: a number, or a story's state name (open)
expect room Hall              # rooms, variables, objects... by name or number
expect var coins 3
expect bitvar doorLocked 0
expect lacks crowbar
expect actor you zplane 1     # any field of an actor's state
expect actor you drawn.hidden > 0     # dotted paths reach inside; == != < <= > >=
expect verb 16 name "Examine plant"   # ...of a verb: here, a sentence line
expect object door drawn true # ...or of an object
expect pixel 40 120 layer background  # what is on screen at a point (screen coordinates)
expect text colors.1 15       # text in the room view (colours ascending: 0, the outline, first)
expect game flags.idle_source convention   # any field of the whole state
expect region 0 0 320 144 brightness.max < 8   # many pixels at once (screen coordinates)
expect region 580 88 120 28 room layers.actor 0   # room coordinates, wherever the camera is
approach gardener             # walk toward something off screen in a wide room, until it is on screen
expect game camera.x 560      # the camera: x, mode, follows, moving... (see Coordinates)
expect object can class_names has ClassUntouchable   # has, lacks: in a list
mark sky 0 0 320 40           # remember what a rectangle shows (add `room` for room coordinates)...
expect changed sky            # ...and compare later (or: expect unchanged sky)
save before-door              # a named save of this build; load before-door goes back
choose "Who are you?"         # click the visible verb showing this text: a dialogue line (scrolled to)
click_object captain right    # the right mouse button: the thing's own verb
key esc                       # skip a cutscene
expect offered "Bye."         # a visible verb shows this text (expect not_offered: none does)
wait_until 600 object door state 1    # run frames until it holds (at most 600)
expect warned "not in room"   # an engine warning; any other one fails the playtest
expect played knock           # a script started the sound (by symbol or number)
expect playing theme          # it plays now (expect not_playing: it doesn't)
expect ended knock            # it ran to its end (expect stopped: a script stopped it)
expect sound knock frames < 10        # fields of a sound playing
expect audio peak > 0         # what was heard during the last frame...
expect audio 30 silent true   # ...or the last 30
expect voiced "Mind the roses"        # a line containing this was spoken aloud
expect voice line gardener_here_f17d  # fields of the voice playing (expect voice none: none plays)
expect actor gardener anim talkStop   # the speaker's mouth: talkStart open, talkStop closed
expect cycle water steps 4    # a colour cycle of the room, by its scene name: steps, running, delay...
expect actor you scale < 200  # the size actors are drawn at (255: as drawn)
expect transition enter name iris     # the last screen effect of a phase: name, steps, frame...
expect region 0 0 320 144 during leave 18 brightness.max 0   # what a step of it showed
expect idle
screenshot
```

* `#` starts a comment at the beginning of a word, outside quotes, so
  `expect said "Item #3"` works.
* `said`, `not_said`, `printed`, `played`, `ended`, `stopped` and `voiced` look at everything said,
  printed or played since the playtest began, so an earlier line can satisfy
  a later expectation; check soon after the step that causes it.
* `var` and `bitvar` compare for equality; the field checks (`actor`, `verb`,
  `object`, `pixel`, `region`, `text`, `game`, `sound`, `audio`, `voice`, `cycle`) take an operator: `==`, `!=`,
  `<`, `<=`, `>`, `>=`, or `has` and `lacks` for a list.
* `changed` and `unchanged` compare the colours a rectangle shows now with
  those it showed at its `mark`.
* `wait_until` takes any expectation; it fails if the expectation still
  doesn't hold after MAX frames.
* `approach THING` is the server's, not the bridge's: it clicks the room
  near the screen's edge on the thing's side, at the player's height (where
  nothing clickable is), waits until idle, and repeats until the thing is
  on screen. It fails if a walk doesn't scroll the room (the way is blocked,
  or the camera doesn't follow the player). Clicking the floor drops a
  half-built sentence, so approach before picking the verb.
* `choose`, `offered` and `not_offered` compare a verb's text as drawn,
  ignoring case and surrounding spaces; hidden verbs never count (dialogue
  lines put away keep their text). When no line shows the text and the
  standard library's dialogue arrows (`ChoiceUp`, `ChoiceDown`) do, `choose`
  clicks them as a player would, back to the first line and then on, until
  one does.
* `click_object ITEM` on a carried item that no inventory slot shows
  scrolls the inventory with the standard library's arrows (`InvUp`,
  `InvDown`) as a player would, until one does.

`maniac play` exits 0 if all expectations hold, 1 on failure, 2 if the engine
crashed (`--keep-going` reports every failure instead of stopping at the
first).
