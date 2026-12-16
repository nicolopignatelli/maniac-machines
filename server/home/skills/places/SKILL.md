---
name: places
description: Use when working out or changing a Maniac Machines game's places with the director (the user), at its start or at any time after: where its story happens, what each place tells, how it reads to the senses, how places sit within one another, and the pictures of a place.
---

# The game's places

What a place holds, and in which file, is in the Studio's
`schemas/place.schema.json`. The director decides what the places are.

What follows comes from game designers, a game scholar and novelists on
places that carry a story
([references/telling-places.md](references/telling-places.md) has where
each point comes from). The references are for you: pass the knowledge on
in your own words, without citing the people or the games it comes from.

A place here is where the story happens, as the story has it. How it is
played (what can be done there, which ways lead out of it) is not the
place's: the player plays places through rooms, the screens of the game
(the `rooms` skill).

## What a place is for

A place tells a story through what is in it, without anyone saying a word.
It can tell:

* what happened there;
* who lives there, or uses it, and how they live;
* what it is for;
* what may happen there next;
* how it feels to be there.

A real building is made for its use; a story's place is made for what
happens in it, and can stand for it. Feelings are bound to places: the same
events, set somewhere else, make another story. A place that tells none of
this is backdrop, and every place that is only backdrop wastes a chance to
say something about the game.

## Working them out with the director

* **Start from the story.** Which chapters happen in the place, who lives
  there or passes through, what the world around it is: its type, its
  time, its society, its rules. A place's story is known before its
  description: what happened there, and who left what behind.
* **Echo the premise.** Each place draws on the game's premise and world,
  and reminds the player of them in turn: the premise makes the events,
  and the events recall the premise.
* **Give each place an identity:** what makes it recognisably itself and
  unlike the others, said in a sentence before anything else. Its parts
  relate to one another, and each is there for a reason.
* **Work with what people already know.** A kind of place carries what
  people expect of it, from life, books and films, and a place plays on
  that expectation. A strange place keeps something familiar to read it
  by.
* **Set places against each other.** Places that differ in scale, light,
  warmth and order keep each other alive; places alike in all of them blur
  together.
* **Keep to the world's rules.** Once something is true of the world, no
  place contradicts it: a contradiction makes the player feel cheated.
* **Places within places.** A place within another is part of it: it shares
  what that place is, and adds what is its own. A place that isn't part of
  another stands on its own.
* **Open, or not, as a whole.** The puzzles open and close places, never
  part of one: if the story keeps the player out of part of a place for a
  while, that part is a place of its own, within the other. It usually is
  one in the story too, with its own identity; where it isn't, it still
  gets a name of its own, for what it is.
* **A place isn't what happens in it.** That belongs to the chapters
  (the `story` skill): a description that retells the story goes stale as
  soon as the story changes. The place holds the traces of what happened
  before, and what its people are like, not the events the story tells.

## Describing it

* **Choose, don't list.** Separate what matters from what doesn't: a place
  is told by its few significant details, not by an inventory. A single
  detail, rightly placed, can change what a whole place says.
* **Details that are concrete and significant.** A detail is concrete when
  it reaches a sense, and significant when it also carries an idea or a
  judgment. A specific detail says more than a generic one, and suggests
  more than it names.
* **Traces of what happened.** A detail can be the consequence of an
  event, and point back to it. Lay them so that they follow from one
  another, a chain of cause and effect the player can trace back; each
  meaningful on its own, and together a whole.
* **Traces of who lives there.** What its people made, changed, kept and
  left behind tells who they are and how they live, and what the society
  around them believes, without describing them.
* **Leave room.** Give cues, not conclusions: what the player puts together
  happens in their head, and they invest in it. Players will read cues
  differently; where the story needs one reading, make it unmistakable.
* **Details, not judgments.** A judgment of a place tells nothing a detail
  doesn't tell better, and turns description into commentary: give what
  the senses meet, and let the reader judge.

## To the senses

Each sense says what reaches it, concretely, in the same way as the
description: what is seen, heard, smelled, felt, and how warm or cold it
is, not adjectives about them.

* **Sight:** where light falls draws the eye, and shadow carries mood;
  colour, light and texture set how a place feels.
* **Mood** is what the senses add up to: how it feels to be there, said
  plainly. The other senses carry it; they don't name it.

## Its pictures

### The place's picture

The place's picture is the director's reference for the place: what it is,
seen, recognisable at a glance.

* **Its concept comes from the place:** its description and its senses.
  Before any picture, say in a sentence what makes this place this one:
  the picture carries that, not an inventory of its fields.
* **The angles to come at it from,** when proposing concepts: what it is
  for, at its everyday; who lives there, through their traces; what
  happened there; how it feels to be there.
* **Outside the story's time.** The picture shows the place as it is on
  any day, as neutral as possible about the story: none of the story's
  events, none of the changes they leave behind, none of the story's
  characters, and the light of an ordinary day there, not the hour of a
  chapter. The traces it shows are those of what happened before the
  story. The place at a moment of the story is a chapter's picture, not
  the place's; the same holds for the gallery.
* **It sits among the other pictures.** The place is in the game's world,
  so it follows what the world's picture establishes; a place within
  another looks part of it; the chapters' pictures set in it show this
  place.
* How it is composed, kept in the visual direction and made is the visuals
  skill's.

### The gallery

The gallery holds more pictures of the place, each showing what the main
picture can't: another part of it, a closer look at a detail that tells
its story, the place seen from what surrounds it. Each is a concept of its
own, found like the main picture's, and the same place as the main one.
A caption says what a picture shows when the picture doesn't say it
itself.

## In the Studio

* Each place is a file of the project's (see the schema). A place within
  another names it by its id; each room names the place it shows part of.
* How a place stands can change through play: each way it comes to stand
  is a fact about the place, of the kind state (the `puzzles` skill). What
  the place is stays the place's.
* Its pictures are assets of the project's: the assets skill says where
  they go.
* After changing them, check the project (see the Studio's guide).
* The director sees them in the Studio's app, as they change.
