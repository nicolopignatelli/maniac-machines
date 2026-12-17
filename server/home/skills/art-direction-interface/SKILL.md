---
name: art-direction-interface
description: Use when working out or changing, with the director (the user), a Maniac Machines game's interface: how the room and the interface share the screen, how the verbs are offered, how the protagonists' items are shown, whether and where the player sees the sentence they build, how a conversation's choices are offered, and how all of it looks. It directs whoever designs and draws the interface; it draws nothing.
---

# The game's interface

What the direction holds, field by field, is in the Studio's
`schemas/visuals.schema.json`, under `in_game.interface`. The director
decides what the interface is and how it looks: you propose and explain;
they choose.

What follows comes from the designers, artists and programmers of
point-and-click games and from research on game interfaces
([references/interfaces.md](references/interfaces.md) has where each point
comes from). The references are for you: pass the knowledge on in your
own words, without citing the people or the games it comes from.

## What this direction is

The interface is how the player acts on the game and sees what they can
do: everything on the screen besides the room, and what happens to the
cursor over it. The game's verbs, items and conversations (the `verbs`,
`items` and `conversations` skills) say what the player can do; the
interface says how they do it and how that looks. Its direction is part of
the game's layer of how the game looks (the `visuals` skill), beside the
direction of the game's pictures and of its animation (the
`art-direction-pictures` and `art-direction-animation` skills), and never
contradicts them.

* **It decides and directs; it doesn't draw.** It settles what the
  interface is (where it sits, what it shows, how the player uses it) and
  says, in words, how it should look, so that whoever designs and draws it
  makes it right without asking. It never draws it, never places it to
  the pixel, never sets a size in numbers where a principle would do.
* **It serves the game, not itself.** An interface is good when the player
  stops seeing it: they find what they can do, do it, and look at the
  game. Its difficulty is never a puzzle; working out how to use it
  doesn't count as solving anything.
* **It fits the game.** The interface, the puzzles and the story are best
  made for one another: an interface that offers what the puzzles never
  ask, or hides what they always need, works against the game.

## The canvas

Every game made with the Studio has the same canvas. The direction works
within it and never restates it.

* **The screen is 320 by 200 pixels,** split into horizontal bands: the
  room in one, the interface in another, text in a third. The game sets
  the bands and can change them while it plays, down to giving the room
  the whole screen.
* **Verbs are words or pictures** placed anywhere outside the room's
  band. Each has its colour, a colour for when it is pointed at, and one
  for when it is dimmed; whole sets of verbs can be put away and brought
  back, for a moment, a protagonist or a conversation.
* **The inventory shows each item as its icon,** the item's picture drawn
  for the game (the `art-direction-pictures` skill), in places the
  interface sets.
* **The cursor is a picture,** and can change with what it is over.
* **Text is drawn in the game's own lettering,** made for the game, and
  each character speaks in a colour of their own.
* **The interface draws with the room's colours,** as everything on screen
  does: what it keeps in every room is part of the pictures' direction's
  colours.

## Working it out with the director

* **Start from what is there.** Read the verbs (how many, which take an
  item), the items (how many the protagonists carry at once), the
  conversations (how many choices at a time), the protagonists (how many
  the player plays, and when, in the `puzzles` skill), the puzzles, and
  the visual direction. The interface answers to
  all of them.
* **Offer real alternatives.** Propose two or three interfaces that differ
  in their choices (where the verbs are, whether the room has the whole
  screen, how the sentence shows), not in their adjectives. Give each its
  idea in a line and one moment of the game played through it, from
  seeing something to having done it.
* **Put the open questions to the director.** Each part below names them;
  say what each answer costs and gains.
* **Play it before deciding.** An interface can't be judged by
  describing it, only by using it: walk the director through each
  alternative, step by step, on a moment of their game, and count what the
  player looks at and clicks.
* **Changes ripple.** The interface is used every second of the game, and
  the rooms are drawn for the space it leaves; changing it once rooms
  exist can mean redrawing them. Say which a change touches.

## Its parts

Each part says what the interface must achieve there. How the game
settles it is the director's.

### Screen

How the room and the interface share the screen, and whether that
changes with the moment.

* **The screen is an open question:** a band of its own for the interface
  keeps everything the player can do always in sight, and costs the room
  part of the screen; a room with the whole screen and an interface that
  appears when wanted gives the picture everything, and hides the
  player's options until asked for.
* **Say what the room gets,** in each case, and what that means for how
  rooms are drawn (the `art-direction-pictures` skill).
* **Say what changes the share:** conversations, special screens and
  scenes the player only watches may take the whole screen, or another
  share.

### Verbs

How the verbs are offered to the player.

* **How they are offered is an open question:** all of them always shown,
  so the player sees every option; offered where the eye already is, at
  the cursor or over the thing, so the eye never leaves the room; or
  cycled through on the cursor, so they take no room at all. The more
  verbs the game has, the more an always-shown set costs, and the more
  the others hide.
* **Words or pictures:** words say exactly what a verb does; pictures save
  room and need to be learnt.
* **The verb the player most likely means:** say whether pointing at
  something proposes one, and how the player sees it.
* **Verbs that change** (given or taken during the game, or a
  protagonist's own, in the `verbs` skill): say how the player sees a
  verb appear, go, or belong to whoever they are playing.

### Inventory

How the protagonists' items are shown.

* **Always shown or opened when wanted** is an open question, like the
  screen's: always shown keeps the player's means in sight; opened when
  wanted gives the room the screen.
* **As icons or as names:** icons show what a thing is without a word, and
  free items from short names; names take less room.
* **How many at once,** and how the player reaches the rest when there
  are more.
* **Whose items:** where several protagonists are played, say how the
  player sees whose items they are looking at (the `play` skill has
  whether they hold them apart or together).
* **What the player sees when an item is added or taken.**

### Sentence

Whether, where and how the player sees the sentence they are building:
the verb, the item, the preposition and the thing, as the `verbs` skill
has them.

* **The sentence is an open question:** a line of its own shows the
  player what they are about to do, makes the game clearer and gives
  names and words a place to be funny; at the cursor, it is read where the
  eye already is; none leaves the screen to the room and asks the player
  to remember what they picked.
* **What it shows while the player points,** before they act, so that
  they know what a thing is called and what they are about to do to it.

### Choices

How a conversation's choices are offered (the `conversations` skill has
what they are).

* **What a choice shows is an open question:** the whole line the
  protagonist will say, so that the player chooses words and reads every
  line offered, jokes included; or a topic, a word or a sign, so that a
  spoken line isn't read before it is heard, and the player knows less of
  what they will say.
* **Where they appear,** how many at once, and how the player reaches more.
* **What the player sees of a choice already made,** and of one no longer
  offered.

### Look

How the interface looks: its weight against the room, what it seems made
of, its colours, its lettering, and how it shows what the player points
at, picks or uses. It follows the visual direction and the pictures'
rendering like every image of the game.

* **Its weight:** how much it asserts itself beside the room. The room is
  the game; the interface is read when needed and otherwise left alone.
* **Inside the world or outside it** is an open question: an interface
  made of the world's own things keeps the player in the world, but must
  fit the world's logic and is bound by it; an interface plainly outside
  the world can be clearer and freer in shape. Mixing the two (a thing of
  the world that talks about the player's buttons) jars.
* **Its colours:** which of the palette's colours it uses, and how it
  stands apart from every room. A colour that marks what can be used
  must not appear in the rooms for anything else.
* **Its lettering** is read all through the game: say its character, how
  large, and how it stays legible over every room and at this size. Text
  drawn in the pictures can't be translated, so nothing the player needs
  is written only there.
* **How it shows state:** what the player points at, what they picked,
  what is available and what isn't, what they already said or used. Say
  how each is told apart at a glance.

## Checking it

Before the director accepts it, walk the direction through a moment of the
game as the player would, and check:

* Can the player see, at every moment, what they can do, or reach it in
  one step?
* Does every verb, item and choice the game has fit where the interface
  puts it, at the most the game ever has at once?
* Does the eye have to leave the room more often than the game needs?
* Does it name any particular room, item or line?
* Does each open question have the director's answer?
* Can whoever designs and draws it do so without asking?

## In the Studio

* The direction is `in_game.interface` in the project's `visuals.json`.
* After changing it, check the project (see the Studio's guide).
* The director sees it in the Studio's app, under Visuals, In-game.
