---
name: writing-studio-skills
description: Use when writing or changing a skill the Maniac Machines Studio gives client agents (server/home/skills/).
---

# Writing the Studio's skills

## Who they are for

The Studio's user makes point-and-click adventure games with a coding agent
of their own choosing, started in the Studio's home, the folder that holds
their projects. That agent is the *client agent*; the user is the game's
*director*, who decides what the game is. The client agent reads the home's
guide (`server/home/AGENTS.md`) first, and the Studio's skills when the work
calls for them.

Each skill is a folder in `server/home/skills/` with its `SKILL.md`;
`src/maniac/studio/home.py` links every skill into the home, where client
agents look for skills.

## What a skill says, and where it comes from

What a skill says is either about the Studio or from outside it:

* **About the Studio** (its files, its commands, its rules): the Studio
  itself is the source. The guide, the schemas (`server/home/schemas/`) and
  the command line's help already say it, so the skill points to them
  ("see the Studio's guide", a schema's path, a command's `--help`) and
  never restates them, so they can't drift apart.
* **From outside** (how a craft is practised, what a tool can do, any
  knowledge the Studio doesn't define): the user decides where it comes
  from, whether their own knowledge, sources found for the skill, or what
  the agent writing it knows of the craft. Where it comes from sources,
  prefer primary ones and say so when only secondary ones exist; add
  nothing they don't say, keep each claim to its exact scope, and when they
  disagree, say they disagree rather than choosing.

A skill whose knowledge comes from sources keeps them in `references/`,
distilled in your own words (pages are copyrighted, so never copied), each
with its link, standing on its own for an agent without web access. Its
`SKILL.md` states the knowledge plainly, without citing where it comes from,
and tells the agent to keep the references for itself and pass the
knowledge on in its own words.

## Two kinds of skill

Decide first which kind a skill is; they are handled differently, as
domain modules and services are in code.

* **A domain skill** owns the knowledge of one part of the game (its core,
  its story, its characters): how it is worked out with the director, at
  any time. It knows nothing of when it is used. It is named after its
  domain, a noun (`core`).
* **A process skill** owns a flow (making a project, starting a game):
  where it begins, in what order its steps go, when it is done and what
  comes next. Each step goes to the domain skill that owns it; the process
  holds no knowledge of the domains itself. It is named after what it
  does, a verb (`start-a-game`).

Processes point to domain skills, never the other way round. A domain
skill may point to another where the two meet (the story's goal is the
protagonists', who are characters). The Studio's guide points to the
processes, the ways in; agents find the domain skills by their
descriptions.

## How skills grow

Skills grow with the work rather than from a plan, and each stays
responsible for one cohesive thing.

* **A domain skill** that comes to cover things that don't belong together
  splits into domain skills of their own, one for each; whatever pointed
  to it points to the new skills instead.
* **A process skill** splits when it holds more than one flow, or when one
  of its steps becomes a flow of its own; not for being long.
* **Knowledge of a domain found in a process** moves to that domain's
  skill.

A skill's references go with the knowledge they back: a domain skill's back
what it knows of its domain, a process skill's what it knows of its flow.

## What a skill holds

* **Its description** (the front matter) says when to use it, so client
  agents pick it up at the right moment.
* **The craft, never the content.** A skill teaches how the work is done:
  how to find ideas with the director, how to structure, compose, test and
  make, and what each part is for. What the game contains (its ideas, what
  a picture shows, how a story turns) comes from the director and the
  client agent, game by game. A rule that says what something must contain
  or show is a creative decision taken once for every game: write the
  principle behind it, or leave it out. Defining what a thing is (what
  makes a dilemma a dilemma) is craft; deciding what it is in a game is
  not. The director decides; a skill helps them, it doesn't decide for
  them.
* **The whole craft.** A skill is all the client agent knows of its job:
  how the work is done with the director, what each part covers and how
  the parts translate into one another, and the steps of doing it. What
  each field holds is the schema's; a skill that only glosses the fields
  adds nothing.
* **Every part, at the same depth.** Where a skill explains the parts of a
  whole (the stages of a plot, the fields of a direction), it explains all
  of them, each as fully as the others.
* **No examples of what to write.** Sample content (a look, a name, a
  technique, a sample sentence) biases the client agent, who copies it
  into every project: state the principle and the categories it applies
  to instead. A list the user asks for is not an example.
* **Each line where it is true.** Before writing a line, ask what it is
  true of, and put it there. What holds for one kind of thing doesn't go
  where all kinds read it (a limit of the game's own graphics doesn't
  belong to an art direction that pictures outside the game follow too);
  what belongs to one domain doesn't go into another's skill. A skill that
  needs another's knowledge points to it.
* **Only what exists.** A skill covers what the Studio has a place for.
  No guidance for kinds, fields or tools that don't exist yet, and no
  hedges standing in for them ("only if the project has…"): the guidance
  comes with the place.
* **Kinds of guidance kept apart.** What to aim for, how to do it, and how
  to check it are different kinds of guidance; a list that mixes them
  reads as one and directs badly. A check belongs in a skill only when
  what it checks matters to the game.
* **Precise terms.** Use the domain's own words, as the schemas use them,
  and say exactly whose and what: the goal is the protagonists', not the
  player's; a stage of an outline is not a beat. An imprecise word in a
  skill becomes an imprecise project.

## Where the rules come from

The rules a skill follows, and the rules for writing skills, come from the
user. Don't invent one (that knowledge must come from sources, say), and
don't widen one beyond the scope the user gave it: write it down at that
scope, and ask before generalising it.

When a client agent goes wrong, find the line that led it there and fix
that line. Don't add a line against the mistake: patches against one
agent's slips pile up into rules nobody asked for, and say more than the
skill should.

## Before it's done

Read the skill as the client agent will, and check:

* Does it teach the craft, at full depth, every part of it?
* Does any line decide what the game contains?
* Is there an example anywhere?
* Is every line where it is true, and only about what exists?
* Are aims, steps and checks kept apart?
* Do its words match the schemas', precisely?
