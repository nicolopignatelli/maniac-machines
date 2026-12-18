---
name: items
description: Use when working out or changing a Maniac Machines game's items with the director (the user): the things the protagonists find, take, carry, give and use, what each is for in the story and in the puzzles, how items change, combine and come apart, where they lie, how they are described, and their pictures.
---

# The game's items

What an item holds, and in which file, is in the Studio's
`schemas/item.schema.json`. The director decides what the items are.

What follows comes from adventure game designers, interactive fiction
authors and critics on the things a player carries
([references/items.md](references/items.md)), and from what classic
adventures do with them in play
([references/items-in-play.md](references/items-in-play.md)); each says
where every point comes from. The references are for you: pass the
knowledge on in your own words, without citing the people or the games
they come from.

An item here is a thing the protagonists can hold: find, take, carry,
give, use. How the game shows it in play is not the item's.

## What an item is for

An item earns its place by doing at least one of these:

* **It gets the protagonists past something.** It is what a puzzle needs
  in hand (the `puzzles` skill says how puzzles need, give and take
  items). Whatever it opens or solves, the two belong together: the
  player can see why this thing works there, by the logic of the world and
  the tone of the game.
* **It carries the story.** An item can hold a history: who owned it,
  where it has been, what happened to it. Passed from hand to hand, it can
  carry a mystery through the game.
* **It tells of who holds it.** What the protagonists carry, and what they
  make of it, says who they are.
* **It is part of the game's humour,** where the game has humour: an
  unlikely thing that turns out to be the answer, or a thing that seemed
  useless paying off late.

Items come from the story, not the story from the items: the plot, its
places and its people suggest what there is to find and what it is good
for.

## Working them out with the director

* **From the puzzles, and the story.** Most items are found while
  designing a chapter's puzzles: a puzzle needs something in hand, and the
  item is what fits there, in this world. A puzzle may bring an item in
  with nothing but its name; work it out with the director afterwards.
* **Each belongs somewhere, or to someone.** An item is found where such a
  thing would be, and belongs to the place or the person it comes from.
  Where it comes from is part of what it is; an item far from anything it
  could belong to shows the designer's hand.
* **The very thing, not its kind.** An item is this one, with its own
  history and marks, not any of its kind: that is what makes it
  recognisable, in words and in pictures, and what lets it carry the
  story.
* **Plan them together.** Items that work alike are planned as a family
  early, so the game treats them consistently: what can be done with one
  of a family can be done, or reasonably refused, with the others.

## The protagonists' inventory

What the protagonists hold at any point of the story follows from the
puzzles that give and take items; the puzzles' map shows it chapter by
chapter (the `puzzles` skill says how to read it). Look at it as a whole:

* **How much they carry** shapes the play: a few items keep the player's
  choices clear; many make searching the inventory part of the challenge.
  Designers range from almost nothing to a full, scrolling inventory; it
  is the director's call, made once for the game.
* **Items that have done their work.** Some designers take an item away
  once it has served, to keep the inventory clear; others value tools that
  stay useful and come back. Either way, the player is never left
  carrying something they can't tell is spent.
* **Several uses.** An item that serves more than once, and one met early
  that returns later, reward the player for keeping it. An item useful for
  everything is a problem: it solves puzzles it wasn't meant for.
* **Combining.** Items can be put together into something new, as some
  games make central and others avoid; one can be a tool that stays while
  the other is used, several can make one, and one can come apart into
  several. What a combination does follows the world's logic, a little
  beyond the obvious, never into a chain no player could follow. Using one
  item on another is a puzzle like any other, solved on the item the other
  is used on; the player may pick either first, and both work.
* **Several of a kind.** Some things come by number (coins, matches, a box
  of something) and are spent one at a time, or a few at once; a source
  can be taken from again and again, or give only a few. Held by number,
  an item is counted: puzzles give, take and need as many as they say.
* **Never lost for good.** An item the player needs can't be missed
  forever, nor used up in the wrong place: it stays to be found, or comes
  back. One taken from the protagonists by the story (stolen, confiscated,
  lost) turns up again somewhere they can find it.
* **Red herrings.** Things that solve nothing are where designers
  disagree most: some keep them for a world that feels real, some allow a
  few when they plainly belong where they are, some avoid them. A thing
  that belongs to its place isn't a lie; a thing set up to mislead costs
  the player's trust. Decide with the director, and keep to it.
* **Several protagonists.** Where several protagonists carry items, giving
  items from one to another is part of the play, and each line of the
  story has its share of items, with some passing between them. Each holds
  their own, handing it over where they meet, unless an item is held in
  common: all of them hold it at once, wherever each is, so that who
  carries it is never part of the play. Which items are held in common is
  the director's to decide, item by item; put it to them.

## Items that change

An item can change while the protagonists hold it: by what is done to it,
step by step, each step what the next one needs; by being used up, a
little or all at once; or by itself, as time passes, until it is no use
if not used in time (the `puzzles` skill says how the game makes things
happen by itself).

* **A new look, or a new name, is a new form.** When the change shows
  (the player would call it something else, or it looks otherwise), the
  changed thing is another form of the item: an item of its own, marked as
  a form of the first, which a puzzle gives as it takes the one before. The
  forms make a chain back to the first, and each is described and pictured
  as what it has become.
* **A change that doesn't show** (charged, loaded, wound) is a fact about
  the item, of the kind state, which puzzles need, give and take.
* **What it was stays readable.** Through every form, the player can tell
  it is the same thing changed, and why it changed.

## Where items are

An item is held by the protagonists, or lies somewhere in the world: at a
spot of a room's layout (the `rooms` skill), from the start, or once a
chapter's start or a puzzle puts it there.

* **Found where such a thing would be,** as above; the player picks up what
  lies where they can reach it, unless getting it is a puzzle of its own,
  solved at its spot.
* **Set down, and taken back.** An item put somewhere keeps its place, and
  can do its work there (prop something, cross something, show the way),
  before the player takes it again. The same item can lie at spots of
  several rooms, at different moments.
* **Lost, and found elsewhere.** Where the story takes things from the
  protagonists, they end up somewhere: a place the player can reach, to get
  them back.

## Describing it

The description says what the item is, what it looks like, where it
comes from and what it means to the story.

* **A reward in itself.** Every item is something the player went to some
  trouble for: its description gives back something, a detail of the
  world, a trace of its past, a hint of who held it.
* **Concrete details,** the ones that make it this item: its marks, its
  wear, what has been done to it.
* **What it is for stays implicit.** The description can show what the
  item is good for, the way the world would show it; it doesn't name the
  puzzle it solves.

## Its picture

The item's picture is artwork, the director's reference for the item:
what it is, seen, recognisable at a glance. It is not how the game shows
it in play.

* **Its concept comes from the item:** its description, its history, who
  held it. Before any picture, say in a sentence what makes this item this
  one: the picture carries that.
* **It reads as itself.** One thing, alone and whole, turned so its shape
  reads, recognisable as this very item, not any of its kind.
* **It sits among the other pictures.** The items are a set: they follow
  the visual direction alike and look like one game's; an item belonging to a
  character or a place looks like theirs.
* How it is composed, kept in the visual direction and made is the visuals
  skill's.

## In the Studio

* Each item is a file of the project's (see the schema): it can say which
  item it is a form of, whether it is held by number, and whether the
  protagonists hold it in common. The puzzles name
  the items they need, give and take by their ids, by number for those held
  by number, and where items lie at spots of the rooms, by the room and the
  spot; facts can be about an item (the `puzzles` skill). A spot of a
  room's layout says the item that lies there, and whether from the start
  (the `rooms` skill).
* The check reports an item that is a form of one there isn't, or of
  itself, and a number of an item not held by number.
* Its picture is an asset of the project's: the assets skill says where
  it goes.
* After changing them, check the project (see the Studio's guide).
* The director sees them in the Studio's app, as they change.
