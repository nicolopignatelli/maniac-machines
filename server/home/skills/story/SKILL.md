---
name: story
description: Use when working out or changing a Maniac Machines game's story with the director (the user), at its start or at any time after: its foundation (the plot in outline, the world, the protagonists' goal and what stands against it) and its chapters.
---

# The game's story

What the story holds, field by field, is in the Studio's
`schemas/story.schema.json` (its foundation) and
`schemas/chapters.schema.json` (its chapters). The director decides it.

Where what follows draws on real adventure games,
[references/worlds-and-goals.md](references/worlds-and-goals.md) has the
examples and where they come from. The references are for you: pass the
knowledge on in your own words, without citing the games or the designers
it comes from.

## Foundation and chapters

The story has two parts. Its foundation is what the whole story builds on:
the plot in outline, the world, the protagonists' goal and what stands
against it. Its chapters are slices of the story built on that foundation.
Work on whichever the director has ideas for, but when the chapters and
the foundation disagree, settle it with the director rather than letting
them drift apart: the foundation is the ground the chapters stand on.

## Outline

The outline spans the whole plot in a few sentences per stage. It says
what happens, not how: the how belongs to the chapters, so the outline and
the chapters don't retell each other.

The stages can be worked out in any order, and stay empty for a while: a
director may know the ending long before the middle.

* The exposition sets up what the inciting event will upset: who the
  protagonists are, where, and how things stand. What nothing later
  disturbs probably doesn't belong in it.
* The inciting event is what sets the protagonists after their goal; if
  nothing does, the story hasn't started yet.
* The rising action is the longest stage, and usually holds most of the
  chapters. It has to rise: each turn the conflict pushes back harder, or
  more is at stake, not more of the same. It leads the protagonists into
  the dilemma.
* A dilemma is a choice where every option costs something the
  protagonists care about. If one option is plainly right, it isn't a
  dilemma yet.
* The climax is where the protagonists act on that choice and the conflict
  is decided.
* The denouement shows how things stand once it's decided: what has
  changed, for the world and for the protagonists.

## World

Games have begun from their world: one from the world, then its
characters, then its puzzles; another's design notebook opens with a sketch
of its island. A world can give the game its quest and its shape: a
four-year journey through a land of the dead gave one game its quest and
its four acts, one per year.

* Its type is what kind of world it is: realistic, historical,
  contemporary, science fiction, fantasy, speculative, dystopian, an
  alternate history, or something else. It isn't the genre, which is the
  kind of story told in it: a noir can take place in a fantastic world.
* Its time is when the story takes place: an era, a year, a season, or a
  time of its own.
* Its society is what shapes life there: who holds power, what people
  believe, what they fight over. It often feeds the conflict.
* Its rules are how it works differently from ours, each with what it
  means for the story. In a game, rules are a source of puzzles: what the
  world allows and forbids is part of what the player has to work with. A
  realistic world may have none, or only one.

### The world's picture

The world's picture is the director's reference for the world: what the
story takes place in, seen. Where the chapters' pictures show what
happens, it shows where it all happens.

* **Its concept comes from the world:** its description, type, time,
  society and rules. Before any picture, say in a sentence what makes this
  world this one: the picture carries that, not an inventory of its
  fields.
* **The angles to come at it from,** when proposing concepts: a place that
  stands for the whole world, its time made visible, its society at its
  everyday, one of its rules at work.
* **It is the ground of the other pictures.** The chapters' pictures and
  the cover are set in this world, so what it establishes (its places,
  its people, its light) carries into them.
* How it is composed, kept in the visual direction and made is the visuals
  skill's.

## Goal and conflict

The goal is the protagonists': what they set out to do. The player steers
them and takes the goal on. With several protagonists, they may share one
goal, or want different things that lead them to the same place; either
way, say whose want is whose.

The conflict is who or what stands against the goal. It is the story's
opposition, not the puzzles in the way: it has to push back across the
whole game, or the rising action has nothing to rise against.

One designer's rule for adventures: at the beginning the player should know
what they are trying to accomplish, and at least the first sub-goal; each
puzzle solved should bring them closer to understanding the story.

## Chapters

A chapter is a slice of the story with a clear start and a clear end: how
things stand when it begins, and how they stand when it ends. If nothing
has changed between the two, it isn't a chapter.

* The synopsis is the chapter told: what happens, in order, who does what
  and why, and what each event leads to, from its start to its end. It is
  where the story is written, not summed up: read one after the other, the
  synopses are the story, with its turns, its reversals and its moments.
  A few paragraphs, not a line. The start, the goal and the end frame it;
  they don't replace it.
* Each chapter has its own goal, what the protagonists set out to do in
  it, so that the player always knows what they are after now.
* Each chapter tells a stretch of one stage of the outline. A stage often
  takes several chapters: in order, they cover all of it, each taking it
  from where the one before left it, so that their starts and ends say
  which part of the stage each one tells.
* A chapter may also advance a character arc. It still sits in a stage,
  and still has its start, its goal and its end: an arc moves through the
  plot, not beside it.
* Chapters are told in the story's terms: what happens, to whom, and what
  changes. Never rooms, puzzles or game states: the game's design builds on
  the chapters later, marking where each starts and ends in play (the
  `puzzles` skill).

### A chapter's picture

A chapter's picture is the director's reference: it lets them recognise
the chapter at a glance, and see the story unfold as a series of images.
It is for them alone, so it may show anything of the chapter, its end
included.

* **Its concept comes from the chapter:** its synopsis, its goal, how it
  starts and how it ends. Before any picture, say in a sentence what the
  chapter is about: the picture carries that, not a summary of its events.
* **The angles to come at it from,** when proposing concepts: its turn,
  its goal, the change from its start to its end, what it puts at stake
  for whom.
* **The pictures make a series.** Read in order, they tell the story as
  the synopses do: each shows something its neighbours don't, the
  characters and places carry over from one to the next, and the light
  and colours follow the visual direction through the stages of the outline.
* How it is composed, kept in the visual direction and made is the visuals
  skill's.

## In the Studio

* The story's foundation is the project's `story.json`, its chapters
  `chapters.json`. The protagonists are characters (the `characters`
  skill): the goal they pursue is here, and a chapter that advances a
  character's arc names the character.
* After changing it, check the project (see the Studio's guide).
* The director sees it in the Studio's app, as it changes.
