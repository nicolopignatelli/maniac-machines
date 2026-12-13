# SPDX-License-Identifier: GPL-3.0-or-later
"""A project: a game made in the Studio.

A project is a folder of the Studio's home, named after its codename: chosen
when the project is made, it never changes, and it is how the API and the
command line refer to the project (its id). Like a studio's codename, it is
not the game's title: the title is a creative decision, part of its core,
and may change, or not be there yet.

What is in a project has known places (PLACES), each optional, so that a
project can be incomplete at any time and the work can start anywhere: the
files of a place are JSON documents, each checked against the place's schema
(maniac.projects.schemas), and where one refers to another's (a chapter to a
character), against what is there (chapters_problem).
"""

from __future__ import annotations

import re
from dataclasses import dataclass

CODENAME = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")


@dataclass(frozen=True)
class Project:
    """A project as listed: its id (codename) and its title, if its core
    has one."""
    id: str
    title: str | None = None

    def to_json(self) -> dict:
        return {"id": self.id, "title": self.title}


@dataclass(frozen=True)
class Place:
    """A known place in a project: the files in its folder matching
    `pattern`, each checked against the schema called `name`."""
    name: str
    pattern: str


CORE = Place("core", "core.json")                   # what the game is, in a nutshell: title, premise
STORY = Place("story", "story.json")                # its story's foundation: outline, world, goal, conflict
CHAPTERS = Place("chapters", "chapters.json")       # the story's chapters, in order
CHARACTERS = Place("character", "characters/*.json")   # one file per character
VISUALS = Place("visuals", "visuals.json")          # how it looks: its art direction
PLACES = (CORE, STORY, CHAPTERS, CHARACTERS, VISUALS)


def character_id(path: str) -> str:
    """The id of the character whose file is `path` (characters/ID.json)."""
    return path.removeprefix("characters/").removesuffix(".json")


def chapters_problem(file: str, chapters: list[dict], characters: set[str]) -> str | None:
    """What is wrong with the chapters, as their schema has them, that the
    schema can't tell: two chapters with one id, or a chapter advancing the
    arc of a character the project doesn't have (`characters`, their ids).
    One problem at a time, as the schema's."""
    seen = set()
    for chapter in chapters:
        id = chapter["id"]
        if id in seen:
            return f"{file}: two chapters are called {id!r}"
        seen.add(id)
        arc = chapter.get("character_arc")
        if arc is not None and arc not in characters:
            return (f"{file}: chapter {id!r} advances the arc of {arc!r}, who isn't one of the characters "
                    f"(characters/{arc}.json)")
    return None


@dataclass(frozen=True)
class Document:
    """A file of a place, as its schema has it: an object, or a list (the
    chapters)."""
    data: dict | list

    def to_json(self) -> dict:
        return {"data": self.data}


@dataclass(frozen=True)
class BrokenDocument:
    """A file of a place that can't be read or isn't as its schema has it."""
    problem: str

    def to_json(self) -> dict:
        return {"problem": self.problem}


@dataclass(frozen=True)
class Entry:
    """A file of a project, with the place it is in."""
    place: str
    document: Document | BrokenDocument

    def to_json(self) -> dict:
        return {"place": self.place, **self.document.to_json()}


@dataclass(frozen=True)
class Details:
    """A project with what is in it: the files of its places, by their path
    in its folder."""
    project: Project
    files: dict[str, Entry]

    def to_json(self) -> dict:
        return {"project": self.project.to_json(), "files": {path: e.to_json() for path, e in self.files.items()}}


def codename_problem(codename: str) -> str | None:
    """What is wrong with `codename`, or None: a codename is lowercase ASCII
    letters and digits, in words joined by "-", safe as a folder's name on
    any file system and in an address."""
    if CODENAME.fullmatch(codename):
        return None
    return (f"the folder's name {codename!r} won't do as a codename: use lowercase letters a-z, digits "
            "and single hyphens between them (night-shift)")


def sort_key(p: Project) -> tuple:
    """Projects by title, or by codename until they have one."""
    return ((p.title or p.id).casefold(), p.id)


@dataclass(frozen=True)
class Change:
    """How one project in the list changed: "added", "changed" or "removed"."""
    kind: str
    id: str
    project: Project | None   # None when removed

    @property
    def event(self) -> str:
        return f"project.{self.kind}"

    def to_json(self) -> dict:
        return {"id": self.id} if self.project is None else {"project": self.project.to_json()}


def changes(before: dict[str, Project], after: dict[str, Project]) -> list[Change]:
    """What changed between two states of the list, each keyed by id: projects
    added, changed (their title) and removed, in id order."""
    out = []
    for pid in sorted(before.keys() | after.keys()):
        old, new = before.get(pid), after.get(pid)
        if old is None:
            out.append(Change("added", pid, new))
        elif new is None:
            out.append(Change("removed", pid, None))
        elif old != new:
            out.append(Change("changed", pid, new))
    return out
