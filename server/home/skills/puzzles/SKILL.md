---
name: puzzles
description: Use when designing or changing a Maniac Machines game's puzzles with the director (the user): how each chapter is played from its start to its goal, what each puzzle needs and what it makes so or no longer so (items, places, characters, facts, verbs), where in the rooms each is solved, what makes a puzzle fair and satisfying, and how to read the map of a game's puzzles over its story.
---

# The game's puzzles

What a chapter's puzzles hold, and in which file, is in the Studio's
`schemas/puzzles.schema.json`; what a fact holds, in
`schemas/fact.schema.json`. The director decides what the puzzles are.

What follows comes from adventure game designers, interactive fiction
authors, a game scholar and critics, on single puzzles and on a whole
game's ([references/](references/) has where each point comes from:
`good-puzzles.md` and `charting-and-composing.md`). The references are
for you: pass the knowledge on in your own words, without citing the
people or the games it comes from.

The chapters tell the story (the `story` skill); a chapter's puzzles are
how it is played, from the chapter's start to its goal. The items they
turn on are the `items` skill's; the characters and places they involve,
the `characters` and `places` skills'.

## What a puzzle is

A puzzle is an obstacle between the protagonists and what they want, got
past by working something out, not by skill or luck. It has a right
answer, one most players agree is right once they see it. It is made of
the game's own world: its things, its places and its people, behaving as
that world has shown they behave.

The designer is not the player's opponent. A player stuck because the game
didn't give them what they needed is the design failing, not the player.

A puzzle is there for the story: solving it moves the protagonists towards
their goal, tells the player something about the world or the people in
it, and leaves the player feeling clever. A puzzle that only holds the
player up is padding.

## Designing a chapter's puzzles

* **Start from the chapter.** Its synopsis says what happens and its goal
  what the protagonists set out to do (the `story` skill). The puzzles
  find how the player makes that happen; they don't change what happens.
* **Work backwards from the goal.** The chapter's goal is a puzzle: ask
  what stands in its way, and what the player needs to get past it. Each
  of those needs is either so when the chapter starts, or what another
  puzzle gives; ask the same of that puzzle, and so on back to the start.
* **Walk it through first.** Before designing any puzzle in detail, tell
  the chapter as the player will play it, in the story's terms, leaving a
  gap wherever a puzzle will go: the gaps are what the puzzles must fill.
  Retell each way through it as a story; a way that doesn't make sense as
  a story has a hole.
* **Design more than the chapter needs, then cut.** Weigh each puzzle:
  essential, simpler than it could be, or nice to have; what isn't
  essential goes first when the chapter is too long or too crowded.
* **Bring in what a puzzle needs.** A puzzle may need an item, a
  character, a place or a fact the project doesn't have yet: make it in the
  same change, with nothing but its name, and work it out with the
  director afterwards (the `items`, `characters` and `places` skills; facts
  below).
* **Where to begin is open.** Designers have started from the plot, from
  each character's want, from the world, from the places, from an image;
  and have started from the end of the whole game or from the end of each
  chain of puzzles. Begin from what the director has.

## The shape of a chapter

* **Widening and narrowing.** A solved puzzle opens a few new ones, two or
  three, which later meet again; a chapter is a run of these, closing on
  its goal, the one puzzle everything leads to.
* **Choice, within reason.** Puzzles the player can work on in any order
  keep them moving: stuck on one, they turn to another. A chain of puzzles
  that must be solved one after the other, each closed off until the last
  is done, shuts the player in. Too many open at once is as bad: the
  player no longer knows where to look. How open a chapter should be is
  where designers differ; work it out with the director, chapter by
  chapter.
* **An easy way in.** A chapter, and the game above all, opens with
  something easy and contained, before it opens up. Its hardest puzzle is
  never its first.
* **The world opens gradually.** Places, people and things become
  available as the chapters go, each when the story brings it; what is
  available long before anything needs it is clutter the player carries.
* **Parallel lines of similar weight,** joined only where the design means
  them to be, so that no line is a dead weight and no shortcut crosses
  them by accident.
* **A chapter ends narrowed.** Everything it opened leads to its goal,
  the one way on into the next chapter. Its end is where the player gets a
  sense of having finished something, and the natural point to take away
  what the next chapter has no use for (items held, places open,
  characters there), so that it opens on what it needs.
* **Threads across chapters,** on purpose: something found, learned or set
  up in one chapter can be needed chapters later, so that it pays off long
  after it was met. Design each chapter on its own, then look at the whole
  game to see the threads that cross them.
* **Optional puzzles** are the ones the chapter's goal doesn't need. They
  reward the curious; they never hold what a later puzzle needs, unless
  that later puzzle is optional too.
* **More than one way.** Two puzzles that give the same thing are two ways
  to it: the player needs only one. Designers differ on how many to offer:
  sparingly, to ease a hard stretch, as many as possible, or none.

## A good puzzle

### Fair

* **The problem before its answer.** The player meets the obstacle before
  the solution's pieces, or at least knows what they are after; a solution
  found before its problem is solved by accident.
* **Everything it needs is in the game,** or in what anyone knows of the
  everyday world: no puns, idioms or knowledge that belongs to one culture,
  unless the game has taught it.
* **The player knows what the protagonists know.** A puzzle never asks the
  player to act on what the protagonists couldn't know, and never stops
  the protagonists from doing what the player rightly knows they could:
  what is learned is a fact of the kind knowledge, which the puzzle needs.
* **Clues that can be found, kept and checked again:** specific, near
  enough to the puzzle to be remembered, and still there to look at when
  the player comes back.
* **No reading the designer's mind.** If the link between the obstacle and
  the solution lives only in the designer's head, it is not a puzzle. A
  careful player can solve it at the first attempt, without needing to
  have failed or died before.
* **It makes sense afterwards,** by the logic of the world and in the
  tone of the game, and the game shows why it worked. A solution right only
  because the game says so teaches the player nothing to use next time.

### Satisfying

* **The moment of insight** comes from what the player already knows,
  seen anew: something that seemed irrelevant turns out to matter, two
  unrelated things turn out to be alike, or pieces put together make
  something new. If none of these leads to the answer, the answer is a
  guess.
* **"Of course!",** not "I'd never have got that": the solution is
  surprising, then obvious.
* **A good toy first.** What the puzzle is made of answers what the player
  tries, so each failed attempt teaches something.
* **Several ideas, not one long action.** A puzzle that takes thinking is
  better than one that takes many steps without any.
* **Thinking like the protagonists.** The best puzzles are solved by
  seeing the world as the protagonists do: the solution is what this
  character would do.
* **In the game's tone.** A comedy's jokes belong in its puzzles; an
  absurd solution that fits a comedy breaks a serious story.
* **At a turning point,** the strongest puzzle is part of the story's
  turn, not a pause before it.

### Kinds

Puzzles turn on different actions: going somewhere, or finding the way;
doing the right thing to the right thing; using one thing on another or
on someone; giving; arranging; getting the timing right; language, codes
and riddles; people, persuaded or tricked, who ask more than a fetched
object. Puzzles that share one rule of the world let the player learn the
rule and use it. Some designers count looking for things a kind of its
own; others say it isn't a puzzle at all.

### What fails, and why

Each of these makes the player try everything, or guess what the designer
meant, so that getting through brings no satisfaction:

* the link from cause to effect that only the designer sees, or set far
  from each other;
* things that must be combined with nothing to suggest it;
* the right idea refused for want of the right word or action;
* what is needed hidden where no reasonable search would find it;
* clutter that misleads, and refusals contrived to force one solution;
* a death or a closed way the player had no warning of; a game that can
  no longer be finished, without saying so;
* luck, and timing that leaves no room to think;
* mazes, and steps that add length and nothing else;
* a tool that solves everything;
* a puzzle foreign to the world, there only to be a puzzle.

### Difficulty

* **Hard is not unfair.** A puzzle can be hard and fair; one is unfair when
  it withholds what the player needs.
* **Mix them.** Easy puzzles among hard ones, an easier stretch after a
  hard one, and a steady reward for progress: a new place, a new person, a
  turn in the story.
* **Designers misjudge their own puzzles,** always as easier than they are.
* **Being stuck** is part of the pleasure to some designers and the thing
  to avoid to others; boredom, all agree, is worse.
* To make a stretch harder, split what it needs or add what must come
  first; to make it easier, give another way through, or something else
  to do meanwhile.

## Several protagonists

* **One goal, different reasons:** each protagonist wants something of
  their own that leads to the same place.
* **Puzzles that need them together,** each bringing what only they have,
  tie their lines into one story.
* **What only one can do** has a reason in who they are.
* **Somewhere else to go:** with several protagonists, a player stuck with
  one can turn to another.

## Writing a puzzle down

Each puzzle in a chapter's chart has a name and an id, and:

* **Obstacle:** what the player runs into, and why it holds them back, as
  the player meets it.
* **Solution:** what the player does to get past it, step by step, as the
  player would do it.
* **Clues:** every way the player can learn what the solution needs: what
  they see, hear, read and are told, and where. A clue the player can miss
  for good is not a clue.
* **Motivation:** why the player wants it done, from the story: what makes
  it matter to them and to the protagonists. Where the player wouldn't care
  of their own accord, give them a reason to.
* **Outcome:** what solving it changes in the story: what happens, what the
  protagonists learn, how the people involved are changed.
* **Needs, gives, takes:** what must be so for the player to solve it, what
  solving it makes so, and what it makes no longer so (below).
* **Where:** once the room it happens in is laid out (the `rooms` skill),
  where the player solves it: the spot they click, the verb the solution's
  last step uses on it (one of the game's verbs, the `verbs` skill's) and,
  when that verb takes an item, the item, one of those it needs. It is the solution, said as the player says it to
  the game; when no spot of the room fits the solution, the room's layout
  is missing one.

## What is so

A chapter's puzzles are tied together by what is so: an item held, a
place open, a character there, a fact true, a verb the player has. Each
puzzle needs some of it, makes some of it so, and makes some no longer so;
a puzzle comes after whatever makes so what it needs. Nothing is so that
nothing made so: what is so when the game begins is the verbs the player
has from the start and what the first chapter's start gives.

* **The chapter's start** is what the story changes before any of its
  puzzles: for the first chapter, how the game begins; for the others, what
  the turn between chapters opens and closes. It can also say which room the
  protagonists are in when the chapter begins: then a place a puzzle needs
  must not only be open, but reachable from there, through the rooms'
  exits into places that are open (the `rooms` skill), and so must the room
  a puzzle is solved in.
* **The goal** is the puzzle that completes the chapter: solving it ends
  the chapter, whatever else is unsolved, and the next chapter begins from
  how things stand.
* **Items, places, characters** are what can be held, gone to and met.
  What a puzzle happens in, who it involves and what it is solved with are
  what it needs; what it hands over, opens or brings in, what it gives;
  what it uses up, gives away, closes or sends off, what it takes.
* **Verbs** are what the player can do (the `verbs` skill). The player
  has a verb from the start, unless it comes later: then a chapter's start
  or a puzzle gives it, and either can take any verb away. A puzzle needs
  the verb it is solved with without saying so; it needs another verb only
  where its solution uses that one too.
* **Facts** are everything else that is so (below).

## Facts

A fact is what a lock that isn't an object rests on: something that is so
in the story without being held, gone to or met. Each has a name, says in
a sentence what is true once it is, and has a kind:

* *knowledge*: what the protagonists have learned;
* *mind*: what a character believes, has agreed to or feels, about that
  character;
* *state*: how a place, or a thing that stays where it is, stands, about
  that place or thing;
* *event*: something that has happened.

Knowledge and events, once so, stay so: nothing takes them.

### Making good facts

* **A truth of the story, never bookkeeping.** A fact says what is true in
  the world or in someone's head, in the story's terms. "A puzzle is
  solved" or "a chapter is over" is not a fact: it hides the reason one
  puzzle waits on another. Ask what the first puzzle changes that the
  second depends on, and say that; if nothing, the second has no reason
  to wait, and shouldn't.
* **Item, place, character or fact.** What can be held is an item, where
  the protagonists can go is a place, and whether someone is there to meet
  is a character's being there. A fact is everything else: what someone
  knows, thinks, feels or has agreed to; how something that stays put
  stands; what has happened.
* **Its sentence** says what holds from then on, plainly, so that anyone
  reading it knows whether it is so; its name labels it in a few words.
* **Its kind, and what it is about.** A mind is about the character whose
  mind it is; a state, about the place or thing that stands so; knowledge
  and events may be about something, or not. What it is about is where the
  director finds it, beside that character, place or item.
* **One truth each.** A fact that says two things can't be needed for one
  of them; split it when puzzles depend on its parts separately, and not
  otherwise.
* **What lasts, and what doesn't.** What is learned can't be unlearned and
  what has happened can't unhappen; when the story needs something to stop
  being so, it is a mind or a state, which a puzzle can take.
* **Facts outlast chapters.** A fact is so until something takes it, from
  chapter to chapter; any chapter's puzzles may need it.
* **Knowledge keeps the player fair.** Wherever a solution relies on what
  the protagonists must have learned, the puzzle needs that knowledge: it
  is what keeps the player from acting on what the protagonists couldn't
  know.

## Checking it

* **Check the project after each change** (see the Studio's guide). The
  check plays every chapter in every order its puzzles can be solved in,
  each from every way the chapter before can end: it reports a puzzle that
  can never be solved, a goal out of reach, an order of play that leaves
  the goal out of reach for good, named by the puzzles solved to get there,
  a place open but cut off, where the chapter names the room it begins
  in, and a puzzle whose room can't be reached while what it needs is so.
  Fix the design, not the check: give what is missing, keep what is
  taken until nothing still needs it, or give the rooms a way through.
* **Read the map** (`./maniac puzzles --help` says what it holds) before
  changing a chapter's puzzles and after. It says, for every puzzle,
  whether it is solved on every way through its chapter or only on some;
  for everything a chapter refers to, whether it is so when the chapter
  starts and ends, and what makes it so, needs it and takes it; and for
  every room, whether the player can reach it when the chapter starts and
  ends. Look for:
  * a puzzle meant to be essential that is solved on some ways only;
  * something needed in a later chapter that is so at the end of this one
    on some ways only;
  * something so from long before anything needs it;
  * a chapter where nearly every puzzle comes after the one before: a
    line, not a chapter to explore.

## In the Studio

* Each chapter's puzzles are a file of the project's, named after the
  chapter's id; each fact is a file of its own (see the schemas). Puzzles
  name what they need, give and take by its id, and where they are solved
  by the room's and the spot's.
* After changing them, check the project (see the Studio's guide).
* The director sees, in the Studio's app and as they change, each
  chapter's chart and the whole game's, what each chapter begins with,
  changes and hands on, what the player has over the whole game, and
  where the player can go.
