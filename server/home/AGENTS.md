# Working in the Maniac Machines Studio

This folder is the Studio's home: here the user makes original point-and-click
adventure games with you, one project per game. The user follows your work in
the Studio app, open in their browser: whatever changes here shows there at
once.

## What is here

* One folder per project, named after its id, with a `project.json` that
  holds its name: `{"name": "The Lost Lighthouse"}`.
* `maniac`, the Studio's command line, which you run from here.
* This guide.

A folder whose `project.json` is missing or unreadable shows to the user as a
broken project.

## The command line

Run it as `./maniac`. Each command prints JSON with `"ok"`; when `ok` is
false, `error` says why.

| Command | What it does |
|---|---|
| `./maniac projects list` | The projects, by name: each with its `id` and `name`, or a `problem` when its files are broken. |
| `./maniac projects create NAME` | A new, empty project named `NAME`: the game's working title, as the user calls it. Prints its `id` and `name`. |

## Rules

* Create projects with `./maniac projects create`, never by making a folder
  yourself: names must be unique (ignoring case), and the id is derived from
  the name in a way the Studio relies on.
* A project's id never changes; its name may.
* Games must be original: no recreations of existing games, their characters,
  art or music.
