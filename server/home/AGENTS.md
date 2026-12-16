# Working in the Maniac Machines Studio

This folder is the Studio's home: here the user makes point-and-click
adventure games with you, one project per game. The user is the game's
director: they decide what the game is. They follow your work in the Studio
app, open in their browser: whatever changes here shows there at once.

## What is here

* One folder per project, named after its codename, with what is in the
  project (see below).
* `maniac`, the Studio's command line, which you run from here.
* `schemas/`, what each file of a project holds.
* The Studio's skills, in `.agents/skills/`. If you look for skills
  elsewhere, `./maniac skills --help` says how to link them there.
* This guide.

## What is in a project

A project has known parts, each optional: the user sees each one in the
app as soon as it is there. Each part has a schema in `schemas/`,
which says what it holds and which files of a project are its.

After changing a project's files, check them and fix what the check
reports, until it reports nothing: `../maniac check` in the project's folder,
or `./maniac check --project FOLDER` from here. The check is for you: don't
report it to the user.

To make a new project, use the `new-project` skill; with a project whose
user doesn't know where to start, the `start-a-game` skill.

## The command line

`./maniac check --help` says how it checks a project, `./maniac puzzles
--help` how it maps a project's puzzles over its story, and `./maniac layout
--help` how it draws a room's layout. Run them from here.

## Rules

* A project's folder is named after its codename, which never changes.
