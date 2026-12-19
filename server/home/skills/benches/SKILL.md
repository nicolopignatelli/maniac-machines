---
name: benches
description: Use when implementing any aspect of a Maniac Machines game (its interface, a character, a room, music...) in a bench, or changing one: what a bench is for, keeping what the game will source apart from what only the bench needs, choosing and naming the states it captures, keeping its runs reproducible, and taking it to the director until they approve it.
---

# Benches

What a bench holds, how it runs and what each aspect's capture commands
keep are the Studio's: `./maniac bench --help`. What a bench's code may use
is `./maniac sdk`. How an aspect is implemented is its own skill's (the
`interface` skill for the interface); this skill is what is true of every
bench, whatever its aspect.

What follows comes from teams that build and review user interface
components in isolation, and from game developers' test levels, viewers and
screenshot tests ([references/components-in-isolation.md](references/components-in-isolation.md),
[references/test-scenes-in-games.md](references/test-scenes-in-games.md)).
The references are for you: pass the knowledge on in your own words,
without citing the people, tools or games it comes from.

## What a bench is for

A bench implements one aspect of the game and shows it alone, so the
director can judge it before the rest of the game exists.

* **The real thing, seen alone.** What a bench implements is what the game
  will run: when the game is put together, it sources each bench's
  implementation as it is. A bench is never a sketch or a copy made to look
  right; approving it approves what ships.
* **Every state, on demand.** Alone, the aspect can be driven into every
  state it can be in, including those that are slow or rare to reach in the
  whole game, and shown in each.
* **The engine shows it.** A bench's captures are what the engine drew and
  reported, run after run the same: they always match the code, and they
  are what the director judges, not a description of it.
* **Judged in its own terms.** Each aspect has captures made for judging
  it; a bench shows the moments its aspect is judged by, and nothing it
  doesn't need.

## What the game sources, and what only the bench needs

A bench holds two things, and they must never mix.

* **The implementation:** what the game will source. Keep it in files of
  its own, free of anything about the bench: written as the game will use
  it, depending only on what the game will have.
* **The scaffolding:** what exists only to show the aspect: the room it is
  seen in, the script that drives it, the sample content it shows, stand-ins
  for the aspects it isn't about. It wraps the implementation without
  changing it.
* **Stand-ins are enough to judge, no more.** Give the aspect the context
  its judgement needs (a floor to walk on, a picture behind a line of text,
  the other aspects it meets, plainly drawn) and nothing that would be
  judged in its place. Too little context misleads as much as too much:
  what looks right on nothing may not on a room.
* **Independent.** A bench needs no other bench: what it shows of another
  aspect is a stand-in.

## Its states

The states a bench captures are what the director judges. Choosing them is
most of the craft.

* **From the direction first.** Every moment the aspect's direction names
  is a state; the aspect's own skill says which moments its aspect has.
* **Then the edges:** empty and full, shortest and longest, first and
  last, the most there can be at once; and what the player rarely sees but
  must work when they do.
* **One difference each.** A state differs from another in one thing, so
  that what changed between them is plain.
* **Real content where it matters.** Sample content shaped like the game's
  own (its longest names, its real counts) shows whether the aspect holds;
  invented content that is too kind hides what breaks.
* **As many as there are different looks, not more.** Every state costs
  the director a look, every time the bench changes: a state that shows
  nothing another doesn't is noise.
* **Named for the reader.** Each state's name is the moment it is, in the
  director's words, so they know what they are looking at before they look.
* **Reached as the player reaches it.** Drive the bench into each state
  through what the game does, not by setting the state by hand: a state
  play can't reach judges nothing.

## Reproducible runs

A capture is only worth judging if running the bench again gives the same.
The engine runs a bench frame by frame, the same every time, as long as the
bench does its part.

* **Wait for the state, not for time.** Drive each capture by waiting until
  the bench is in its state (idle, a line shown, an animation over), never
  by a fixed number of frames that happens to work.
* **Nothing left to chance.** No randomness a run can't repeat: the same
  inputs, the same order, every run.
* **Settled, unless motion is the point.** Capture a state once it has
  settled, unless the aspect's captures are of motion.
* **A changed capture is a question.** When a capture changes while
  nothing it shows was meant to change, find out why before going on.

## With the director

The director judges a bench in the Studio's app, where each aspect's
captures are shown, and where they see when a bench's captures are out of
date or its run has a problem.

1. **Make it pass your own checks first.** Run the bench, read its problem
   if it has one, and check every capture against the aspect's direction
   (its skill says what to check). Fix what fails before the director sees
   it.
2. **Show them the states,** and say what each shows and what you decided
   where the direction left something open.
3. **Change, run, show again.** Each change runs the bench again; say which
   states changed, so they look at those first.
4. **Approval is theirs.** A state is approved when the director says so;
   approving a bench approves what the game will source from it.
5. **Keep it true.** When the aspect changes later, run its bench again and
   show what changed: a bench out of date shows the director the past.
