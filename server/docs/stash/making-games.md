# Making a game the stash's way

This guide walks through building a SCUMM v6 game with Maniac Machines. A game
is two Python files: `story.py` says what happens (rooms, objects, items,
characters, dialogues, what each verb does) and `assets.py` draws it and says
where things are. `maniac build` compiles both into game data the real SCUMM
engine runs.

The running example is [Knock Knock](../../tests/stash/fixtures/knock-knock), the
smallest complete game (one room, one hero, one door, one joke); read its
`story.py`, `assets.py` and `playtest.txt` alongside this page.
[Greenhouse](../../tests/stash/fixtures/greenhouse) shows a puzzle: an inventory,
two-object verbs, a dialogue, two rooms. Both are fixtures of the test suite,
so they are guaranteed to build and play with the current toolkit, as are
the small ones that show one feature each (`tests/engine/fixtures/scrolling`,
`voices`, `scaling`, `cycles`, `transitions`, `music`, `verb-row`,
`right-click`, `dialogue-scroll`, `cutscenes`; see
[tests/README.md](../../tests/README.md)), quoted below.

Games made with the toolkit must be original works: no recreations of
existing games, their characters, art or music.

## 1. Setup

**Where games live.** Anywhere: every command takes the game's directory.
Keep your games in their own repositories, or in `games/` at the root of
this checkout, which git ignores. Commands run from `server/`.

**What a game depends on.** `maniac.stash.story` (what `story.py` imports),
`maniac.stash.scene` and the engine's resources (`maniac.engine.resources`,
what `assets.py` imports), the playtest language (below), and the
`tools/maniac` command line. The stash is kept working until the Studio's
domains take it over, so all of this will change; what the engine builds and
runs underneath is in [engine.md](../engine.md).

## 2. The game directory and the build

| File | Role |
|---|---|
| `story.py` | The game: see [The story](#4-the-story). |
| `assets.py` | Draws the scenes, costumes, icons, cursor and font into the output directory, and describes each scene's areas and points (see [Assets](#5-assets-from-code)). |
| `*.scost` | Costume (actor animation) definitions; `assets.py` may write them too. |
| `*.scc`, `*.sch` | ScummC scripts and headers, for what a story can't say yet (optional; see [Below the story](#6-below-the-story-scummc)). |
| hand-made assets | `.bmp .gif .box .voc .wav .mid .char .cost` files are copied to the output directory, keeping subdirectories. |
| `playtest.txt` | A walkthrough the server can replay (see [Playtests](#7-playtests)). |

`maniac build GAME_DIR [-o OUT]` runs, in order: `assets.py OUT`, the story
compiler (it checks `story.py` against the scenes and writes ScummC sources
into `OUT`), ScummC's `char` for any charset nothing made, `cost` for every
`.scost` (yours and those `assets.py` wrote; a name written both ways is an
error), `soun` for every sound (from `NAME.voc`, or a shipped `NAME.wav`
converted first; music from `NAME.mid`; see [Sound effects](#sound-effects)
and [Music](#music)), `scc` for the interface, the generated sources and yours, and
`sld` to link. After compiling a story it checks that the game can be
finished from wherever the player gets to (see
[Can it be finished?](#can-it-be-finished-the-solver)): a dead end fails the
build. A failing step prints what went wrong: a story mistake with
its `story.py` line, a tool's exact command and output. The JSON printed on
success lists the steps and any `warnings`.

Everything lands in the output directory (`build/games/NAME/` by default):
the game data (`scummc6.000`, `scummc6.001`), what `assets.py` wrote, the
generated ScummC (`game.sch`, `story.scc`, `items.scc`, `sounds.scc`, `room_NAME.scc`),
`symbols.json` (the number of every name, see [Playtests](#7-playtests)) and
the license of any bundled font used.

## 3. The loop

From `server/`:

```sh
tools/maniac describe path/to/my-game      # the story at a glance
tools/maniac voices path/to/my-game        # every line: how it is voiced, its recording's name
tools/maniac build path/to/my-game         # compile into build/games/my-game (-o DIR elsewhere)
tools/maniac solve path/to/my-game         # can it be finished? the walkthrough, what nothing reaches
tools/maniac start path/to/my-game         # (re)build and launch headless, frame-stepped
tools/maniac look                          # the state, what is drawn, new events
tools/maniac do "click_verb Use" "click_object door" "wait_idle 5000"
tools/maniac play path/to/my-game/playtest.txt
tools/maniac do "save puzzle" ... "load puzzle"   # named saves of this build
tools/maniac saves                         # the saves of the session's game
tools/maniac log                           # the engine's output (-n N lines)
tools/maniac stop
```

* `describe` prints every room, object, item, actor and dialogue of a story
  and what each verb does, one line each.
* `voices` builds the game and lists every line of its story: who says it,
  whether a recording or eSpeak NG voices it (or nobody: text only), and
  its name, the name of a recording of it (see [Voices](#voices)).
* `solve` maps every situation the story can get into and prints the
  fewest moves to the end, the dead ends and what nothing reaches;
  `--playtest FILE` writes the walkthrough as a playtest, `--check` plays
  the solver's moves in the session's game, started just before (see
  [Can it be finished?](#can-it-be-finished-the-solver)).
* `start` builds a directory of sources before launching it; a directory
  that already holds compiled game data is launched as is. `--window
  --realtime` shows it in a window at normal speed, to play it yourself.
* `do` sends [bridge commands](../bridge-protocol.md#commands), one per
  argument, and prints each reply as JSON. Names work where the bridge
  takes numbers (see [Playtests](#7-playtests)). `screenshot [PATH]` saves
  the frame (and an upscaled copy; `--scale N` sets its factor).
* `look` summarises the game state and what is drawn: each actor's visible
  and hidden pixels and pose, which objects are drawn, where text is, the
  verbs, the inventory, new dialogue and engine warnings. `look --shot` also
  saves a screenshot. Check behaviour through the state and pin it down in
  playtests; screenshots are for judging how the art looks.
* `play` replays a playtest and exits 0 when everything holds (`--keep-going`
  reports every failure instead of stopping at the first).
* `save NAME` and `load NAME` (in `do` and playtests) save the game under a
  name and go back to it, to try both sides of a choice. Saves are kept with
  the built game, but only for that build: after changing the story, a save
  from before can't be loaded (the game data it refers to changed), so get
  back to a point by replaying a playtest. See
  [Saves](../bridge-protocol.md#saves).

## 4. The story

`story.py` builds a `Game` with `maniac.stash.story`; running it only builds a
model, which the build checks and compiles. Things get names (identifiers),
and those names are what playtests and the server use. Every mistake the
build finds is reported with the `story.py` line it comes from.

```python
from maniac.stash.story import *

game = Game("Knock Knock", font="text",
            interface=VerbRow([WALK_TO, LOOK_AT, USE], x=[24, 128, 240]),
            cursor=Cursor("cursor.bmp", hotspot=(7, 7)))
hero = game.actor("hero", "you", costume="hero", walk_speed=(2, 1), anim_speed=3)
game.player = hero

street = game.room("Street", scene="street")       # street.scene.json, from assets.py
door = street.object("door", "the door", states=["closed", "open"])
door.on(LOOK_AT, say("A sturdy wooden door. The porch light is on."))
door.on(USE, cutscene(say("Knock knock."), set_state(door, "open"), ...))
game.start(street)
```

### The game and its interface

`Game(title, font, interface, cursor, music, transition)`. `font` names a
charset assets.py made (`"text"` for `text.char`); `cursor` is a picture
assets.py drew, the point in it that clicks, and the palette index drawn
transparent (255 by default). `transition` is how rooms change unless an
exit says otherwise (see [Transitions and fades](#transitions-and-fades);
by default a cut).

The interface is what sits under the room view: a sentence line saying what
a click will do ("Look at the door", "Use the key with"), verb buttons, the
inventory and, during a dialogue, the lines to pick from. Two presets:

* `VerbGrid(verbs=CLASSIC_VERBS)`: the sentence line, a grid of verbs (three
  columns) and the inventory to its right with arrows to scroll it. The room
  view is 144 rows high.
* `VerbRow(verbs)`: one row of verbs under the sentence line, and a row of
  six inventory slots below it when the game has items, with arrows at
  either end to scroll it a row at a time. For few verbs; the room view is
  176 rows high without items, 144 with them.

Their positions, spacing, slot sizes and `Colors` are parameters. The build
measures every label with the game's font, as the engine does, and fails
when two overlap (verbs, the sentence line at its longest, the inventory,
the dialogue lines and their arrows) or one runs off the screen, where the
engine would leave letters out. The verbs
are `Verb` objects; the standard ones are `WALK_TO LOOK_AT PICK_UP USE OPEN
CLOSE PUSH PULL TALK_TO GIVE`, and `Verb("Smell", reply="Nothing.")` makes
another. A verb has a key (by default its first letter), a reply the player
says when nothing handles it, and, for `USE` ("with") and `GIVE` ("to"), a
preposition that makes it take two objects. Walk to is always there, a
button or not; clicking an empty spot walks there.

**The right mouse button** uses a thing's own verb at once, whatever
sentence was being made: `thing.right_click(verb)` sets it, else it is Talk
to for an actor, Walk to for an exit (going through it), Pick up for an item
lying in a room, Open for an object with an Open handler, and Look at for
the rest; each only if the interface has it (Walk to otherwise). While the
pointer is on a thing, that verb's button shows in `Colors.right` (15, the
highlight colour). A right click anywhere else does what the left one does.

```python
wrench.right_click(USE)    # a right click on the wrench: "Use the wrench with"
```

### Actors

`game.actor(name, label, costume=None, talk_color=15, walk_speed=None,
anim_speed=None, ignore_boxes=False, voice=None)`. The label is what the
player sees ("you", "the gardener"). An actor without a costume is never
seen, only heard (Knock Knock's voice behind the door). `game.player` is the
actor the player controls. With a `voice`, its lines are spoken aloud (see
[Voices](#voices)).

Three settings decide how a walk looks, and they have to agree:

* **Frame rate.** Stories run at 30 frames a second.
* **Walk speed.** `walk_speed=(x, y)` is how many pixels the actor moves per
  frame, horizontally and vertically. Without it actors
  walk the engine's 8 by 2, very fast at 30 frames a second. In a room wider
  than the screen the camera keeps the pace of the actor it follows, and
  pans default to the player's speed.
* **Animation speed.** `anim_speed=n` shows the next picture of the current
  animation every *n* frames. Without it the animation advances on every
  frame: far too fast for a walk cycle, the legs blur.

Choose the animation speed so the feet keep pace with the ground. One cycle
of the walk animation covers two steps; if the feet are *s* pixels apart in
the stride pictures, a cycle should take `2s / x` frames, so
`n = 2s / (x * pictures in the cycle)`. Knock Knock's hero has a
four-picture cycle with feet 12 px apart and walks 2 px a frame: a new
picture every 3 frames. Four pictures per cycle is the useful minimum.

### Rooms, objects and exits

`game.room(name, scene)` takes its picture, walkboxes and geometry from the
scene `assets.py` wrote (`SCENE.scene.json`, see [Scenes](#scenes)). Each
room's scene must be as high as the interface leaves for the room view, and
at least as wide as the screen (320).

A scene wider than the screen (up to 3272) makes a room that scrolls: the
camera follows the player from the moment they enter. Once they pass three
quarters of the screen it scrolls at their pace, so they keep their place on
screen while the room moves under them, and when they stop it goes on to
centre them at the same pace. It stops at the room's edges (its centre stays
half a screen in from them) while the player walks on. `pan_to(...)` shows
something elsewhere in the room, `follow()` brings the camera back to the
player (see the actions below). The `scrolling` fixture's garden is 720
wide, and pans to the gardener the first time the player comes in:

```python
garden.on_enter(place(gardener, "gardener"),
                once(met, cutscene(pan_to(gardener), say("Mind the roses!", by=gardener), follow())))
```

* `room.object(name, label, area=name, states=None, look=None)`: something
  to click, at the scene's area of that name. `states` name its states, the
  first being the initial one; a state the scene has a picture for shows
  it, the others show the background as painted. Paint the default look
  into the background and draw pictures only for the states that change it.
  `look="..."` is shorthand for a Look at handler.
* `room.exit(name, label, to=room, at=point, transition=None)`: clicking
  it walks there and enters the room `to`, arriving at its point `at`, by
  the game's transition or its own.
* `room.on_enter(actions...)`: what happens each time the player enters:
  placing actors, an intro (with `once`, see below).
* Points are the scene's named spots: by name (`"arrive"`) in the room's
  own handlers, as `room.at("arrive")` anywhere else.
* `room.cycle(name, running=True)`: the scene's colour cycle of that name
  (see [Colour cycling](#colour-cycling)), for the story to start and stop:
  `stop(lamp)`, `start(lamp)` and the condition `is_running(lamp)`. With
  `running=False` it is stopped until something starts it. A stopped cycle
  stays stopped when the player leaves and comes back; cycles the story
  doesn't name just run. The `cycles` fixture's shed lamp blinks, and the
  switch by the door turns it off and on:

```python
lamp = shed.cycle("lamp")
switch.on(USE, when(is_running(lamp), stop(lamp), say("Off."), otherwise=[start(lamp), say("On.")]))
```

### Transitions and fades

A room change takes the room away by one screen effect and shows the next
by another: `Transition(leave, enter)`, for the whole game
(`Game(transition=...)`) or for one exit or `go_to`. The effects
(`LEAVE_EFFECTS`, `ENTER_EFFECTS` in `maniac.stash.story`):

| Effect | Looks like |
|---|---|
| `cut` | At once (the default). |
| `iris` | Closing in from the edges to the middle (0.16 s). |
| `box_from_top_left`, `box_from_bottom_right` | A box growing from that corner over the screen (0.3 s). |
| `box_to_top_left` | What was shown shrinks into the top left corner (0.3 s). |
| `dissolve`, `dissolve_blocks`, `dissolve_columns` | Pixel by pixel, 8x4 blocks, or columns of pixels, in random order (the last 0.6 s, the others a blink). |
| `scroll_up`, `scroll_down`, `scroll_left`, `scroll_right` | Entering only: the new room moves in, pushing what was shown out (0.5 s sideways, 0.2 s up or down). |
| `none` | Leaving only: the room stays on screen for the next to come over it. |

Leaving by anything but `none`, the screen is black when the next room comes
in; so a scroll that pushes one room out with the next goes with `none`, and
then the player leaves the old picture first (a frame before the room
changes), to show in the new room only. The `transitions` fixture irises
everywhere, except out of the shed, where the garden pushes the shed out:

```python
game = Game("Transitions", ..., transition=Transition("iris", "iris"))
shed.exit("door", "the door", to=garden, at="from_shed", transition=Transition("none", "scroll_left"))
```

The engine runs an effect within a single frame, waiting between its steps:
the game takes no frames for it. To take the screen away without leaving
the room ("later that day"), `screen_out(effect)` leaves it black and
`screen_in(effect)` shows the room again; a `screen_out` must be followed by
`screen_in` or `go_to` in the same actions (or after the cutscene it is in),
which the build checks.

`fade(level, seconds=0.5)` changes the screen's brightness, a step a frame,
and waits until it is done: `level` from 0 (black) to 255 (full), or
`(red, green, blue)` for a tint. Everything on screen fades, the interface
and text too. The level belongs to the game, not to a room: it stays as it
is through room changes until a fade changes it (a room is entered at the
level the game is at). So fading out of one room into another is `fade(0)`,
`go_to(...)` and, in the next room's `on_enter`, `fade(255)`. Fades work
with colour cycles: the cycling colours fade too. The `transitions`
fixture's shed dims when its light is off, and the sun sets at the end:

```python
switch.on(USE, when(dark, clear_flag(dark), say("On."), fade(255),
                    otherwise=[set_flag(dark), say("Off."), fade(96)]))
shed.on_enter(when(dark, fade(96, seconds=0)))
garden.on_enter(fade(255))                                        # daylight
bench.on(USE, say("Time for a rest."), screen_out("dissolve"), fade((255, 170, 120), seconds=0),
         screen_in("dissolve"), end_game("THE END"))
```

### Handlers: what a verb does

`thing.on(verb, actions...)` says what happens when the player uses `verb`
on an object, an item or an actor. Before the actions run, the player walks
to the object (its area's hotspot) or actor, unless they carry it. A verb
nothing handles gets the verb's reply.

A thing between the verb and the actions makes a two-object sentence:
`key.on(USE, door, ...)` is "Use the key with the door", `gloves.on(GIVE,
gardener, ...)` "Give the gloves to the gardener". Two-object sentences start
with something the player carries: clicking Use, then a carried item without
a handler for Use alone, makes the sentence line wait for the second object.
Either thing can hold the handler (`door.on(USE, key, ...)` means the same).

Actions:

| Action | Does |
|---|---|
| `say(text, by=None, wait=True)` | The player (or `by`) says it; waits until it is said. |
| `walk_to(point_or_thing, actor=None)` | Walk there and wait. |
| `place(actor, point)` / `hide(actor)` | Put an actor at a point of the room / out of every room. |
| `face(direction, actor=None)` | north, south, east or west. |
| `set_state(obj, state)` | Change an object's state (and picture). |
| `set_flag(flag)`, `clear_flag(flag)` | Flags: `game.flag(name)`. |
| `add(counter, n)`, `set_counter(counter, n)` | Counters: `game.counter(name)`. |
| `give(item)` / `take(item)` | The player gets / loses an item. |
| `go_to(room, point, transition=None)` | Enter another room (by the game's transition, or this one). Nothing can follow it: leaving a room ends its scripts. |
| `cutscene(actions...)` | Run with the player's input off; Esc skips the rest. See [Cutscenes](#cutscenes). |
| `when(cond, actions..., otherwise=[...])` | Conditions: a flag, `has(item)`, `lacks(item)`, `is_state(obj, s)`, `counter.at_least(n)`, `not_`, `all_`, `any_`. |
| `once(flag, actions...)` | The first time only (the flag remembers). |
| `talk(dialogue)` | Run a dialogue until it ends. |
| `pause(seconds)` | Wait. |
| `pan_to(point_or_thing, speed=None)` | Scroll the camera to a point, an object or an actor of a wide room and wait until it gets there (or to the room's edge). It stays there until `follow`. `speed` is in pixels a frame (1-8), by default the player's walking speed. |
| `follow(actor=None, speed=None)` | Scroll the camera back to the player (or `actor`), wait, and follow them from there. `speed` as for `pan_to`, by default the actor's walking speed. |
| `play(sound, wait=False, loop=False)` / `stop(sound)` | Start a sound effect or tune (`game.sound`, `game.music`), and with `wait=True` go on once it has played; a tune can loop / stop it. See [Sounds and music](#sounds-and-music). |
| `fade(level, seconds=0.5)` | Change the screen's brightness (0-255, or a tint) a step a frame and wait. See [Transitions and fades](#transitions-and-fades). |
| `screen_out(effect="cut")` / `screen_in(effect="cut")` | Take the room off the screen by a screen effect, and show it again. |
| `end_game(text="THE END")` | Put the interface away, print the text, ignore clicks from then on. |

### Cutscenes

`cutscene(actions...)` runs its actions with the player's input off, and the
player can skip the rest with Esc. Skipping leaves the game as the whole
cutscene would: what the actions from there on would still have done is
done at once, the one under way included.

* What stays happens: states, flags, counters, items, cycles started or
  stopped, `place`, `face`, `end_game`.
* Walks end where they were going (by an object, facing the way its scene
  area says; beside an actor, on the side the walker comes from). Pans and
  follows leave the camera where they would, fades at their level, screen
  effects as they would (at once, without the effect).
* Lines are not said, pauses not waited; a sound the cutscene plays once is
  stopped, a tune it loops is started if it isn't playing.
* A condition the cutscene has already passed keeps the branch it took; one
  it hasn't reached is decided when skipping, after what comes before it is
  done.
* Game actions (`action`, `scumm`) run as written, waits and all.

A cutscene can't hold `go_to` (leaving the room would end it halfway),
`talk` (the player couldn't pick a line) or another cutscene. A playtest
presses Esc with `key esc`.

### Items and the inventory

`game.item(name, label, icon=None, carried=False)` is something the player
can carry, shown in the inventory by its icon (`icon_NAME.bmp` unless
`icon` says otherwise, drawn by `assets.py` to fit the inventory slots). It
gets to the player in one of three ways, and the build fails on an item
with none:

* `carried=True`: from the start.
* `room.item(item, area=None)`: it lies in a room, showing the scene area's
  picture `"here"`; Pick up takes it.
* `give(item)` in some action.

Handlers given to an item work on it lying in a room and in the inventory.
In playtests, the item's name means whichever the player can reach.

### Dialogues

A dialogue is a graph of nodes, each a set of lines the player picks from;
it starts at the first node.

```python
chat = game.dialogue("chat")
hello = chat.node("hello")
hello.option("Who are you?", say("The gardener.", by=gardener), once=True)
hello.option("Can I help?", to="help")
hello.option("Bye.", end=True)
help_ = chat.node("help")
help_.option("I'll need the key.", give(key), set_flag(key_given), when=not_(key_given))
help_.option("Back.", to="hello", say=False)
gardener.on(TALK_TO, talk(chat))
```

The player says the line picked (unless `say=False`), its actions run, and
the dialogue goes to the node `to`, ends (`end=True`) or offers the same
node again. A `once` line isn't offered after it was picked (a flag
`DIALOGUE_saidN` remembers); a `when` line only while its condition holds.
The build checks that every node is reachable, every `to` exists and some
line ends the dialogue.

A node can offer more lines than the interface shows (four rows under the
verb grid): then arrows beside the first and the last row (`^`, `v`, left of
the lines; `Layout.line_arrows` places them elsewhere) scroll them a line at
a time, and picking a line shows the lines from the first again.

### Sounds and music

`game.sound(name)` declares a sound effect; its file is `NAME.voc`, written
by `assets.py` (see [Sound effects](#sound-effects)) or shipped with the game
(a `NAME.wav` is converted). `game.music(name)` declares a tune; its file is
`NAME.mid`, written by `assets.py` (see [Music](#music)) or shipped. The
build checks that each has its file, of its kind. Actions play them:

```python
knock = game.sound("knock")
hum = game.sound("hum")
theme = game.music("theme")
street.music = theme                 # loops while the player is in the street
door.on(USE, cutscene(play(knock, wait=True), say("Knock knock."), ...))
lamp.on(LOOK_AT, play(hum), say("It hums."), stop(hum))
```

* `play` starts a sound and goes on; with `wait=True` the next action waits
  until it has played (the knock, then the line). Starting a sound that
  plays already starts it again over itself. Sounds play from any room.
* `room.music = tune`: entering the room starts the tune, looping, unless
  it plays already, and stops any other tune. A room without music leaves
  the music as it is. `play(tune, loop=True)` loops a tune from an action;
  `stop(tune)` stops it.
* Effects and music play at once, mixed: the knock over the street theme.
* What plays the music is the game's choice: `Game(..., music="adlib")`
  (the default) or `music="gm"` (see [Music](#music)). `maniac start
  --music adlib|gm` overrides it for a session, to compare.

### Voices

Lines can be spoken aloud, the speaker's mouth moving with the voice, as in
the talkie editions of the SCUMM games. A line is voiced when the game has
a recording of it, or else when its speaker has a voice, by eSpeak NG, the
speech synthesizer in the toolchain:

```python
hero = game.actor("hero", "you", costume="hero", voice=Voice("en-gb", pitch=55))
gardener = game.actor("gardener", "the gardener", costume="gardener",
                      voice=Voice("en-gb", variant="grandpa", pitch=35, speed=150))
```

* `Voice(language="en", variant=None, pitch=50, speed=175)`: a language
  of eSpeak NG's (`toolchain/bin/espeak-ng --voices` lists them: en-gb,
  en-us, de, fr, it, ...), a variant (one of its voices: `grandpa`,
  `Annie`, `m3`, `f2`, ...; the files in
  `toolchain/share/espeak-ng-data/voices/!v`), a pitch (0-99) and a speed
  (words a minute, 80-450). The build checks the language and variant.
* **Recordings.** A recording of a line is `voices/ID.wav` in the game
  directory (PCM, any rate, mixed to mono), or written there by assets.py
  (`sound.save_wav(wave, OUT / "voices" / "ID.wav")`). It is spoken instead
  of eSpeak NG, also for an actor without a voice. `tools/maniac voices`
  lists every line with its ID: the speaker, the first words and a hash of
  the text (`gardener_here_f17d`), so a recording no longer matches once
  its line changes, and the build warns about recordings that match no
  line. The player's lines, verb replies ("That doesn't do anything.") and
  dialogue choices are the player's.
* **The mouth.** While a voice plays, the engine shows the speaker's
  `talkStart` animation when the mouth is open and `talkStop` when it is
  closed, switching at times the build works out from how loud the voice
  is. The costume needs both: `write_still_costume(..., talk="NAME_talk.bmp")`
  adds them to a still costume (see [Costumes](#costumes)); a hand-written
  costume defines them (Knock Knock's hero loops two pictures in
  `talkStart`). Without a voice, `talkStart` plays for as long as the text
  shows.
* Text shows as well: the line stays until both its voice and its reading
  time are over.
* The build writes each voice as an 8-bit VOC file into the game's SOU
  file, `scummc6.sou` beside the data (about 22 KB a second), and every
  line into `lines.json`. eSpeak NG speaks the same on every run and
  platform: the `voices` fixture's lines are the same files on macOS and Linux.

### Game actions in ScummC

For what the actions don't cover, a game defines its own, in ScummC:

```python
@action(changes=[waterings], effect=lambda times: add(waterings, times))
def water(times):
    return f"waterings += {times};\negoSay(\"Glug.\");\nwaitForMessage();"

can.on(USE, flowerbed, water(1), ...)
```

The function's parameters are the action's; its result is ScummC code (see
[Below the story](#6-below-the-story-scummc)). `needs=` and `changes=` list
the flags, counters, items and objects the code reads and changes; the
build rejects code that mentions one it doesn't list. `game.ref(thing)` gives
a thing's compiled name to put in the code (`Hall::door`, `Items::key`).
`scumm(code, needs=, changes=, effect=)` is the same, used once. An action that
turns out generally useful belongs in `maniac.stash.story`.

`effect=` says what the code does in story actions, for the solver, which
can't read ScummC: a function taking the action's arguments (or the actions
themselves) that sets flags, counters and object states and gives and takes
items, on conditions with `when`, changing only what `changes=` lists. The
build needs it when a condition of the story reads something the action
changes (or the action changes an item); the solver's engine check compares
it with what the code really does.

### Can it be finished? (the solver)

`maniac build` runs the solver (`maniac.stash.solve`) on every story: a model of
the game that plays it as the interface does, and maps every
situation the player can get into from the start: the room they are in,
what they carry, every object's state, flags, counters, colour cycles, where
each actor is and the dialogue going on. In each, every verb on everything
they can point at, every two-object sentence from what they carry, and
every dialogue line offered, is a move. The build fails on

* a **dead end**: a move after which the end (`end_game`) can't be reached
  any more, whatever the player does: giving away the key the door needs,
  say. The error names the move and the fewest moves that lead to it;
* a game with an `end_game` that no way from the start reaches.

It warns about what nothing reaches: a room never entered, an item never
carried, a dialogue line never offered, a handler the player can never run.
A story without an `end_game` has nothing to finish and gets only the
warnings.

`tools/maniac solve GAME` prints the same, with the walkthrough: the fewest
moves to the end, as a player would put them ("Use the key with the
cabinet", `say "Can I help?"`); `--playtest FILE` writes it as a playtest.

States that differ only in what nothing reads (a counter no condition
compares, the state of an object only its picture shows) play alike and
count as one; a counter that only grows stops counting past the largest
number a condition compares it with. A counter that goes up and down
without end makes too many states, and the solver says so.

**The engine check.** The solver's verdicts are about its model, so
`tools/maniac solve GAME --check`, on a session just started, plays the
solver's moves in the engine and compares, after each, the game the bridge
reads with what the model predicts: the room, what the player carries, every
object's state in any room, flags, counters, cycles, where actors are, the
lines offered, the end, and what was said and printed. It plays the
walkthrough, then one move of each kind: a move and the values it reads (the
conditions its handler checks); moves alike in those play alike in the
model, so one of each stands for the rest. It goes on from where a move left
the game while it can and loads saves of the states on the way otherwise.
`tools/test` runs it on every fixture with a story.

## 5. Assets from code

`maniac.engine.resources.assets`, imported by `assets.py`, draws everything,
and `maniac.stash.scene` describes the scenes:

```python
from maniac.engine.resources.assets import (Box, Palette, Prop, layout_floor, make_charset, paste,
                                            save_bmp, sprite, write_still_costume)
from maniac.stash.scene import Scene
```

`maniac build` runs it as `assets.py OUT_DIR`; everything it writes goes in
`OUT_DIR`.

### Scenes

A `Scene` is a room's picture with everything the story names in it:

```python
scene = Scene("street", background)            # a mode "P" image, the room's size
for plane in floor.zplanes:                    # scenery actors walk behind (see Depth)
    scene.zplane(plane)
scene.walkboxes(floor.boxes)                   # where actors walk, and their size (see Walkboxes)
scene.area("door", (208, 80, 32, 56), hotspot=(230, 142), facing="north",
           pictures={"open": door_open})       # something to click, its pictures by state
scene.point("arrive", (120, 154))              # a spot to walk to or place actors at
scene.light("light", cone, feet=(96, 175), scale=LIGHT, colors=lit)   # see Light
scene.cycle("water", pal.cycle("water", blues), delay=8)   # colours that move (see Colour cycling)
scene.save(OUT, palette)                       # street.bmp, ..., street.scene.json
```

All coordinates are room coordinates, also in a scene wider than the screen
(see [Rooms, objects and exits](#rooms-objects-and-exits)). An area is the rectangle the pointer
finds the object in; its hotspot is where actors stand to use it and
`facing` the way they then face. An area with pictures must have its left
edge, width and height on multiples of 8 (the engine draws objects in
8-pixel columns), and each picture is the area's size. Knock Knock lays its
scene out from a few lines (the top of the pavement, the wall, the lamp, the
door), so moving one moves everything that depends on it.

### Palette

A room has one 256-colour palette, taken from its background image. Object
images, the cursor and text all index into it. A workable layout:

| Indices | Use |
|---|---|
| 0–15 | The EGA colours (`Palette()` starts with them); text colours like 15 (white) and 14 (yellow) come from here, and the interface uses 7, 8, 11 and 15 by default. |
| 16– | Scene colours: `pal.add("brick", (122, 52, 44))`, `pal.ramp("sky", dark, light, 8)`, `pal.cycle("water", blues)`. |
| 224–239 | Costume colours (see below). |
| 255 | The cursor's transparent colour. |

Past entry 15, the engine doesn't load a colour whose red, green and blue
are all 252 or more (it keeps those for itself): such a slot would show
whatever the previous room had there. `Palette` and the scene build refuse
them; make one channel 251 or less.

### Images

Draw with Pillow on a mode `"P"` image whose pixel values are palette
indices, then `save_bmp(img, OUT / "cursor.bmp", pal)` (scenes save their
own). Room and object images need widths and heights that are multiples of
8. `sprite(rows, key, outline=None)` turns ASCII art into an image, handy
for characters and small props, and `paste` composites with index 0 as
transparent.

### Costumes

A costume picture is an indexed BMP with its own 16- or 32-entry palette;
pixel value *i* is drawn with room colour `first + i`, where
`palette([first-last])` in the `.scost` file sets `first`. Pixel 0 is
transparent. So: put the actor's colours in the room palette at 224 and up,
and draw the frames with values 1, 2, 3, ... (`save_bmp(..., ncolors=16)`).

Knock Knock's `hero.scost` defines the animations the engine plays by itself
(`init`, `walk`, `stand`, `talkStart`, `talkStop`) for directions `E W N S`;
`flags = FLIP;` lets the engine mirror east-facing frames for west. For a
picture that never moves, `write_still_costume(OUT / "NAME.scost",
"picture.bmp", position, colors=(224, 239))` writes the costume (`init` and
`stand` showing it, its top left corner at `position` from the actor's
feet). With `talk="picture_talk.bmp"`, a picture of the same size with the
mouth open, the costume also has `talkStart` (that picture) and `talkStop`
(the first again), for an actor who talks (see [Voices](#voices)). Name an
actor's costume in the story: `costume="hero"` for `hero.scost`.

### Walkboxes

Actors walk inside boxes: `scene.walkboxes([Box.rect(x1, y1, x2, y2), ...])`.
Boxes connect when they share an edge segment (the same x for vertical
edges, the same y for horizontal ones); the route matrix between them is
computed for you.

A box's `scale` makes actors in it smaller: a size from 1 to 255 (255, the
default, draws them as the costume does), or a `Scale`, a size by row, for
a floor that recedes:

```python
depth = Scale(far=(100, 150), near=(140, 255))   # row 100: 150/255 of the size; row 140: full size
scene.walkboxes([Box.rect(8, 100, 300, 140, scale=depth), Box.rect(300, 120, 400, 140, scale=255)])
```

The engine works out an actor's size from the row their feet are on, along
the line through `far` and `near` (`Scale.at(y)` gives the same number), and
they also walk slower by as much. A room has 4 scale slots, so its boxes can
use up to 4 different Scales. The build checks that sizes change smoothly:
each box's Scale stays within 1–255 over the box's rows (the engine would
stop there, and actors would stop shrinking), and boxes that connect agree
on the size where they meet (within 2), or actors would jump in size
crossing over. Draw costumes at the size actors have up front: the engine
shrinks them by leaving out rows and columns of pixels, it doesn't enlarge
them. The bridge reports each actor's `scale`.

### Depth: walking behind scenery

Actors are drawn over the room's background, so anything painted into it, a
lamp post, a pillar, a table, is behind them unless the scene says
otherwise. For scenery standing on a rectangular floor, describe each piece
as a `Prop` and let `layout_floor` produce the walkboxes and the z-planes
together:

```python
lamp = Image.new("P", (W, H), 0)
street_lamp(ImageDraw.Draw(lamp), 1, 1)          # the same code as the background
floor = layout_floor(FLOOR, [Prop(LAMP_BASE, lamp)])
for plane in floor.zplanes:
    scene.zplane(plane)
scene.walkboxes(floor.boxes)
```

`FLOOR` is the walkable area and a prop's footprint (`LAMP_BASE`) is where
it stands on the floor, both as inclusive room coordinates. Actors walk
around a prop, are hidden behind it while their feet are further back than
its front edge, and are drawn over it from there on. The mask is a
room-sized image, non-zero where the prop is drawn; drawing it with the same
function as the background keeps the two from drifting apart.

How it works, for rooms that need something else:

* **Z-planes** are masks the size of the room: every set pixel is scenery
  that can cover actors.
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
light this way, and the hero is lit when he stands in it:

```python
LIGHT = (330, 300, 220)                      # red, green, blue scale; 256 = unchanged
under = {colours of the background inside the cone} | {the hero's colours}
lit = pal.shade("lit", sorted(under), LIGHT) # before saving the scene
scene.light("light", cone, feet=(96, H - 1), scale=LIGHT, colors=lit)
```

`scene.light` writes the light's costume (the picture, cropped) and the
story compiler sets it up on entering the room: the shadow table, an actor
named after the light, in shadow mode, that the pointer ignores. How the
engine builds the table decides what you have to provide:

* `setRoomShadow(r, g, b, first, last)` scales every palette colour by
  r/256, g/256, b/256 and picks the **nearest colour among entries
  first..last**. Without the right colours in that range, light turns things
  the wrong hue. `Palette.shade` adds exactly the colours the engine will
  look for; `shadow_table` computes the table the engine will build. (The
  `light` test fixture checks it against the engine.)
* Scaling multiplies, so black stays black: light shows on lit surfaces, not
  on a night sky.
* Actors are drawn in order of their y position, and a translucent actor
  recolours only what is drawn before it. Put its feet on the last row of
  the room view to light everyone on the floor.

### Colour cycling

A colour cycle moves the colours of a range of palette entries one place
along, again and again: water that flows, fire that flickers, lights that
blink, all without redrawing a pixel. Give the colours their own range in
the palette, draw with them, and say how fast they move:

```python
blues = pal.cycle("water", [(24, 64, 140), (32, 88, 170), (48, 112, 200), (32, 88, 170)])  # (first, last)
scene.cycle("water", blues, delay=8)                  # one step every 8 ticks of 1/60 s
scene.cycle("lamp", pal.cycle("lamp", [on, off]), delay=30, backward=True)
```

Each step, the colour of each entry moves to the next one (towards `last`;
with `backward`, towards `first`) and the last comes back at the first. So a
stripe painted in the range's colours in order seems to travel. `delay` is
in ticks of 1/60 s; the game runs 30 frames a second, so a cycle steps at
most once a frame (delay 2), and a delay of 3 steps on two frames out of
three. A room has up to 15 cycles, and their ranges can't overlap each
other or the colours a light shades to (Palette.shade's range), which the
cycle would move too. Everything drawn with a range's colours cycles:
costumes and object pictures as well as the background. Cycles run from the
moment the room is entered; the story can stop and start them
(`room.cycle`, see [Rooms, objects and exits](#rooms-objects-and-exits)).

A light can't fall on cycling colours (the build says where it does): the
engine moves the shadow table's entries with the colours, but doesn't draw
the light again for that, so under a light that stands still the colours
would stand still too. The `light` test fixture shows it.

The bridge reports each cycle (`cycles` in the state: `running`, `delay`,
`steps`), and `pixel`, `region` and `palette` the colours shown, so a
playtest can pin a cycle's speed (the `cycles` fixture waits for a step, then checks
that the next comes 15 frames later), its direction (the colour a pixel
shows after so many steps) and its look (`mark` and `expect changed`).

### Text and fonts

Text needs a charset. `make_charset` renders a TrueType font into one, and
the story names it (`Game(..., font="text")`):

```python
make_charset(OUT / "text.char", "press-start-2p", 8, style="outline", line_gap=2)
```

* Fonts are rendered without anti-aliasing, so use pixel fonts at their
  design size or a multiple of it. The toolchain ships **Press Start 2P**
  (8 px, SIL Open Font License 1.1); its license file is copied next to the
  build output. Any other `.ttf`/`.otf` works by path.
* `style="outline"` (default) or `"shadow"` keeps text readable over busy
  backgrounds; the outline uses room colour `outline_color` (default 0).
  Mind the width it adds when labels sit side by side (the build fails on
  labels that overlap): the fixtures' verb grids use `"shadow"`.
* A bitmap font in ScummC's BMP layout (`NAME.bmp`) is compiled automatically
  when nothing else made `NAME.char`.

### Sound effects

`maniac.engine.resources.sound` makes sound effects from code: waves to build,
shape, join and layer, written as the VOC files the engine plays.

```python
from maniac.engine.resources import sound

def rap(seed):
    body = sound.noise(0.05, seed=seed).lowpass(700).envelope(attack=0.002, release=0.045)
    thump = sound.sweep(160, 70, 0.05, volume=0.8).envelope(attack=0.002, release=0.045)
    return sound.mix(body, thump)

sound.save_voc((rap(1) + sound.silence(0.12) + rap(2)).normalize(0.9), OUT / "knock.voc")
```

* Make: `tone(freq, seconds, shape=)` (sine, square, triangle, saw),
  `sweep(start, end, seconds)` (a glide), `noise(seconds, seed=, color=)`
  (white or brown), `silence(seconds)`, `read_wav(path)`.
* Shape: `envelope(attack, decay, sustain, release)`, `gain`, `normalize`,
  `fade_in`, `fade_out`, `lowpass(hz)` (muffle), `highpass(hz)` (thin),
  `cut(start, end)`, `repeat(times, gap=)`, `resample(rate)`.
* Combine: `a + b` plays one after the other; `mix(a, (0.05, b))` layers
  them, each starting when its offset says.
* `save_voc(wave, path, rate=None)` writes what SCUMM v6 plays: 8-bit mono
  at 11025 or 22050 Hz (the default). It refuses a wave that would clip:
  `normalize()` it. 11025 Hz halves the size of low sounds (a hum).
  `save_wav(wave, path)` writes a 16-bit WAV file: a recording of a line
  (see [Voices](#voices)).
* Noise is seeded, so a rebuild writes the same file.

A shipped `NAME.wav` (PCM, any rate, any number of channels) is converted
by the build; a shipped `NAME.voc` must be one block of 8-bit PCM, which
the build checks.

### Music

`maniac.engine.resources.music` writes tunes as MIDI files, from notes:

```python
from maniac.engine.resources import music

theme = music.Song(tempo=92)
theme.part("Acoustic Bass", volume=96).play("D2:1 F2 A2 C3  G1 B1 D2 F2")
piano = theme.part("Electric Piano 1", volume=64)
piano.play("r:1 F3+A3+C4:1 r:1 F3+A3+C4:1  r:1 F3+B3+D4:1 r:1 F3+B3+D4:1")
drums = theme.drums(volume=48)
drums.play("ride:1 ride:0.67 ride:0.33 " * 8)
drums.at(0).play("r:1 hat_pedal:1 " * 8, velocity=40)   # layered: back to beat 0
theme.save(OUT / "theme.mid")
```

* Notes are `NOTE:BEATS`: `C4:1` (C4 is middle C), `F#3:0.5`, `Bb2:2`; a
  note without `:BEATS` takes the last length; `r` rests; `+` makes a chord.
* `song.part(instrument, volume=)`: a General MIDI instrument by name
  (`music.INSTRUMENTS`) or number; up to 15 parts. `song.drums()`: General
  MIDI percussion by name (`kick`, `snare`, `hat`, `ride`, ...: `music.DRUMS`).
* Each part plays its notes one after another; `rest(beats)` skips,
  `at(beat)` moves to a beat, to layer a second line on the same part.
* The song lasts whole bars up to its last note (or `length` beats), and a
  looping tune goes back to the start there.
* What plays it is the game's choice, `Game(..., music=)`:
  * `"adlib"` (the default): an emulated AdLib, FM synthesis rendering the
    General MIDI instruments with its own sounds, the way SCUMM games of the
    early 90s sounded on most PCs. Bright and simple; drums are thin.
  * `"gm"`: a General MIDI synthesizer (FluidLite) playing sampled
    instruments from the toolchain's SoundFont, MuseScore General (MIT
    license): closer to real instruments, like a Sound Canvas of the time.
  Write for the one you choose: the same notes sound quite different, so
  balance the parts' `volume` by ear (`maniac start --window --realtime`,
  or `record`). The `music` fixture uses `"gm"`, Knock Knock `"adlib"`.
  AdLib sounds the same, sample for sample, on every machine; General MIDI
  differs by rounding between platforms, so check its `audio` levels with
  a margin rather than its digest.

A shipped `NAME.mid` (type 0 or 1) works too. The build prepares every MIDI
file for iMUSE, SCUMM's music system: one track, with a beat of silence after
its end, so the loop goes back to the start before the track ends.

## 6. Below the story: ScummC

Stories compile to ScummC, the C-like language of the
[ScummC](https://github.com/AlbanBedel/scummc) compiler, and run on the
engine's interface in `src/maniac/engine/build/lib/` ([engine.md](../engine.md#the-interface)).
You meet it in three places:
game actions, the generated code when you want to see what a story became
(`build/games/NAME/*.scc`; comments name the `story.py` lines), and `.scc`
files of your own. ScummC's function reference is in
`build/src/scummc-*/man/functions/*.xml` (one file per function); the
engine variables are declared in `toolchain/share/scummc/include/scummVars6.s`.

**How the pieces fit.** SCUMM games bring their own user interface: the
engine only reports clicks and keys to scripts. The engine's interface
(`lib/maniac.scc`) turns them into sentences, runs them and keeps the
interface up to date; the generated `Story` room provides what differs per
game (the interface's layout, default replies, actor handlers, dialogues and
`main`), given to the interface as its hooks. `game.sch` configures it. A
game's own `.scc` files are compiled and linked with them. The contract
between a game and the interface, for games written in ScummC alone, is in
[engine.md](../engine.md#the-interface).

**Scripts.** `main` is started by the engine. Global scripts live inside a
`room` block (any room); a `local script` belongs to its room, and `local
script entry()` runs each time the room is entered. A script must be
declared before it is used. Calling a script runs it until it first waits
(`breakScript`, `waitForMessage`, ...) and then returns: to wait for it to
finish, loop with `do breakScript() while(isScriptRunning(script));`.

**Objects** declare their rectangle, hotspot, facing, name, state pictures
and a `verb(int vrb, int objA, int objB)` block, one `case` per verb. State 0
shows the background as painted; state *n* draws the *n*-th picture. Objects
of class `ClassUntouchable` are ignored by the pointer. After changing an
object's state that alters where actors can walk, update the boxes with
`setBoxFlags` and call `createBoxMatrix()`.

**Verbs** are the engine's on-screen buttons: text (or an object's picture)
at a position, with colours for normal, highlighted (under the pointer) and
dimmed. The sentence line, inventory slots and dialogue lines are verbs too.
A verb's text can show variables: the sentence line is named
`"%v{sntcVerb} %n{sntcObjA}"` (the name of the verb, then of the object).

**Speech** (`egoSay`, `actorSay`) appears over the speaker, in its talk
colour, and disappears after a delay; `waitForMessage()` waits for it. The
engine wraps lines to the space between the speaker and the nearer screen
edge, so speakers near an edge get narrow columns. Text that must stay on
screen, like "THE END", is drawn with the `printText` opcodes, which ScummC
names `cursorPrintBegin/At/Color/Center/End` and `cursorPrint("...")`.

### Idle: when the game waits for the player

`wait_idle`, `wait_until` and `expect idle` need to know when the game is
ready for the next action. By default the server goes by a convention:
input is enabled, no cutscene runs, nobody talks, no sentence is pending,
the player's actor stands still and the camera doesn't move. The interface
every game runs on follows it (also during dialogues and after the end). See
[Idle](../bridge-protocol.md#idle).

## 7. Playtests

A playtest is a walkthrough with assertions; `maniac play` exits 0 when it
passes. Knock Knock's and Greenhouse's `playtest.txt` are complete ones.

```
wait_idle 3000                # the intro
expect room Street
expect bitvar introDone 1
expect said "This is the place."
click_verb Use
click_object door
wait_until 600 object door state 1
expect object door drawn true
click_verb Use
click_object key              # an item: clicked in the inventory
click_object cabinet          # "Use the key with the cabinet"
approach gardener             # in a wide room: walk toward him until he is on screen
choose "Who are you?"         # a dialogue line
expect not_offered "Who are you?"
expect printed "THE END"
expect idle
```

**Names.** Refer to things by the story's names: the numbers are assigned by
the linker. `maniac build` saves the mapping as `symbols.json`, and the
server looks names up there: rooms, objects, items, actors, verbs (`LookAt`,
`PickUp`: the label in CamelCase), flags, counters and the library's own
(`theEnd`, `SentenceLine`). Objects, actors and verbs can also be given by
the name the player sees (`click_object the door`).

**Lines.** One bridge command or expectation per line. `#` starts a comment
at the beginning of a word, outside quotes; quote arguments with spaces.

**Expectations.**

* `room`, `var`, `bitvar`, `state OBJ STATE`, `has`, `lacks`, `idle`: the
  game's state. `var` and `bitvar` compare for equality; a flag is a
  `bitvar`, a counter a `var`. States go by the story's names (`expect state
  door open`), and objects in the bridge's replies carry their `state_name`
  (`wait_until 600 object door state_name open`).
* `said TEXT` and `printed TEXT`: something said or printed so far in the
  playtest contains TEXT (case ignored); `not_said TEXT`: nothing said so
  far does. Anything earlier counts, so check a line soon after the step
  that causes it.
* `offered TEXT`, `not_offered TEXT`: a dialogue line (any visible verb)
  shows TEXT, or none does (lines scrolled out of sight don't show).
  `choose TEXT` clicks it, scrolling the lines to it first if it is out of
  sight.
* `click_object THING right` clicks with the right mouse button.
* `actor`, `verb`, `object REF FIELD [OP] VALUE`, `pixel X Y FIELD ...`,
  `region X Y W H FIELD ...`, `text FIELD ...`, `game FIELD ...` (the whole
  state): any field of what the bridge reports, a dotted path reaching
  inside (`drawn.hidden`, `rect.1`), compared as text or with `== != < <= >
  >=`, or `has` and `lacks` for a list (`expect object can class_names has
  ClassUntouchable`).
* `mark NAME X Y W H`, then `expect changed NAME` or `expect unchanged
  NAME`: whether a rectangle of the screen shows something else now.
  `pixel`, `region` and `mark` take room coordinates after a `room` word
  (`expect region 580 88 120 28 room ...`), for a spot of a scrolling room
  wherever the camera is; it must be on screen.
* `warned TEXT`: the engine warned. Any engine warning no `expect warned`
  accounts for fails the playtest.
* `wait_until MAX EXPECTATION` runs the game a frame at a time until the
  expectation holds, instead of guessing a number of frames.
* `played SOUND`, `ended SOUND`, `stopped SOUND` (sound effects and
  music alike): a script started the sound, it ran to its end, a script stopped it (so far, like `said`).
  `playing SOUND`, `not_playing SOUND`: now. `sound SOUND FIELD ...`: a
  playing sound's `frames`, `plays`, `kind`. `audio [FRAMES] FIELD ...`:
  what was heard over the last FRAMES frames (default 1): `peak`, `rms`,
  `silent`.
* `voiced TEXT`: a line containing TEXT was spoken aloud (so far). `voice
  none`: no voice plays now; `voice FIELD ...`: the voice playing, its
  `line` (the ID `tools/maniac voices` lists), `text`, `source`
  (`recording` or `espeak`), `actor_symbol` and `frames`. The speaker's
  mouth is its animation: `expect actor gardener anim talkStart` (open) or
  `talkStop` (closed).
* `cycle NAME FIELD ...`: a colour cycle of the current room, by its name
  in the scene: `running`, `delay`, `backward`, `colors` and `steps`
  (taken since the room was entered). Actors report the `scale` they are
  drawn at (`expect actor you scale "[187, 187]"`).
* `transition leave|enter FIELD ...`: the last screen effect that took a
  room away or showed one: `name`, `steps`, `frame`. Effects run within a
  frame, so the bridge keeps what each step showed: `pixel` and `region`
  take `during leave|enter STEP` (`expect region 0 0 320 144 during leave 18
  brightness.max 0`). Fades show frame by frame in `pixel`'s `rgb`: wait
  for a step of one, then step on (`wait_until 100 pixel 100 20 rgb "[115,
  80, 49]"`). A fade outside a cutscene doesn't keep the game from being
  idle: `wait_idle` can return while it runs.

**Rooms wider than the screen.** `click_object` only clicks what is on
screen (objects and actors report `on_screen`), as a player can. `approach
THING` walks there the way a player does: it clicks the floor near the
screen's edge on the thing's side and waits, until the thing is on screen.
Approach before picking a verb: clicking the floor drops a half-built
sentence. The camera is in the state (`expect game camera.x 560`,
`camera.mode follow`, `camera.follows_symbol hero`, `screen.scroll_x`;
see [Coordinates](../bridge-protocol.md#coordinates)), and `maniac look` shows
it and marks what is off screen.

**Rendering.** What the engine drew is part of the state, so rendering is
asserted like anything else: whether scenery hides an actor (`expect actor
hero drawn.hidden > 0`), which pose it shows (`drawn.limbs`), which layer is
on top at a point (`expect pixel X Y layer background`), what a whole
rectangle shows (`expect region 0 0 320 144 brightness.max < 8`: pixels per
layer, actor and colour, brightness), where text is and in which colours
(`expect text ...`). See
[What is on screen](../bridge-protocol.md#what-is-on-screen).

**Sound.** So is what is heard. In a stepped session the bridge mixes each
frame's sound itself, as long as the frame lasts in game time, so a sound
lasts the same number of frames on every run, music included: Knock Knock
pins the two raps of its knock over the street theme frame by frame
(`expect audio peak > 10000`, `step 2`, `expect audio peak < 10000`), and
that the theme has looped (`expect sound theme frames > 900`). To hear the result,
`tools/maniac do record start` and `record stop` write a WAV file (in
`runs/current/sounds/` without a path); a windowed realtime session
(`maniac start --window --realtime`) plays through the speakers. See
[What is heard](../bridge-protocol.md#what-is-heard).

**Voices.** The mouth moves on the same frames on every run too: on frame N
of a voice, the engine's speech clock reads 2 × (N − 1) ticks of 1/60 s.
The `voices` fixture pins the gardener's recorded "Here." that way, its mouth
closing between the two syllables (`wait_until 300 voice line
gardener_here_f17d`, then `step` and `expect actor gardener anim ...`). See
[Voices](../bridge-protocol.md#voices).

The full command and expectation reference is in
[bridge-protocol.md](../bridge-protocol.md#playtest-scripts).

## 8. Debugging

* **Story errors** list every mistake found, each with its `story.py` line.
  An error in ScummC the story produced (a game action's code) names the
  story line it was generated from and the generated file.
* **Build errors** of the tools print their command and output; `warnings`
  in the build's JSON are things that compile but rarely do what was meant.
* **The engine crashed or exited**: `tools/maniac log` shows its output.
  Script errors also come back as `{"event":"fatal",...}` and end the
  session; an error while the game starts ends it at once, and `start` shows
  it.
* **Engine warnings** (the engine let a script do something wrong) are
  events: `look` shows them, playtests fail on them.
* **What is running**: `tools/maniac do scripts` lists the live script slots
  by name; `do events` drains dialogue, printed text, room changes, sounds
  and warnings; `do sounds` lists the sounds playing; `do var NAME` reads any variable.
* **The game never becomes idle**: see [Idle](#idle-when-the-game-waits-for-the-player).

## 9. Pitfalls

* `go_to` must come last: leaving a room ends the scripts of the room left,
  so nothing after it would run (the build says so). It can't be in a
  cutscene or a dialogue line; put it after `talk(...)` instead.
* An item taking itself (`take(key)` in the key's own handler) is moved to
  the end of the handler: the engine ends an item's scripts when it leaves
  the inventory.
* `voice` is a ScummC keyword (it declares sounds); don't name anything that.
* Image sizes, and the x and width of objects with pictures, must be
  multiples of 8.
* An actor walks over scenery it should pass behind: the scenery needs a
  z-plane and the boxes behind it a mask. See
  [Depth](#depth-walking-behind-scenery).
* Legs a blur while the actor walks at a normal pace: no animation speed is
  set. See [Actors](#actors).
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

* A dead end fails the build: a move that leaves the game impossible to
  finish (see [Can it be finished?](#can-it-be-finished-the-solver)). Give
  the player another way, or don't let the move happen (a condition), as
  the error's path shows.
* A game action whose ScummC changes what a condition reads needs an
  `effect=`, or the build can't tell where the story goes.

## 10. References

* [bridge-protocol.md](../bridge-protocol.md): every bridge command, the state
  and what is on screen, the playtest reference.
* `src/maniac/stash/story.py` (the story API, with docstrings),
  `src/maniac/stash/scene.py` (scenes) and `src/maniac/engine/build/lib/` (the
  engine's interface; [engine.md](../engine.md)).
* ScummC's function reference: `build/src/scummc-*/man/functions/*.xml`;
  engine variables: `toolchain/share/scummc/include/scummVars6.s`.
* [development.md](../development.md): working on the toolkit itself.
