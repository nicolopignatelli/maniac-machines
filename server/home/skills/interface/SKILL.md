---
name: interface
description: Use when implementing a Maniac Machines game's interface, or changing how it is implemented: turning the interface's direction into the running interface in the project's interface bench (benches/interface), what it exports for the game, which of its states to capture, and checking each capture against the direction until the director approves it.
---

# Implementing the interface

The interface is implemented in the project's interface bench: a bench
(the `benches` skill says what a bench is and how one is made) whose
aspect is the interface. What the interface must be and how it must look
is its direction (the `art-direction-interface` skill, and the project's
`visuals.json`): this skill turns that direction into the interface the
game runs, and never decides what the direction already did. Where the
direction leaves something open, decide it in its spirit and say so to the
director with the captures.

What the engine gives an interface, and how a game's interface meets it, is
the Studio's: `./maniac sdk maniac.sch` (the interface's machinery and the
scripts of a presentation, `room Ui`), `./maniac sdk default.sch` and
`./maniac sdk default` (the engine's default presentation and its
presets), `./maniac sdk` for the rest, and `./maniac bench --help` for the
bench and its capture command.

## What the interface is, in the engine

Every interface splits in two. The machinery is the engine's and the same
in every game: it turns clicks into sentences, runs them, keeps track of
what is under the pointer, of the protagonists' items and of the lines a
conversation offers. The presentation is the game's: everything the player
sees of it, and where. A presentation is a room of scripts the machinery
calls when something changes; what it shows, it shows as verb slots
(words or pictures placed on the screen) and the cursor, in the game's
lettering and palette.

* **The default presentation, or your own.** The engine's default
  presentation, configured with its presets, gives the usual sentence line,
  verb buttons, item slots and conversation lines. When the direction asks
  for anything it can't do, write the game's own presentation: it can do
  whatever the screen can show, and the default one is only where to start
  reading.
* **The direction's decisions become code, one by one.** How the screen is
  shared, how verbs are offered, how items are shown, where the sentence
  goes, how choices are listed, and the look: each is a part of the
  presentation, placed and coloured as the direction says, in states the
  direction names.
* **Gaps.** When something the direction asks can't be built with what
  `./maniac sdk` lists, don't work around it: say what is missing, so the
  Studio can grow it.

## What the bench exports

The interface the game will source is the presentation, the lettering, the
interface's pictures (cursors, anything drawn for it) and the declarations
they need; the room it is seen over, and the items and lines it shows, are
the bench's alone (the `benches` skill says how to keep the two apart).
The interface's colours are the palette entries every room keeps for it
(the pictures' direction says how many): declare them once, with what the
game will source.

## Its states

The interface is judged in its states: what the player sees at each
moment it can be in. Capture each with a name the director reads as the
moment it is.

* **Every moment the direction names:** playing, pointing at something,
  a sentence waiting for its second thing, a conversation, a scene, and any
  other the direction speaks of (a close-up, a switch between protagonists).
* **Every look of each element:** a verb as it is, pointed at, proposed,
  dimmed; an item slot empty, full, pointed at; the inventory scrolled;
  a conversation choice offered, pointed at, already said.
* **The extremes:** the longest sentence the game can make, the longest
  names, the most items carried at once, the most choices offered, the
  longest line. An interface that holds at its extremes holds everywhere.
* **Only real states.** Drive the bench into each state as the player
  would; a state set up by hand that play can't reach judges nothing.

## Checking a capture

Look at each capture as the player will see it, and against the direction:

* Does every element sit where the direction puts it, in its colours,
  with its weight against the room?
* Can every word be read at this size, over every background it falls on?
* Does anything overlap, run off the screen, or leave the room less than
  the direction gives it?
* Does each element's report (its rectangle, its mode) say what the
  picture shows: is what can be clicked as big as it looks?
* Does the state look like the moment it is named after?

A capture that fails one of these is a fix to make before the director
sees it (the `benches` skill says how a bench goes to the director).
