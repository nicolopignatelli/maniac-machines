---
name: rooms
description: Use when laying out or changing a Maniac Machines game's rooms with the director (the user): the screens the player sees and walks around in, which place each shows part of, the ways between them, how the game's world opens as the story goes, and a room's picture.
---

# The game's rooms

What a room holds, and in which file, is in the Studio's
`schemas/room.schema.json`; where a chapter begins, in
`schemas/puzzles.schema.json`. The director decides what the rooms are.

What follows comes from adventure game designers, interactive fiction
authors, a game scholar and critics on rooms and the geography they make
([references/rooms-and-geography.md](references/rooms-and-geography.md)
has where each point comes from). The references are for you: pass the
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
* **Ways that agree.** Each way out is on a side of the room: left or
  right, back (away from the player) or front (toward them), up or down,
  or travel, for a ride rather than a walk. A way out on one side comes
  back in on the opposite side of the room it leads to: where the player
  left, they come back in. A way that goes one way only has a reason the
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
existing one, changed, will do. A room keeps what the player did there;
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

## Its picture

The room's picture is artwork, the director's reference for the room:
the screen as the player will see it, recognisable at a glance. It is not
the game's background.

* **Its concept comes from the room:** what it is for, what is in it,
  which ways lead out, and the place it shows part of. The ways out are in
  the picture, where the player can see them.
* **It sits among the other pictures.** The room is part of its place and
  follows the place's picture; rooms side by side look like one world.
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
* Its picture is an asset of the project's: the assets skill says where it
  goes.
* After changing them, check the project (see the Studio's guide).
* The director sees the rooms in the Studio's app, the ways between them,
  and where the player can go at each moment of the story, in the whole
  game and in each chapter, as they change.
