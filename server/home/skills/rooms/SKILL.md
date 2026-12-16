---
name: rooms
description: Use when laying out or changing a Maniac Machines game's rooms with the director (the user): the screens the player sees and walks around in, which place each shows part of, the ways between them, how the game's world opens as the story goes, a room's layout (its floor and what the player clicks, before any art), and a room's picture.
---

# The game's rooms

What a room holds, and in which file, is in the Studio's
`schemas/room.schema.json`; where a chapter begins, in
`schemas/puzzles.schema.json`. The director decides what the rooms are.

What follows comes from adventure game designers, interactive fiction
authors, a game scholar and critics on rooms and the geography they make
([references/rooms-and-geography.md](references/rooms-and-geography.md)),
and from designers, background artists and engine programmers on laying
out a single room for play
([references/laying-out-rooms.md](references/laying-out-rooms.md)); each
says where every point comes from. The references are for you: pass the
knowledge on in your own words, without citing the people or the games it
comes from.

A room is a screen of the game: what the player sees and walks around in.
It is gameplay, not story: each room shows part of one of the story's
places (the `places` skill), the most specific one it shows, and a place
can be played through several rooms, or through none of its own when it
only holds others. The puzzles open and close places (the `puzzles`
skill); the rooms say how the player gets from one to another.

## What a room is for

Every room earns its place by doing at least one of these, the first the
strongest:

* **a puzzle** is worked on there, or something there is needed for one;
* **a character** that matters is found there;
* **the story** moves there: something happens, or is learned;
* **the world** is shown there: a view that tells the player where they
  are and how the world fits together.

A room that does several of these is worth more than several rooms doing
one each. A room only walked through costs the player time and gives
nothing back. Design more rooms than the game needs, then cut, while
cutting is cheap; keep a list of what was cut, for a room may find its
use later. A room cut can often live on in another: a change in a room
that stays, a view of it from elsewhere, a door that stays shut. Designers
differ on rooms kept only for their mood: some keep a few, others cut
them; players notice either way.

## Laying out the geography

* **Rooms and puzzles shape each other.** A room can suggest a puzzle, and
  a puzzle can call for a room. Work out the rooms alongside each
  chapter's puzzles, not after them, and not long before: a world laid out
  with no puzzles in it is a world with nothing to do.
* **List them, then link them.** A list of rooms says what there is; the
  ways between them show where rooms bunch up and where every way runs
  through one room. Read the map for both.
* **The world opens as the story goes,** layer by layer from where the
  game begins, as the puzzles open places. Each chapter opens wide, then
  narrows to its goal; the narrow points are where the player moves on, and
  everything they need there is at hand.
* **How much at once.** A handful of new rooms opening together is a
  pleasure to explore; too many, and the player forgets what they were
  after. Designers differ on how open a game should be: wide hubs joined
  by narrow stretches, a middle way, or a firm limit on how many new rooms
  open at a time. Work it out with the director.
* **A gate that makes sense.** What keeps the player out of a place, and
  what lets them in, belongs to the story and the world. A place shut for
  no reason the player can see is a cage; a shut place the player can see
  into, and has a reason to want, is a goal.
* **Edges with a reason.** Where the world stops, the player can see why:
  a way that leads nowhere they can go, for a reason the world gives.

## Moving around

* **Never the same trip twice for nothing.** A walk the player has made
  and has nothing new to do at shouldn't be asked of them again.
* **Loops and shortcuts** keep the player from going back and forth along
  one line; a way that opens once an area is done is a reward.
* **Travel that belongs to the world.** A way of getting quickly across
  the map can come with the story, once the player knows the world.
  Designers disagree on travel that doesn't: some refuse any jump outside
  the fiction, for it breaks the player's picture of the world; others
  welcome it.
* **The player always knows where they are:** each room recognisable as
  itself, things seen in more than one room, areas with an identity, and
  the way back to the main paths plain.
* **Ways that agree.** Each way out is on a side of the room, as the
  player sees it: left or right, back (into the picture) or front (toward
  the player), between them (back-left, back-right, front-left,
  front-right), up or down, or travel, for a ride rather than a walk. A
  way out on one side comes back in on the opposite side of the room it
  leads to: where the player left, they come back in. A way that goes one way only has a reason the
  player can see, and says so.
* **Mazes** are cheap to make and costly to play; most designers avoid
  them.

## One place, several rooms

A place in the story can take several rooms: its outside and its inside,
a long space shown in parts, a corner seen close. Split a place into
rooms only where the parts differ: two rooms that look and do alike waste
both. Where the story needs part of a place shut for a while, that part is
a place of its own, within the other (the `places` skill), with its own
rooms.

## Rooms that change

A room can be met again at other moments of the story: after an event, at
another hour, in another state. Before adding a room, ask whether an
existing one, changed, will do: within a room, its spots change by their
states and its floor by the shapes the game closes and opens. A room as it
was at another time, seen in a flashback, is a room of its own. A room keeps what the player did there;
coming back, the player finds it changed by what has happened since, and
by the people who have moved on. How a place stands, and how it changes
through play, is a fact about the place (the `puzzles` skill).

## Beginnings and endings

* **The first rooms are few and simple.** The game begins in a small
  space, a handful of rooms, where the player learns how things work, with
  a clear goal and a first step toward it, before the world opens.
* **When the world opens wide,** remind the player what they are after,
  and give them a reason to want each closed way opened.
* **A chapter's end** gathers the player in one place, at its goal: what
  lies past the last closed way repays the effort.

## Describing a room

The description says what the screen shows and what the player can do
there: what is in it, which ways lead out and through what, and which of
the purposes above it serves. A room tells its own story through what is
in it, the way its place does (the `places` skill), but only what the
player needs to read in play has to be found there. Things that belong to
the room and do nothing are fair; things that look useful and aren't
mislead the player, and cost their trust.

## Laying out a room

A room's layout is its geometry before any art: how wide it is, the floor
characters walk on and how big they are on it, the scenery they walk
behind, the spots the player clicks, and named points. The game's
background is drawn to it, and the room can be walked and tried while it
is still only a layout, when changing it costs little. Lay out a room once
what it is for and its ways out are known, alongside the puzzles worked on
there.

### What a layout aims for

* **The background is part of play.** It is where the ways out are, where
  the items lie and where characters walk: the player must be able to
  tell, at a glance, where they can go and what they can use.
* **What is played sits where the eye goes.** The spots the player uses go
  toward the middle of the screen, apart from one another and away from
  its edges; what isn't played goes toward the edges, framing the scene,
  giving it texture without catching the eye. The strongest light and
  contrast belong where the play is, not in a corner: a confusing
  background makes puzzles nobody meant.
* **Ways out read as ways out.** The player sees where each one is, and
  what it leads to: by light, by a shape they know, by a path toward it.
  Nothing in front hides a way in or out. Unclear exits are among the
  first causes of frustration.
* **How much a room holds** is where designers differ. Some fill rooms
  with detail, since a sparse room gives its solution away and detail
  rewards looking; others keep what isn't played at the edges and the
  playable part neat and clear. Either way, something that looks as if it
  matters and doesn't misleads the player. Work it out with the director.
* **The angle** is another: some keep playable rooms within a narrow range
  of angles, plain to read, and leave dramatic views to rooms that are
  only looked at; others avoid flat, symmetrical views and seek dramatic
  ones. Work it out with the director, room by room.
* **Depth and size.** Characters are drawn smaller toward the back of the
  floor and full size at the front, or at one size throughout. Designers
  differ here too: some keep most characters full size and grow or shrink
  them only where it matters (walking off into the distance), others scale
  them across every floor, and others keep floors shallow to need no
  scaling at all. Whatever is chosen, a character's size has to look right
  against the room they stand in.
* **Width.** A room one screen wide shows everything at once; a wider one
  scrolls as the player walks, and suits a long space seen as one. A
  stretch the player only crosses can be part of a wider room rather than
  a room of its own, and a wide room can be split into rooms of a screen
  each where play is better for it.

### Laying it out

1. **Start from its spots:** the ways out, each on the side its exit
   names; the fixtures its puzzles use; the items lying there, from the
   start or once put there (an item can lie at spots of several rooms, at
   different moments). Each spot's area is where the pointer finds it:
   where something is made of parts with empty space between them, the
   parts are spots of their own, so that the empty space does nothing.
2. **Rough it several ways** before settling: layouts that differ widely,
   judged against the puzzles worked on there and the purposes the room
   serves. Don't get attached to the first.
3. **The floor:** shapes of four corners where characters can walk. The
   engine joins two shapes only where a side of each lies on the same
   level or upright line and the two share a stretch of it: shapes that
   meet on a slant, at a corner, or that only overlap, aren't joined. Every
   way out is reached over the floor.
4. **Where the player stands:** each spot the player uses has a stand point
   on the floor, near enough to reach it, with the way they face to use
   it.
5. **How big characters are** on each floor shape, from the back to the
   front.
6. **Layers** only where a character can really be behind the scenery,
   judged from the floor and the characters' height; each over the floor
   shapes a character stands on to be behind it. A character on a floor
   shape is drawn behind every layer over it, and a room has a limit on
   how many different sets of layers its floor shapes can have.
7. **What changes in it:** the states of spots that change how they look,
   and floor shapes closed when the game begins, which the game opens
   where a way through opens. Closing a floor shape doesn't move whoever stands on
   it, so the game moves them off it first; a shape's being closed can
   keep out only the player's character.
8. **Named points:** where the player arrives through each way in, where
   characters stand (the chapters' starts and the puzzles place them there,
   the `puzzles` skill), where the game walks characters to.
9. **Look at it:** draw it after every change (see In the Studio below),
   and read the drawing for what is played, where the eye goes and how
   the player gets around.

### Close-ups

A close-up is a room with no floor: a thing seen up close, a page, a map,
a view through something. Its spots are clicked where they are, with
nobody walking. Close-ups count apart from the rooms the player walks
around in; they suit what has to be seen in detail or read.

## Its picture

The room's picture is artwork, the director's reference for the room:
the screen as the player will see it, recognisable at a glance. It is not
the game's background.

* **Its concept comes from the room:** what it is for, what is in it,
  which ways lead out, and the place it shows part of. The ways out are in
  the picture, where the player can see them.
* **Outside the story's time.** As its place's picture does, it shows the
  room as it is on any day, as neutral as possible about the story: none
  of the story's events, none of the changes they leave in the room (its
  spots in their first state, its floor as it is when the game begins),
  none of the story's characters, and the light of an ordinary day there,
  not the hour of a chapter. The room at a moment of the story is a
  chapter's picture, not the room's.
* **It sits among the other pictures.** The room is part of its place and
  follows the place's picture; rooms side by side look like one world.
* **Its shape is the room's.** It shows the room whole, as wide as its
  layout's screens (a room of one screen, the screen's shape; a room of
  one and a half, half as wide again), so that what is in it stands where
  the layout has it. Its brief places each thing by where the layout puts
  it: how far across the room, and how high.
* **Laid over the layout.** Once it is made, and before the director sees
  it, scale it to the layout's drawing (`./maniac layout ROOM`) and look at
  the two blended into one: each way out and each spot where the picture
  shows it, the floor where the picture's ground is, nothing in front of a
  way out. Where they disagree, make the picture again, or change the
  layout with the director. Show the director the drawing, the picture and
  the two laid over each other.
* How it is composed, kept in the visual direction and made is the visuals
  skill's.

## In the Studio

* Each room is a file of the project's (see the schema): it names the
  place it shows part of and the rooms its ways lead to, by their ids,
  each way on its side. The check reports ways that don't agree; the
  Studio lays the rooms out as a map from their sides.
* A chapter's start can name the room the protagonists are in when it
  begins (the `puzzles` skill). From then on, a place a puzzle needs must be
  reachable: one of its rooms, or of a place within it, reached through
  ways into rooms whose place is open. The check reports a place open but
  cut off, and `./maniac puzzles --help` says how the map tells which
  rooms the player can reach when each chapter begins, during it, and
  when it ends.
* Its layout is part of its file, every position a proportion of the
  room. The check reports what leaves a room broken: a floor in pieces or
  a shape that crosses itself, a point or a stand point off the floor, a
  way out with no spot, more sets of layers than the engine can hide
  characters behind. `./maniac layout ROOM`
  draws the layout as a picture: look at it after every change, for
  positions written without seeing them go wrong.
* Once a room is laid out, each puzzle solved at one of its spots names
  it, puzzles put items at its spots, and chapters' starts and puzzles
  place characters at its points (the `puzzles` skill): the check reports
  a spot or a point there isn't, a spot that is scenery, and a room the
  player can't reach while a puzzle can otherwise be solved there.
* Its picture is an asset of the project's: the assets skill says where it
  goes.
* After changing them, check the project (see the Studio's guide).
* The director sees the rooms in the Studio's app, the ways between them,
  and where the player can go at each moment of the story, in the whole
  game and in each chapter, and each room's layout, as they change.
