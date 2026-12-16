---
name: items
description: Use when working out or changing a Maniac Machines game's items with the director (the user): the things the protagonists find, take, carry, give and use, what each is for in the story and in the puzzles, how it is described, and its picture.
---

# The game's items

What an item holds, and in which file, is in the Studio's
`schemas/item.schema.json`. The director decides what the items are.

What follows comes from adventure game designers, interactive fiction
authors and critics on the things a player carries
([references/items.md](references/items.md) has where each point comes
from). The references are for you: pass the knowledge on in your own
words, without citing the people or the games they come from.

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
  games make central and others avoid. What a combination does follows the
  world's logic, a little beyond the obvious, never into a chain no player
  could follow.
* **Never lost for good.** An item the player needs can't be missed
  forever, nor used up in the wrong place: it stays to be found, or comes
  back.
* **Red herrings.** Things that solve nothing are where designers
  disagree most: some keep them for a world that feels real, some allow a
  few when they plainly belong where they are, some avoid them. A thing
  that belongs to its place isn't a lie; a thing set up to mislead costs
  the player's trust. Decide with the director, and keep to it.
* **Several protagonists.** Where several protagonists carry items, giving
  items from one to another is part of the play, and each line of the
  story has its share of items, with some passing between them.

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

* Each item is a file of the project's (see the schema). The puzzles name
  the items they need, give and take by their ids, and facts can be about
  an item (the `puzzles` skill).
* Its picture is an asset of the project's: the assets skill says where
  it goes.
* After changing them, check the project (see the Studio's guide).
* The director sees them in the Studio's app, as they change.
