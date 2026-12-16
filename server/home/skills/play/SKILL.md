---
name: play
description: Use when the check asks for one of a Maniac Machines game's rules of play, or when working them out or changing them with the director (the user): how the game is played all through it, whatever happens in it, such as whether the protagonists hold their things each or in common, and whether the game's time runs during its conversations and cutscenes.
---

# The game's rules of play

What the rules of play hold, and in which file, is in the Studio's
`schemas/play.schema.json`. The director decides each rule.

A rule of play is how the game is played all through it: a decision made
once for the game, which no single puzzle, room or character makes. The
Studio takes none of them for granted: the check asks for a rule once the
game needs it, and the rule is the director's to decide, never yours.
What changes as the story goes (whom the player can play, who follows
whom, what each protagonist holds) is not a rule of play: it is what is so,
which chapters' starts, puzzles and events change (the `puzzles` skill).

## The rules

* **What the protagonists hold,** in a game with several: each their own
  things, handed to one another where they can meet, so that who carries
  what, and getting things to the one who needs them, is part of the play;
  or everything in common, wherever each of them is, so that it isn't. A
  game where each holds their own can still have some things held in
  common (the `items` skill).
* **Time during conversations and cutscenes,** in a game where things
  happen after a while (the `puzzles` skill): whether it runs, so that
  what the game makes happen can happen while the player talks or watches,
  or stops until the player can act again.

## Working them out with the director

1. **When the check asks,** say what the rule decides, in the game's
   terms: what playing it would be like either way.
2. **Put it to the director,** with what each answer means for the puzzles
   already designed.
3. **Write the rule down,** and check the project again: a rule can make
   puzzles solvable, or not, that weren't before.

## In the Studio

* The rules of play are one file of the project's (see the schema).
* After changing them, check the project (see the Studio's guide).
* The director sees them in the Studio's app, as they change.
