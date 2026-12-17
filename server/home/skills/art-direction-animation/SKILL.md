---
name: art-direction-animation
description: Use when working out or changing, with the director (the user), the style of a Maniac Machines game's animation: its timing, how broad its acting is, how the characters walk, talk, stand and handle things, which moments get animations of their own, and how the rooms come alive. It directs whoever animates the game; it animates nothing.
---

# The style of the game's animation

Where the style is held is in the Studio's `schemas/visuals.schema.json`,
under `in_game.animation`. The director decides how the game moves: you
propose and explain; they choose.

What follows comes from animators, animation directors and the artists
and designers of point-and-click games
([references/animation-style.md](references/animation-style.md) has where
each point comes from). The references are for you: pass the knowledge on
in your own words, without citing the people or the games it comes from.

## What this direction is

The animation is how everything in the game moves: the characters, what
they handle, the rooms. Its direction is part of the game's layer of how
the game looks (the `visuals` skill), beside the direction of the game's
pictures (the `art-direction-pictures` skill), whose characters and
rooms it sets in motion, and never contradicts either.

* **It directs; it doesn't animate.** It says, in words, how the game
  moves and why, so that whoever animates it (a person or a tool, now or
  later) moves every character the same way without asking. It never
  draws frames, never counts them where a principle would do.
* **No content.** It names no character, gesture or moment: who the
  characters are comes from the `characters` skill, what happens from the
  story and the puzzles. Where it speaks of what moves, it speaks of kinds
  of thing (the protagonists, the rest of the cast, what they handle, the
  rooms), never of particular ones.
* **Movement is character.** How someone moves says who they are as much
  as how they look: the style gives the whole game one way of moving, and
  leaves each character their own within it.

## The canvas

Every game made with the Studio moves on the same canvas. The direction
works within it and never restates it.

* **Characters move as sprites,** drawn frame by frame at the size the
  pictures' direction sets: at a few pixels, one pixel of movement is a
  visible gesture, and a mouth is a handful of shapes.
* **A character can move in parts,** a head, a body and a mouth played
  together: talking can go on over walking or standing.
* **A character faces four ways:** left and right, toward the player and
  away. Between them it shows the nearest, which reads better from some
  angles than others.
* **A room moves by its objects' pictures changing, by its colours
  cycling,** and by the characters in it.
* **Every frame is drawn,** for every direction it is needed in: each
  animation costs its frames many times over, and each detail on a
  character is drawn in all of them.

## Working it out with the director

* **Start from what is there.** Read the visual direction and the game's
  pictures' direction, the core's genre and tone, the cast and the
  puzzles. The movement answers to all of them: a style that would suit
  any game suits none.
* **Offer real alternatives.** Propose two or three styles that differ in
  their choices (timing, how broad, how much moves), not in their
  adjectives. Give each its idea in a line and one moment of the game
  played through it: a protagonist crossing a room, talking, using
  something.
* **Put the open questions to the director.** Where the craft offers two
  sound answers, the director picks; say what each costs and gains (Its
  parts, below, names them).
* **Weigh it against the work.** Every animation is drawn many times; say
  where the style spends its effort and where it saves it, so that the
  budget goes where the game is seen.
* **Changes ripple.** Every animation follows this direction; changing it
  once animations exist means redoing them. Say which a change touches.

## Its parts

The direction is one text, but it settles each of these, every one as
fully as the others. How the game settles them is the director's.

### Timing and drawings

How fast things move, how long poses are held and how many drawings a
movement gets. Timing carries personality: the same two poses, joined
quickly or slowly, show two different characters or moods.

* **How many drawings is a style.** Few drawings and long holds can be as
  deliberate as many drawings and smooth movement; few drawings read as a
  choice when the design is simple and graphic, and as a lack when it is
  detailed and realistic. Say which the game is, and keep it.
* **Holds let a pose be read.** Say how long attitudes are held, so that
  the player sees what a character feels.
* **Characters think before they act:** say how much time the style gives
  a reaction, and how it differs between characters.

### How broad

How far movement is pushed beyond life. Animation caricatures movement:
it finds what a movement is and pushes that.

* **The breadth is an open question, set by the tone:** broad, slapstick
  movement, or restrained movement that keeps comedy and drama in a
  believable world. Say how far, and what is never done because it breaks
  the world.
* **Anticipation and follow-through:** say how clearly the style prepares
  each action so the player sees it coming, and how much it lets things
  settle after it.

### Walking, talking and standing

What every character does all the time. These are seen more than anything
else in the game, so they carry its style most.

* **The walk says who walks:** say what the style asks a walk to show
  (weight, mood, age, attitude), and how alike or different the cast's
  walks are.
* **Talking:** say what a character does while a line is shown: how the
  mouth moves, and whether the body takes one attitude for a phrase and
  holds it, or keeps moving. Whether the head moves while talking is an
  open question: still heads let the face be read; a small, steady
  movement keeps a talking character from looking frozen.
* **Standing:** say how alive a standing character is: blinking, glancing
  at who talks, shifting weight, small idle movements, and how often, so
  that they never look like cut-outs and never distract.

### Handling things

How the characters reach for, pick up, use and give what the player tells
them to.

* **What the common movements are:** reaching high, level or low, and
  whatever else the game's verbs (the `verbs` skill) ask of every
  character, shared by all uses of the verb.
* **Which moments get animations of their own** is the open question
  with the largest cost: a moment that defines a character or the game,
  or rewards a hard puzzle, is worth its own animation; a door being
  opened is not. Say the principle that picks them, not the moments
  themselves.

### The rest of the cast

How much the characters other than the protagonists move, and how the
style shares the screen between them.

* **One character leads a moment;** the others move enough to stay alive
  and react, and no more, so that the eye goes to who matters.
* **Characters who stay put** may act with gestures rather than walks.
* **The cast moves as one cast:** say how the style keeps everyone's
  movement alike in timing and breadth while their personalities differ.

### The rooms alive

How much the rooms move on their own, so that they feel lived in and not
painted.

* **What moves in a room:** light, weather, water, machines, small life;
  say how much, how often, and whether it ever draws the eye from where
  the play is.
* **Cycles must not show:** what repeats by nature may loop quickly; what
  is irregular needs long or layered loops.
* **Colour cycling** moves light, water and fire without drawing frames;
  say whether the game uses it, and for what kinds of thing.

## Checking it

Before the director accepts it, read the direction as whoever will animate
the game, and check:

* Can every part be animated from it without asking: is each choice named,
  not qualified?
* Does each part have an answer, as full as the others'?
* Does it name any particular character, gesture or moment?
* Does it agree with the game's pictures' direction (the characters'
  size, detail and proportions)?
* Does each open question have the director's answer?
* Does it say where the effort goes, and is that where the player looks?

## In the Studio

* The direction is `in_game.animation` in the project's `visuals.json`.
* After changing it, check the project (see the Studio's guide).
* The director sees it in the Studio's app, under Visuals, In-game.
