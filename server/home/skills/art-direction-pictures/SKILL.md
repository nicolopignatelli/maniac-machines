---
name: art-direction-pictures
description: Use when working out or changing, with the director (the user), the direction of a Maniac Machines game's own pictures, those the player sees while playing: how they are rendered, where their detail goes, how a room's colours are shared out, and what the rooms, the characters in them, the items and the special screens (close-ups, maps, title cards) must achieve and how they should look. It directs whoever draws them; it draws nothing.
---

# The direction of the game's pictures

What the direction holds, field by field, is in the Studio's
`schemas/visuals.schema.json`, under `in_game.pictures`. The director
decides how the game's pictures look: you propose and explain; they choose.

What follows comes from background artists, art directors and designers of
point-and-click games, and from animators on staging and colour
([references/pictures-in-play.md](references/pictures-in-play.md) has
where each point comes from). The references are for you: pass the
knowledge on in your own words, without citing the people or the games it
comes from.

## What this direction is

The game's pictures are the rooms, the characters, the items and the
special screens as the player sees them while playing. Their direction is
one layer of how the game looks (the `visuals` skill): it adds to the
visual direction what is true of the game's own pictures, and never
contradicts it. If it has to, the visual direction changes first, with the
director. Beside it, the direction of the animation and the direction of
the interface (the `art-direction-animation` and `art-direction-interface`
skills) complete the game's layer.

* **It directs; it doesn't draw.** It says, in words, what each kind of
  picture must achieve and how it should look, so that whoever draws the
  game (a person or a tool, now or later) draws it right without asking.
  It never draws, never chooses pixels, never sets a size in numbers where
  a principle would do.
* **No content.** It names no room, character, item or moment: what each
  one is comes from the director, and its own picture from the skill of
  its kind (`rooms`, `characters`, `items`). Where it speaks of what is
  drawn, it speaks of kinds of thing (the protagonists, what the player
  can use, the set dressing), never of particular ones.
* **No repetition.** What the visual direction says (its idea, hierarchy,
  framing, palette and refusals) this direction doesn't say again: it
  says what they become on the game's screen.
* **The artwork is the reference, not the game.** A room's, a character's
  or an item's picture in the project is artwork, made outside the game.
  The game's pictures are drawn again for the screen, from those
  references, following this direction.

## The canvas

Every game made with the Studio is drawn on the same canvas. The direction
works within it and never restates it.

* **The screen is 320 by 200 pixels,** and the room shares it with the
  interface (the `art-direction-interface` skill decides how). A room can
  be wider than the screen and scroll sideways.
* **A pixel is a decision.** At this size a face is a few pixels across,
  an item's icon a few dozen: one pixel more or less changes an
  expression, a shape, what a thing is taken for.
* **A room shows at most 256 colours,** and everything on screen while it
  is shown draws with them: the characters' colours are the room's. A
  character seen in many rooms needs their colours in each of them, and
  so does the interface.
* **A room can have layers in front of the characters,** for what they
  walk behind.
* **Characters can shrink with depth,** without smoothing: a smaller
  character loses pixels, and with them detail.
* **Text is drawn in the game's own lettering** (the interface's
  direction says how it looks).

## Working it out with the director

* **Start from what is there.** Read the visual direction and the
  artwork's direction, look at the artwork the director has accepted, and
  read the rooms (their layouts and spots), the cast, the items and the
  puzzles. The game's pictures answer to all of them: a direction that
  would suit any game suits none.
* **Translate, don't start over.** The visual direction holds in any
  medium; ask what each of its choices becomes at this size: which of the
  artwork's qualities survive on the canvas, which must be simplified,
  and how.
* **Offer real alternatives.** Propose two or three directions that differ
  in their choices (rendering, where the detail goes, how the characters
  stand out from the rooms), not in their adjectives. Give each its idea
  in a line and one room of the game seen through it, with the
  protagonists in it.
* **Put the open questions to the director.** Where the craft offers two
  sound answers, the director picks; say what each costs and gains (Its
  parts, below, names them).
* **Test it against play.** Picture the direction in a room the player
  crosses often, in one they are stuck in, in a crowded one and in the
  darkest one: it has to work in each.
* **Changes ripple.** Every picture of the game follows this direction;
  changing it once pictures exist means redrawing them. Say which a
  change touches before making it.

## Its parts

Each part says what its kind of picture must achieve and how it should
look. The aims below are what each part must settle; how the game settles
them is the director's.

### Rendering

How the game's pictures are made, all of them: the line (outlined shapes
or shapes against shapes), the edges, how colours are mixed (flat, or
blended by patterns of pixels), how light and shading fall, and how the
characters sit in the rooms' light. Say it so that two pictures drawn
months apart, by different hands, come out alike: name techniques, not
qualities.

* **Outlines are a choice.** Outlined characters and shapes stand apart
  from what is behind them, which matters when they share a room's
  colours; outlines must then be darker than both sides. Without them,
  shapes stand apart by value and colour alone, which asks more of every
  room. Rooms and characters drawn one with outlines and one without
  rarely look like one world.
* **Characters and rooms in one light.** Flat characters on shaded rooms
  look pasted on; say how the characters take the rooms' light, if they
  do, and what stays theirs in every room.
* **Mixing colours with patterns** widens what few colours can show, and
  becomes a look of its own; say whether the game uses it, and where.

### Detail

How much is drawn, how finished it is, where the detail goes and what is
simplified away. In a game, detail is also a promise: the player looks
where the detail is, and takes what is detailed for something to use.

* **Detail is an open question:** rooms rich with things worth a look,
  which keep the needed ones from being given away and keep a stuck player
  entertained, or rooms restrained so that only what matters catches the
  eye. Either way, say where the detail goes and what tells the player
  which detailed things matter.
* **Spend it on what the hierarchy puts first,** as the visual direction
  ranks things, and keep what is far, repeated or merely there simple.
* **Detail multiplies on what moves:** each detail on a character is drawn
  again in every frame (the animation's direction weighs it).

### Colours

How the colours of a room are shared out. Because everything in a room
draws with its colours, this is a budget, and it is the direction's to
set.

* **What every room keeps** for the characters and the interface, so that
  they look the same wherever they are; and what each room spends on
  itself.
* **What sets the room's colours:** the palette's colour script at that
  moment of the story, as the visual direction gives it, within that
  budget.
* **The characters against the rooms:** say how a character stays seen in
  a room whose colours are close to theirs, and how a room's colours make
  room for who is in it.

### Rooms

What the rooms must achieve in play and how they look. A room is not a
picture to look at once: the player walks in it, searches it and may stay
in it for a long time.

* **It tells the player where to look.** The strongest contrast and the
  extreme values go where the action is; a room that confuses the eye
  makes a puzzle nobody designed.
* **It shows what can be done in it.** Its ways out, its floor and the
  spots of its layout (the `rooms` skill) read as what they are; set
  dressing reads as set dressing, so that the player doesn't take it for
  something to use.
* **Its depth has roles.** Say what the layers in front of the
  characters, the floor they walk on and the background each do, and how
  much the foreground may hide.
* **It is seen from where the visual direction frames the world:** say
  how its viewpoint and perspective follow from it, and when a room may
  break them.
* **It leaves room for the characters and the text** over it.
* **The rooms are a set:** a place's rooms look like one place, and
  passing from room to room the world holds together.

### Characters

How the characters look in the rooms, as the player sees them while
playing. Their look comes from their design (the `characters` skill); this
part says what that design becomes on the canvas.

* **Their size against the room** sets everything else: how much of a
  face can act, how much of the room shows around them. Say it as a
  relation to the room and the screen.
* **Proportions are an open question:** big heads give faces that can act
  at a few pixels; truer proportions give a quieter, more grounded look
  and faces that do less.
* **They stand out from every room,** by value, colour, outline or light,
  as the rendering and the colours set it.
* **The cast is told apart** by silhouette, size and colour, at a glance,
  side by side; one recognisable feature carries a character at this size.
* **Scaling is an open question:** characters that keep their size except
  at special moments, or that shrink as they walk away all the time. Say
  which, and what is kept when a character is small.

### Items

How the items look, both as icons in the inventory and as things in the
rooms (the `items` skill has what each item is).

* **An icon is read at a glance:** it shows the item in its most
  recognisable form, from its most telling side, so that the player knows
  what it is without its name.
* **The icons are a set:** one viewpoint, one rendering, one share of the
  colours, whatever they show.
* **The thing in the room and its icon are seen as one:** say how the
  player tells, the moment they pick it up, that the icon is the thing
  they saw.
* **An item that changes** (a form of another, in the `items` skill) still
  reads as related to what it was, and as different.

### Special screens

How the screens other than rooms look: close-ups of something seen up
close, maps, title cards, and any other screen the game shows outside its
rooms.

* **Each kind has a job:** a close-up shows what a room can't (something
  to read, handle or look at closely); a map shows the world as a whole; a
  title card marks a turn of the story. Say what each kind the game has
  must achieve.
* **Their relation to the rooms is an open question:** the same style at
  a larger scale, or a richer one of their own; a special screen that
  looks like another game breaks the world.
* **A close-up is still played:** what can be used in it reads as clearly
  as in a room.
* **Their mood follows the game's tone,** as the visual direction sets it.

## Checking it

Before the director accepts it, read the direction as whoever will draw the
game, and check:

* Can every part be drawn from it without asking: is each choice named,
  not qualified?
* Does it say anything the visual direction already says, or contradict
  it?
* Does it name any particular room, character, item or moment?
* Does any choice ask for more than the canvas gives (colours, size,
  smoothing)?
* Does each open question have the director's answer?
* Do the rendering, the colours and the characters' part, read together,
  say how a character stays seen in every room?

## In the Studio

* The direction is `in_game.pictures` in the project's `visuals.json`.
* After changing it, check the project (see the Studio's guide).
* The director sees it in the Studio's app, under Visuals, In-game.
