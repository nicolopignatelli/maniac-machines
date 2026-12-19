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
two-object verbs, a dialogue, two rooms. The other stories in
`tests/stash/fixtures/` show one feature each, and `tests/engine/fixtures/` the
engine's side of the rest, in ScummC (see
[tests/README.md](../../tests/README.md)). All are fixtures of the test suite,
so they build and play with the current toolkit.

The reference is in the code: each module named below says in its docstrings
what its classes and functions do and take. This guide says what to do, in
what order, and what to watch for.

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

A game directory holds `story.py`, `assets.py`, recordings of its lines in
`voices/` (see [Voices](#voices)) and a `playtest.txt` (see
[Playtests](#7-playtests)), besides anything the engine builds directly:
costumes (`.scost`, which `assets.py` may write instead), ScummC of your own
(see [Below the story](#6-below-the-story-scummc)) and hand-made resources.
`maniac.stash.compile` and [engine.md](../engine.md) list them.

`maniac build GAME_DIR [-o OUT]` runs `assets.py OUT`, compiles the story into
ScummC (`maniac.stash.storyc` says what it writes), checks that the game can be
finished from wherever the player gets to (a dead end fails the build: see
[Can it be finished?](#can-it-be-finished-the-solver)), and has the engine
compile and link the lot (`maniac.engine.build.pipeline` says with which
tools, in which order). A failing step prints what went wrong: a story
mistake with its `story.py` line, a tool's exact command and output. The JSON
printed on success lists the steps and any `warnings`.

Everything lands in the output directory (`build/games/NAME/` by default):
the game data, the generated ScummC, `symbols.json` (the number of every
name, which playtests and `tools/maniac do` look names up in) and the
license of any bundled font used.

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
tools/maniac log                           # the engine's output (-n N lines)
tools/maniac stop
```

`tools/maniac --help` describes every command and its options, `tools/maniac
do help` the bridge's commands ([bridge-protocol.md](../bridge-protocol.md)).

* Check behaviour through the state (`look`, `do`) and pin it down in
  playtests; screenshots (`look --shot`, `do screenshot`) are for judging
  how the art looks.
* `start --window --realtime` shows the game in a window at normal speed,
  to play it yourself.
* Saves are kept with the built game, but only for that build: after
  changing the story, a save from before can't be loaded, so get back to a
  point by replaying a playtest.

## 4. The story

`story.py` builds a `Game` with `maniac.stash.story`; running it only builds a
model, which the build checks and compiles. The module's docstring shows the
shape of a story, Knock Knock's `story.py` a whole one. Things get names
(identifiers), and those names are what playtests and the server use. Every
mistake the build finds is reported with the `story.py` line it comes from.

### The game and its interface

`Game` takes the title, the font (a charset `assets.py` made: `"text"` for
`text.char`), the interface, the cursor (a picture `assets.py` drew), what
plays the music and how rooms change.

The interface is what sits under the room view: a sentence line saying what
a click will do ("Look at the door", "Use the key with"), verb buttons, the
inventory and, during a dialogue, the lines to pick from. Pick it first: it
decides how high the room view is, and so every scene. There are two
presets of the engine's default presentation, `VerbGrid` (the classic grid
of verbs, the inventory beside it) and `VerbRow` (one row, for few verbs);
their docstrings (`maniac sdk default.VerbGrid`) say how high each leaves the
room view. Their positions, spacing, slot sizes and `Colors` are
parameters.

The build measures every label with the game's font, as the engine does, and
fails when two overlap (verbs, the sentence line at its longest, the
inventory, the dialogue lines and their arrows) or one runs off the screen,
where the engine would leave letters out.

The standard verbs are `WALK_TO LOOK_AT PICK_UP USE OPEN CLOSE PUSH PULL
TALK_TO GIVE`; `Verb("Smell", reply="Nothing.")` makes another. Walk to is
always there, a button or not; clicking an empty spot walks there.

**The right mouse button** uses a thing's own verb at once, whatever
sentence was being made: `thing.right_click(verb)` sets it, else the
compiler picks one by what the thing is (`Compiler.right_verb` in
`maniac.stash.storyc`). While the pointer is on a thing, that verb's button
shows in `Colors.right`. A right click anywhere else does what the left one
does.

### Actors

`game.actor(...)` makes a character; the label is what the player sees ("you",
"the gardener"). An actor without a costume is never seen, only heard (Knock
Knock's host behind the door). `game.player` is the actor the player
controls.

Three settings decide how a walk looks, and they have to agree:

* **Frame rate.** Stories run at 30 frames a second.
* **Walk speed.** `walk_speed=(x, y)` is how many pixels the actor moves per
  frame, horizontally and vertically. Without it actors walk the engine's 8
  by 2, very fast at 30 frames a second. In a room wider than the screen the
  camera keeps the pace of the actor it follows, and pans default to the
  player's speed.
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
scene `assets.py` wrote (see [Scenes](#scenes)). Each room's scene must be as
high as the interface leaves for the room view, and at least as wide as the
screen (320).

A wider scene (up to 3272) makes a room that scrolls: the camera follows the
player from the moment they enter. Once they pass three quarters of the
screen it scrolls at their pace, and when they stop it goes on to centre
them; it stops at the room's edges while the player walks on. `pan_to(...)`
shows something elsewhere in the room, `follow()` brings the camera back.

The room's `object`, `exit`, `item`, `on_enter` and `cycle` add what the
story names in it, each at the scene's area or point of that name. Paint an
object's default look into the background and draw pictures only for the
states that change it. Points are named: by name (`"arrive"`) in the room's
own handlers, as `room.at("arrive")` anywhere else. A colour cycle the story
names can be stopped and started (see [Colour cycling](#colour-cycling));
cycles it doesn't name just run:

```python
lamp = shed.cycle("lamp")
switch.on(USE, when(is_running(lamp), stop(lamp), say("Off."), otherwise=[start(lamp), say("On.")]))
```

### Transitions and fades

A room change takes the room away by one screen effect and shows the next
by another: `Transition(leave, enter)`, for the whole game
(`Game(transition=...)`) or for one exit or `go_to`. The effects, and what
each looks like, are `LEAVE_EFFECTS` and `ENTER_EFFECTS` in
`maniac.stash.story`.

Leaving by anything but `none`, the screen is black when the next room comes
in; so a scroll that pushes one room out with the next goes with `none`:

```python
shed.exit("door", "the door", to=garden, at="from_shed", transition=Transition("none", "scroll_left"))
```

The engine runs an effect within a single frame, waiting between its steps:
the game takes no frames for it. To take the screen away without leaving the
room ("later that day") there are `screen_out` and `screen_in`; to change its
brightness or tint, `fade`, whose level stays through room changes until a
fade changes it. Everything on screen fades, the interface, text and cycling
colours too.

### Handlers: what a verb does

`thing.on(verb, actions...)` says what happens when the player uses `verb`
on an object, an item or an actor. Before the actions run, the player walks
to the object (its area's hotspot) or actor, unless they carry it. A verb
nothing handles gets the verb's reply.

A thing between the verb and the actions makes a two-object sentence:
`key.on(USE, door, ...)` is "Use the key with the door". Two-object sentences
start with something the player carries: clicking Use, then a carried item
without a handler for Use alone, makes the sentence line wait for the second
object. Either thing can hold the handler (`door.on(USE, key, ...)` means the
same).

The actions and conditions are the functions `maniac.stash.story` exports,
each with its docstring: saying, walking, placing and facing actors, object
states, flags, counters, items, going to another room, cutscenes,
conditions (`when`, `once`), dialogues, pauses, the camera, sounds, colour
cycles, fades and screen effects, and the end of the game. `tools/maniac
describe` shows what each handler became.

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
presses Esc with `key esc`. The `cutscenes` fixture skips one that does a
bit of everything.

### Items and the inventory

`game.item(...)` is something the player can carry, shown in the inventory
by its icon, which `assets.py` draws to fit the inventory slots. It gets to
the player in one of three ways, and the build fails on an item with none:
`carried=True` (from the start), `room.item(item)` (it lies in a room; Pick
up takes it) or `give(item)` in some action. In playtests, the item's name
means whichever the player can reach.

### Dialogues

A dialogue is a graph of nodes, each a set of lines the player picks from;
it starts at the first node, and `talk(dialogue)` runs it. `Node.option`
says what a line does; Greenhouse's gardener has a whole one. The build
checks that every node is reachable, every `to` exists and some line ends
the dialogue.

A node can offer more lines than the interface shows: then arrows beside the
first and the last row scroll them a line at a time (`Layout.line_arrows`
places them elsewhere), and picking a line shows the lines from the first
again.

### Sounds and music

`game.sound(name)` declares a sound effect, `game.music(name)` a tune; each
needs its file, written by `assets.py` (see [Sound effects](#sound-effects)
and [Music](#music)) or shipped with the game, which the build checks.
`play` and `stop` play them from any room; Knock Knock knocks, hums and
plays a theme.

* `room.music = tune`: entering the room starts the tune, looping, unless
  it plays already, and stops any other tune. A room without music leaves
  the music as it is.
* Effects and music play at once, mixed: the knock over the street theme.
* What plays the music is the game's choice (`Game(music=...)`, see
  [Music](#music)); `maniac start --music` overrides it for a session, to
  compare.

### Voices

Lines can be spoken aloud, the speaker's mouth moving with the voice, as in
the talkie editions of the SCUMM games. A line is voiced by its recording,
or else by eSpeak NG when its speaker has a `Voice`; `maniac.stash.voice`
says how (a `Voice`'s settings, where recordings go, how the mouth follows).

```python
gardener = game.actor("gardener", "the gardener", costume="gardener",
                      voice=Voice("en-gb", variant="grandpa", pitch=35, speed=150))
```

* **Recordings** are `voices/ID.wav` in the game directory, or written there
  by `assets.py` (`sound.save_wav`), and are spoken also for an actor without
  a voice. `tools/maniac voices` lists every line with its ID, which changes
  when the line does; the build warns about recordings that match no line.
  The player's lines include verb replies ("That doesn't do anything.") and
  dialogue choices.
* **The mouth** is the costume's `talkStart` (open) and `talkStop` (closed)
  animations, so the costume needs both: `write_still_costume(...,
  talk=...)` adds them to a still costume; a hand-written costume defines
  them (Knock Knock's hero loops two pictures in `talkStart`). Without a
  voice, `talkStart` plays for as long as the text shows.
* Text shows as well: the line stays until both its voice and its reading
  time are over.
* eSpeak NG speaks the same on every run and platform, so a voiced line is
  the same file on macOS and Linux.

### Game actions in ScummC

For what the actions don't cover, a game defines its own, in ScummC, with
`action` (or `scumm`, used once); their docstrings say how. Greenhouse's
`water` is one. Declare in `needs=` and `changes=` what the code reads and
changes, and give an `effect=` saying what it does in story actions when a
condition reads something it changes: the solver can't read ScummC. An action
that turns out generally useful belongs in `maniac.stash.story`.

### Can it be finished? (the solver)

`maniac build` runs the solver on every story: a model of the game that
plays it as the interface does and maps every situation the player can get
into from the start (`maniac.stash.solve` says what it models and how). The
build fails on

* a **dead end**: a move after which the end (`end_game`) can't be reached
  any more, whatever the player does: giving away the key the door needs,
  say. The error names the move and the fewest moves that lead to it;
* a game with an `end_game` that no way from the start reaches.

It warns about what nothing reaches: a room never entered, an item never
carried, a dialogue line never offered, a handler the player can never run.
A story without an `end_game` has nothing to finish and gets only the
warnings. A counter that goes up and down without end makes too many states,
and the solver says so.

`tools/maniac solve GAME` prints the same, with the walkthrough: the fewest
moves to the end, as a player would put them; `--playtest FILE` writes it as
a playtest.

**The engine check.** The solver's verdicts are about its model, so
`tools/maniac solve GAME --check`, on a session just started, plays the
solver's moves in the engine and compares what the bridge reads after each
with what the model predicts (`maniac.stash.replay` says what it plays and
compares). `tools/test` runs it on every fixture with a story.

## 5. Assets from code

`maniac build` runs `assets.py OUT_DIR`; everything it writes goes in
`OUT_DIR`. It draws with `maniac.engine.resources.assets`, whose module
docstring lists the SCUMM v6 conventions worth knowing (read it first), and
describes the scenes with `maniac.stash.scene`. Knock Knock's `assets.py` is
a whole one.

### Scenes

A `Scene` is a room's picture with everything the story names in it: its
z-planes, walkboxes, areas, points, lights and colour cycles. The module
docstring of `maniac.stash.scene` shows one and says what each part is. Lay a
scene out from a few numbers, as Knock Knock does from the top of the
pavement, the wall, the lamp and the door, so moving one moves everything
that depends on it.

### Palette

A room has one 256-colour palette, taken from its background image. A
workable layout:

| Indices | Use |
|---|---|
| 0–15 | The EGA colours (`Palette()` starts with them); text colours like 15 (white) and 14 (yellow) come from here, and the interface uses 7, 8, 11 and 15 by default. |
| 16– | Scene colours: `pal.add`, `pal.ramp`, `pal.cycle`. |
| 224–239 | Costume colours (see below). |
| 255 | The cursor's transparent colour. |

Past entry 15, the engine doesn't load a colour whose red, green and blue
are all 252 or more: such a slot would show whatever the previous room had
there. `Palette` and the scene build refuse them; make one channel 251 or
less.

Draw with Pillow on mode `"P"` images whose pixel values are palette indices
(`sprite` turns ASCII art into one, `paste` composites), and save them with
`save_bmp` (scenes save their own).

### Costumes

A costume picture has its own small palette mapped onto the room's (see the
`assets` module docstring). So: put the actor's colours in the room palette
at 224 and up, and draw the frames with values 1, 2, 3, ...
(`save_bmp(..., ncolors=16)`).

Knock Knock's `hero.scost` defines the animations the engine plays by itself
(`init`, `walk`, `stand`, `talkStart`, `talkStop`) for directions `E W N S`;
`flags = FLIP;` lets the engine mirror east-facing frames for west. For a
picture that never moves, `write_still_costume` writes the costume. Name an
actor's costume in the story: `costume="hero"` for `hero.scost`.

### Walkboxes

Actors walk inside boxes (`Box`); boxes that share an edge connect, and the
routes between them are computed for you. A box's `scale` makes actors in it
smaller, by a `Scale` for a floor that recedes; the build checks that sizes
change smoothly. Draw costumes at the size actors have up front: the engine
shrinks them by leaving out rows and columns of pixels, it doesn't enlarge
them. The bridge reports each actor's `scale`.

### Depth: walking behind scenery

Actors are drawn over the room's background, so anything painted into it, a
lamp post, a pillar, a table, is behind them unless the scene says
otherwise. For scenery standing on a rectangular floor, describe each piece
as a `Prop` and let `layout_floor` produce the walkboxes and the z-planes
together (Knock Knock's street lamp). Draw a prop's mask with the same code
that paints it into the background, so the two can't drift apart.

For rooms that need something else, `save_zplane`, `Box` and `layout_floor`
say how planes and box masks work. The one thing to know: the engine clips
an actor against one plane only, so a plane must hold everything in front of
the boxes that use it. The `depth` engine fixture checks this against the
engine.

### Light and shadow: translucent actors

SCUMM v6 can't blend colours, but it can recolour: an actor in *shadow mode*
replaces each pixel under it with that pixel's entry in the room's *shadow
table*. A table that darkens makes shadows; one that brightens makes light.
Knock Knock's street lamp lights the hero this way: `scene.light` adds the
light, and `Palette.shade` the colours the engine looks for when it builds the
table (their docstrings say how).

* Without the lit colour of everything under the light in that range, light
  turns things the wrong hue: build it from everything the light can fall
  on, actors included.
* Scaling multiplies, so black stays black: light shows on lit surfaces, not
  on a night sky.
* Actors are drawn in order of their y position, and a translucent actor
  recolours only what is drawn before it. Put its feet on the last row of
  the room view to light everyone on the floor.

The `light` engine fixture checks the table against the engine.

### Colour cycling

A colour cycle moves the colours of a range of palette entries one place
along, again and again: water that flows, fire that flickers, lights that
blink, all without redrawing a pixel. Give the colours their own range in
the palette (`Palette.cycle`), draw with them, and say how fast they move
(`Scene.cycle`).

* `delay` is in ticks of 1/60 s, and the game runs 30 frames a second: a
  cycle steps at most once a frame (delay 2), and a delay of 3 steps on two
  frames out of three.
* Everything drawn with a range's colours cycles: costumes and object
  pictures as well as the background.
* Ranges can't overlap each other or the colours a light shades to, which
  the cycle would move too, and a light can't fall on cycling colours: the
  engine doesn't draw the light again when the colours move. The build says
  where.

The bridge reports each cycle, and `pixel`, `region` and `palette` the
colours shown, so a playtest can pin a cycle's speed, direction and look; the
`cycles` engine fixture does.

### Text and fonts

Text needs a charset: `make_charset` renders a TrueType font into one, and
the story names it (`Game(..., font="text")`).

* Fonts are rendered without anti-aliasing, so use pixel fonts at their
  design size or a multiple of it. The toolchain ships **Press Start 2P**
  (8 px, SIL Open Font License 1.1); its license file is copied next to the
  build output. Any other `.ttf`/`.otf` works by path.
* An outline (the default) or a shadow keeps text readable over busy
  backgrounds. Mind the width it adds when labels sit side by side (the
  build fails on labels that overlap): the fixtures' verb grids use
  `"shadow"`.
* A bitmap font in ScummC's BMP layout (`NAME.bmp`) is compiled automatically
  when nothing else made `NAME.char`.

### Sound effects

`maniac.engine.resources.sound` makes sound effects from code: waves to build,
shape, join and layer, written as the VOC files the engine plays. Its module
docstring has the whole set; Knock Knock's `assets.py` makes its knock and
its hum with it.

* `save_voc` refuses a wave that would clip: `normalize()` it. Writing at
  11025 Hz halves the size of low sounds (a hum).
* Noise is seeded, so a rebuild writes the same file.
* A shipped `NAME.wav` is converted by the build; a shipped `NAME.voc` must
  be one block of 8-bit PCM, which the build checks.

### Music

`maniac.engine.resources.music` writes tunes as MIDI files, from notes; its
module docstring has the notation. Knock Knock's and the `cutscenes`
fixture's `assets.py` write one each. A shipped `NAME.mid` works too.

What plays it is the game's choice, `Game(..., music=)`:

* `"adlib"` (the default): an emulated AdLib, FM synthesis rendering the
  General MIDI instruments with its own sounds, the way SCUMM games of the
  early 90s sounded on most PCs. Bright and simple; drums are thin.
* `"gm"`: a General MIDI synthesizer (FluidLite) playing sampled instruments
  from the toolchain's SoundFont, MuseScore General: closer to real
  instruments, like a Sound Canvas of the time.

Write for the one you choose: the same notes sound quite different, so
balance the parts' `volume` by ear (`maniac start --window --realtime`, or
`record`). AdLib sounds the same, sample for sample, on every machine;
General MIDI differs by rounding between platforms, so check its `audio`
levels with a margin rather than its digest.

## 6. Below the story: ScummC

Stories compile to ScummC, the C-like language of the
[ScummC](https://github.com/AlbanBedel/scummc) compiler, and run on the
engine's interface in `src/maniac/engine/build/lib/`: the generated `Story`
room gives the interface its hooks ([engine.md](../engine.md) describes the
interface and its contract with a game). You meet ScummC in three places:
game actions, the generated code when you want to see what a story became
(`build/games/NAME/*.scc`; comments name the `story.py` lines), and `.scc`
files of your own. ScummC's function reference is in
`build/src/scummc-*/man/functions/*.xml` (one file per function); the
engine variables are declared in `toolchain/share/scummc/include/scummVars6.s`.

What trips people up:

* **Scripts.** `main` is started by the engine. Global scripts live inside a
  `room` block (any room); a `local script` belongs to its room, and `local
  script entry()` runs each time the room is entered. A script must be
  declared before it is used. Calling a script runs it until it first waits
  (`breakScript`, `waitForMessage`, ...) and then returns: to wait for it to
  finish, loop with `do breakScript() while(isScriptRunning(script));`.
* **Objects.** State 0 shows the background as painted; state *n* draws the
  *n*-th picture. Objects of class `ClassUntouchable` are ignored by the
  pointer. After changing an object's state that alters where actors can
  walk, update the boxes with `setBoxFlags` and call `createBoxMatrix()`.
* **Verbs** are the engine's on-screen buttons, and the sentence line,
  inventory slots and dialogue lines are verbs too. A verb's text can show
  variables: the sentence line is named `"%v{sntcVerb} %n{sntcObjA}"`.
* **Speech** (`egoSay`, `actorSay`) disappears after a delay;
  `waitForMessage()` waits for it. The engine wraps lines to the space
  between the speaker and the nearer screen edge, so speakers near an edge
  get narrow columns. Text that must stay on screen, like "THE END", is
  drawn with the `printText` opcodes, which ScummC names
  `cursorPrintBegin/At/Color/Center/End` and `cursorPrint("...")`.

### Idle: when the game waits for the player

`wait_idle`, `wait_until` and `expect idle` need to know when the game is
ready for the next action. The bridge goes by how the interface every game
runs on is scripted: input is enabled, no cutscene runs, nobody talks, no
sentence is pending, the player's actor stands still and the camera doesn't
move ([bridge-protocol.md](../bridge-protocol.md) has the details). A game
keeps to it by waiting for its own lines and turning input off only in
cutscenes.

## 7. Playtests

A playtest is a walkthrough with assertions; `maniac play` exits 0 when it
passes. Knock Knock's and Greenhouse's `playtest.txt` are complete ones, and
[bridge-protocol.md](../bridge-protocol.md) has the language: one bridge
command or expectation per line, and every expectation there is.

* **Names.** Refer to things by the story's names, never numbers: the linker
  assigns those. Objects, actors and verbs can also be given by the name the
  player sees (`click_object the door`), states by the story's names
  (`expect state door open`).
* **Don't guess frames.** `wait_until MAX EXPECTATION` runs the game a frame
  at a time until the expectation holds.
* **Check soon.** `said`, `printed`, `played` and the like look at
  everything since the playtest began, so check a line soon after the step
  that causes it.
* **Warnings fail.** Any engine warning no `expect warned` accounts for
  fails the playtest.
* **Rooms wider than the screen.** `click_object` only clicks what is on
  screen, as a player can; `approach THING` walks there the way a player
  does. Approach before picking a verb: clicking the floor drops a
  half-built sentence.
* **Rendering is state.** What the engine drew is asserted like anything
  else: whether scenery hides an actor, which pose it shows, which layer is
  on top at a point, what a rectangle shows, where text is.
* **So is sound.** In a stepped session the bridge mixes each frame's sound
  itself, so a sound lasts the same number of frames on every run, music
  included: Knock Knock pins the two raps of its knock over the street theme
  frame by frame. Voices too: the mouth moves on the same frames on every
  run (the `voices` engine fixture). To hear the result, `tools/maniac do
  "record start"` and `"record stop"` write a WAV file; a windowed realtime
  session plays through the speakers.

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
  and what is on screen, the playtest language.
* `src/maniac/stash/`: `story.py` (the story API), `scene.py` (scenes),
  `voice.py`, `solve.py` and `replay.py` (the solver and its engine check),
  each with its docstrings.
* `src/maniac/engine/resources/`: `assets.py`, `charset.py`, `sound.py`,
  `music.py`; `src/maniac/engine/build/lib/`, the engine's interface
  ([engine.md](../engine.md)).
* ScummC's function reference: `build/src/scummc-*/man/functions/*.xml`;
  engine variables: `toolchain/share/scummc/include/scummVars6.s`.
* [development.md](../development.md): working on the toolkit itself.
