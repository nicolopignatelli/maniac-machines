---
name: verbs
description: Use when working out or changing a Maniac Machines game's verbs with the director (the user): what the player can do to what they see and carry, how many verbs the game has and what each means, which take an item, which the player gets later in the game or loses, which belong to some of the protagonists only, and how the verbs shape its puzzles.
---

# The game's verbs

What the game's verbs hold, and in which file, is in the Studio's
`schemas/verbs.schema.json`. The director decides what the verbs are.

What follows comes from adventure game designers and a scholar of the
genre ([references/choosing-verbs.md](references/choosing-verbs.md) has
where each point comes from). The references are for you: pass the
knowledge on in your own words, without citing the people or the games it
comes from.

A game's puzzles are solved with its verbs (the `puzzles` skill), on the
spots of its rooms (the `rooms` skill).

## What a verb is

A verb is something the player can do to what they see and carry, besides
walking, which they always can. The player makes a sentence with it: the
verb and the thing it is done to, or, for a verb that takes an item, the
verb, the item they carry, a word that joins them (its preposition) and the
thing.

* **The verbs are the game's mechanics.** Listing them says what kind of
  game it is: what the player does all through it, and what they never do.
* **The verbs say who the protagonists are.** What they can do, and what
  they can't, is part of their character: a protagonist without a verb
  others would have gets past things their own way, and a verb only someone
  like them would have marks what they are.
* **A verb is a way of acting, not a thing to act on.** The items the player
  carries work much like verbs of their own: in a game with few verbs, what
  the player does is mostly which item they use on what.

## How many verbs

Over the genre's history, the sets shrank: from a dozen and more, to nine,
to a handful, to a single act of interacting, where the game works out what
the player means from what they point at. Each size gains and loses:

* **More verbs:** the harder it is to find the right one for a thing and
  the more often the player gets it wrong; choosing the verb can become a
  puzzle of its own. The world can answer the player in more ways.
* **Fewer verbs:** the player hunts less for the right verb, and the game
  makes plainer what will happen; the world can feel poorer and more
  plainly artificial, and there is less to explore and try.
* **A verb set and its puzzles go together.** With a single act, puzzles
  are about which thing to act on, not how; with several, how can be the
  puzzle. A game that cuts verbs but keeps puzzles made for many feels
  wrong: the puzzles have to be made for the verbs the game has.

Designers disagree on whether the larger sets are worth keeping: some hold
that most verbs were always one general verb in disguise, and that fewer
verbs make the player's intention clearer at no cost; others that something
was lost with them, that cutting any one leads down to a single verb, and
that a single verb turns play into trying every item on everything. Put
both to the director, with what each means for their game.

## What each verb means

* **One meaning, all through the game.** A verb means the same thing on
  every thing it is used on: its description says when it applies, and
  every puzzle holds to it. A verb that does one thing here and another
  there makes the player second-guess the game's words.
* **Verbs that overlap confuse.** Two verbs that both apply to one thing,
  each sometimes, leave the player unsure which the game wants. Either their
  meanings don't meet, or they are one verb.
* **Every verb earns its place.** Limiting what the player can try keeps
  them focused; a verb that no puzzle and no part of the story needs is one
  more thing to try on everything.
* **Verbs on characters.** What the player can do to the people they meet
  is part of what the game is: fewer verbs on characters keep the player
  focused, and each one is a way of relating to them the game can use.

## Verbs that take an item

* **One pattern for every sentence.** The verb, the item, the word joining
  them, the thing: when every verb that takes an item follows it, the player
  builds every sentence the same way.
* **The joining word** says how the item meets the thing; choose the one
  that reads naturally for what the verb does, with the director.

## Verbs over the game

A verb is the player's from the start, unless it comes later; a verb can
also be taken away. What the player can do then changes during the game,
as what they carry does.

* **A verb that comes later is something the player gains:** an ability
  learned, a power found, a way of acting the story opens. Give it where the
  story gives it, and let the puzzles after it use it.
* **A verb taken away, for a stretch or for good,** changes how the player
  acts from then on: the puzzles in that stretch are made for the verbs that
  remain.

## Verbs of their own

Where the player plays several protagonists, each can have verbs of their
own: what one can do and another can't. The game is then solved by
combining them, each taking on what only they can do, at some risk of
confusing the player about who can do what. A verb that belongs to one has
a reason in who they are (the `characters` skill); a verb that comes later
comes to the one who gets it.

## Verbs and puzzles

* **The solution makes sense of the verb.** Which verb solves a puzzle
  follows from what the solution is; the player should be able to work it
  out, not find it by trying every verb on every thing.
* **When insight fails, a puzzle turns into combinations:** every verb on
  every thing, every item with every other. That takes the pleasure out of
  working it out. Where the verb is part of the puzzle, the clues point to
  it as much as to the thing; otherwise the puzzle is guessing the word the
  game wants.
* **Reward what the player means.** The player shouldn't have to guess the
  game's word for an act: the verb a solution uses is the one the player,
  having understood the puzzle, would reach for.

## Working it out with the director

1. **Read what the game is:** its core, its story, its protagonists, and its
   puzzles so far. The verbs follow from what the player does in this game
   and from who they are.
2. **Offer sets that differ widely,** from few to many, each with what it
   gains and loses for this game, and each verb tied to what the
   protagonists do and are. Don't settle on the first.
3. **Write what each verb is for,** as the meaning every puzzle will hold to,
   and, for each that takes an item, the word that joins the item to the
   thing.
4. **Decide which come later, or go,** and where the story gives or takes
   them.
5. **Place the puzzles:** each says the verb it is solved with (the
   `puzzles` skill).

## Checking it

* **Check the project after each change** (see the Studio's guide). It
  reports a puzzle solved with a verb the game doesn't have, an item with a
  verb that takes none, a verb that takes an item with none, a verb named
  for a character who isn't one of the protagonists, and a puzzle whose verb
  the player doesn't have yet when it could otherwise be solved.
* **Look at the verbs over the whole game and chapter by chapter,** as the
  director sees them in the app: a verb no puzzle uses; a game, or a
  chapter, whose puzzles are nearly all solved with one verb; a verb that
  comes later and is never needed after it comes.

## In the Studio

* The game's verbs are one file of the project's, in the order the game
  shows them (see the schema): a verb some of the protagonists have from
  the start names them. Puzzles name the verb they are solved with, and
  chapter starts and puzzles name the verbs they give and take, by id; with
  several protagonists, a puzzle gives a verb to the one who solves it.
* After changing them, check the project (see the Studio's guide).
* The director sees, in the Studio's app and as they change, the game's
  verbs and how much each chapter's puzzles use them, each chapter's
  puzzles by verb, and, among what the player has, when they have each verb.
