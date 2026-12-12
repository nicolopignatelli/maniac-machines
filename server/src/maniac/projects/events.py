# SPDX-License-Identifier: GPL-3.0-or-later
"""The projects' scopes of live updates (maniac.studio.live).

"projects", the list of projects, kept fresh while a client shows it. A
subscriber first gets the whole list, then the list's changes:

    projects          {"projects": [PROJECT, ...]}
    project.added     {"project": PROJECT}
    project.changed   {"project": PROJECT}       renamed, broken or mended
    project.removed   {"id": ID}

"projects/ID", one project with what is in it, kept fresh while a client
shows it. A subscriber first gets the whole project, then a change event for
each of its parts that changed:

    project           {"project": PROJECT, "concept": CONCEPT}
    project.changed   {"project": PROJECT}       renamed, broken or mended
    concept.changed   {"concept": CONCEPT}
    project.removed   {"id": ID}                 its folder is gone

and "project" again if the project comes back (a git checkout, say).

PROJECT is {"id", "name"}, or {"id", "problem"} for a broken project.
CONCEPT is {"text"} (Markdown), {"problem"} if concept.md can't be read, or
null without one.
"""

from __future__ import annotations

from pathlib import Path

from .files import ProjectFiles
from .model import Details, Listed, changes, sort_key

type Event = tuple[str, dict]
LIST = "projects"


def scope(files: ProjectFiles, name: str) -> ProjectsScope | ProjectScope | None:
    """The scope called `name`, or None if there is none: "projects", or
    "projects/ID" for a project there is."""
    if name == LIST:
        return ProjectsScope(files)
    prefix = f"{LIST}/"
    if name.startswith(prefix) and files.folder(name.removeprefix(prefix)) is not None:
        return ProjectScope(files, name.removeprefix(prefix))
    return None


class ProjectsScope:
    def __init__(self, files: ProjectFiles):
        self.files = files

    def watched(self) -> list[Path]:
        return self.files.watched()

    def state(self) -> dict[str, Listed]:
        return {p.id: p for p in self.files.all()}

    def snapshot(self, state: dict[str, Listed]) -> Event:
        return "projects", {"projects": [p.to_json() for p in sorted(state.values(), key=sort_key)]}

    def changes(self, before: dict[str, Listed], after: dict[str, Listed]) -> list[Event]:
        return [(c.event, c.to_json()) for c in changes(before, after)]


class ProjectScope:
    def __init__(self, files: ProjectFiles, id: str):
        self.files, self.id = files, id

    def watched(self) -> list[Path]:
        """The home, where the project's folder may go and come back, and
        the folder while it is there."""
        folder = self.files.folder(self.id)
        return [self.files.home] if folder is None else [self.files.home, folder]

    def state(self) -> Details | None:
        return self.files.details(self.id)

    def snapshot(self, state: Details | None) -> Event:
        if state is None:
            return "project.removed", {"id": self.id}
        return "project", state.to_json()

    def changes(self, before: Details | None, after: Details | None) -> list[Event]:
        if before is None or after is None:
            return [] if before == after else [self.snapshot(after)]
        events = []
        if before.project != after.project:
            events.append(("project.changed", {"project": after.project.to_json()}))
        if before.concept != after.concept:
            events.append(("concept.changed", {"concept": after.to_json()["concept"]}))
        return events
