---
name: visuals
description: Use when working out or changing how a Maniac Machines game looks with the director (the user), at its start or at any time after: its art direction (how the look reads the genre and tone, the palette, the influences), which every image of the game follows.
---

# How the game looks

What the visuals hold, field by field, is in the Studio's
`schemas/visuals.schema.json`. The director decides them.

## Art direction

The art direction is what makes every image belong to the same game: the
cover, the world's picture, and every image made after them. It holds what
is true of all of them; what is true of one kind of image only (how the
characters are drawn, say, against how the backgrounds are) belongs to that
kind, not here.

* The direction says how the look reads the game's genre and tone (the
  core skill): not the same words again, but what they become in images.
  A send-up can look played straight and get its comedy from the contrast;
  a bleak tone can come from what is left out rather than from darkness.
  It also says how the elements of an image relate: what stands out from
  what, and how, so that the eye finds what matters first.
* The palette's description says the overall colours and when they shift:
  between places, between moods, as the story turns. A shift that follows
  the story tells it too.
* Its key colours are a handful that anchor the palette, not every colour
  the game will use. Name each for what it is in the game's world (the
  colour of something there), not for its hue, so the name carries the
  intent.
* The influences are what the look draws on: art movements, periods,
  media, illustration traditions. Each says what the look takes from it:
  a line, a way with light, a colour scheme. A name alone directs nothing.
  Draw on traditions rather than on a single artist's hand, and never on
  existing games: the look must be the game's own.

The game is a SCUMM game, at 320×200 with 256 colours: a direction is only
good if its images can carry it at that size. Shapes that read in a few
pixels, and a palette that holds up when reduced, carry further than fine
texture and subtle gradients.

## In the Studio

* The art direction is the project's `visuals.json`.
* After changing it, check the project (see the Studio's guide).
* The director sees it in the Studio's app, as it changes.
