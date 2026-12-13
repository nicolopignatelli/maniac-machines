---
name: characters
description: Use when working out or changing a Maniac Machines game's characters with the director (the user), at its start or at any time after: its protagonists, and the cast around them.
---

# The game's characters

What a character holds, and in which file, is in the Studio's
`schemas/character.schema.json`. The director decides who they are.

What follows comes from how real adventure games found theirs
([references/protagonists-and-casts.md](references/protagonists-and-casts.md) has the
examples and where they come from). The references are for you: pass the
knowledge on in your own words, without citing the games or the designers
it comes from.

## The protagonists

The protagonists are characters: the player steers them, and takes on
their goal. One game found its hero by asking who
people would want to be in a game, and what they would want to do, once its
first idea of a hero seemed boring. One designer starts from the dream the
game fulfils, then the player's role: its goals, its limits, its actions.

## The cast

Games have held their cast together in different ways. One sent all its
playable characters after the same goal. Another, when its puzzles drifted
from its story, asked what each playable character really wanted, and gave
each a different motive leading to the same place. One game's design
document gave each character a single line.

A character's description says who they are: what they do, what they
want, what they are like. It doesn't tell what happens to them in the
story: that belongs to the chapters, and a description that retells it
goes stale as soon as the story changes.

Each character has a role: a protagonist, a major character or a minor
one. A major character is one the story can't do without: take them out,
and the plot has to change. A minor one fills the world and serves a
moment of it. Roles can change as the story grows: a minor character who
keeps coming back may have become a major one.

## In the Studio

* Each character is a file of the project's (see the schema). The goal the
  protagonists pursue is in the story, and so are its chapters, some of
  which may advance a character's arc (the `story` skill).
* After changing them, check the project (see the Studio's guide).
* The director sees them in the Studio's app, as they change.
