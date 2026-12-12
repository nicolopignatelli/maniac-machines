# SPDX-License-Identifier: GPL-3.0-or-later
"""A project: a game made in the Studio.

A project has a name, which is unique among the projects (ignoring case), and
an id taken from the name when the project is created, which never changes:
it names the project's folder and is how the API and the command line refer to
it. Renaming a project changes only its name.

A folder in the Studio's home whose manifest is missing or can't be read is a
broken project: it is listed, with what is wrong, rather than left out.

What is in a project has known places, each optional, so that a project can
be incomplete at any time and the work can start anywhere. So far there is
one: the concept, what the game is meant to be.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

MAX_NAME = 80
FALLBACK_ID = "project"   # the id of a name with no letter or digit in a-z, 0-9


@dataclass(frozen=True)
class Project:
    id: str
    name: str

    def to_json(self) -> dict:
        return {"id": self.id, "name": self.name}


@dataclass(frozen=True)
class BrokenProject:
    id: str
    problem: str

    def to_json(self) -> dict:
        return {"id": self.id, "problem": self.problem}


type Listed = Project | BrokenProject


@dataclass(frozen=True)
class Concept:
    """What the game is meant to be, in Markdown: written by the agent with
    the user, read by the user in the app."""
    text: str

    def to_json(self) -> dict:
        return {"text": self.text}


@dataclass(frozen=True)
class BrokenConcept:
    problem: str

    def to_json(self) -> dict:
        return {"problem": self.problem}


@dataclass(frozen=True)
class Details:
    """A project with what is in it: its concept, or None without one."""
    project: Listed
    concept: Concept | BrokenConcept | None

    def to_json(self) -> dict:
        return {"project": self.project.to_json(),
                "concept": None if self.concept is None else self.concept.to_json()}


class ProjectError(Exception):
    """A request the projects can't fulfil; its message says why, for the user."""


class InvalidName(ProjectError):
    pass


class NameTaken(ProjectError):
    pass


def clean_name(name: str) -> str:
    """The name as a project keeps it: spaces trimmed and runs of whitespace
    made one space. InvalidName if nothing is left, it is too long or it has
    control characters."""
    if any(unicodedata.category(c) == "Cc" and not c.isspace() for c in name):
        raise InvalidName("a project's name can't contain control characters")
    name = " ".join(name.split())
    if not name:
        raise InvalidName("a project needs a name")
    if len(name) > MAX_NAME:
        raise InvalidName(f"a project's name has at most {MAX_NAME} characters")
    return name


def same_name(a: str, b: str) -> bool:
    return a.casefold() == b.casefold()


def check_unique(name: str, projects: list[Listed]) -> None:
    for p in projects:
        if isinstance(p, Project) and same_name(p.name, name):
            raise NameTaken(f"there is already a project named {p.name!r}")


def slug(name: str) -> str:
    """Lowercase ASCII letters and digits in words joined by "-": accents
    dropped, everything else a separator."""
    ascii_name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    return "-".join(re.findall(r"[a-z0-9]+", ascii_name.lower())) or FALLBACK_ID


def new_id(name: str, taken: set[str]) -> str:
    """The id of a new project named `name`: its slug, numbered when another
    project has it already ("my-game-2")."""
    base = slug(name)
    candidate, n = base, 1
    while candidate in taken:
        n += 1
        candidate = f"{base}-{n}"
    return candidate


def sort_key(p: Listed) -> tuple:
    """Projects by name, then broken ones by id."""
    return (0, p.name.casefold(), p.id) if isinstance(p, Project) else (1, p.id)


@dataclass(frozen=True)
class Change:
    """How one project in the list changed: "added", "changed" or "removed"."""
    kind: str
    id: str
    project: Listed | None   # None when removed

    @property
    def event(self) -> str:
        return f"project.{self.kind}"

    def to_json(self) -> dict:
        return {"id": self.id} if self.project is None else {"project": self.project.to_json()}


def changes(before: dict[str, Listed], after: dict[str, Listed]) -> list[Change]:
    """What changed between two states of the list, each keyed by id: projects
    added, changed (renamed, broken or mended) and removed, in id order."""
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
