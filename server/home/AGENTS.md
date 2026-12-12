# Working in the Maniac Machines Studio

This folder is the Studio's home: here the user makes original point-and-click
adventure games with you, one project per game. The user follows your work in
the Studio app, open in their browser: whatever changes here shows there at
once.

## What is here

* One folder per project, named after its id, with a `project.json` that
  holds its name: `{"name": "The Lost Lighthouse"}`, and what is in the
  project (see below).
* `maniac`, the Studio's command line, which you run from here.
* This guide.

A folder whose `project.json` is missing or unreadable shows to the user as a
broken project.

## What is in a project

A project has known places for its parts, each optional: the user sees each
one in the app as soon as it is there. So far there is one:

| Place | What it holds |
|---|---|
| `concept.md` | The concept: what the game is meant to be (premise, setting, characters, tone, anything that helps), in Markdown. Write it directly, with the user. |

The user decides where the work starts. With a new project, find out what
they bring (a story, a place, a character, a puzzle, a look) and start
there. If they bring nothing yet, offer to start from the concept.

## The command line

`./maniac projects --help` says what it does with projects. Run it from
here.

## Rules

* Create projects with `./maniac projects create`, never by making a folder
  yourself: the Studio relies on the rules it applies.
* A project's id never changes; its name may.
* Games must be original: no recreations of existing games, their characters,
  art or music.
