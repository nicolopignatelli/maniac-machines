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

## Every skill

* **Its description** (the front matter) says when to use it, so client
  agents pick it up at the right moment.
* **The director decides.** A skill helps them; it doesn't decide for them.
