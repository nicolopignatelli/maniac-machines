# SPDX-License-Identifier: GPL-3.0-or-later
"""The projects' scopes of live updates (maniac.studio.live).

"projects", the list of projects, kept fresh while a client shows it. A
subscriber first gets the whole list, then the list's changes:

    projects          {"projects": [PROJECT, ...]}
    project.added     {"project": PROJECT}
    project.changed   {"project": PROJECT}       its title changed
    project.removed   {"id": ID}

"projects/ID", one project with what is in it, kept fresh while a client
shows it. A subscriber first gets the whole project, then an event for each
change:

    project           {"project": PROJECT, "files": {PATH: FILE, ...}, "assets": {ASSET: VERSION, ...},
                       "puzzles": MAP, "benches": {NAME: BENCH, ...}}
    project.changed   {"project": PROJECT}       its title changed
    file.changed      {"path": PATH, "file": FILE or null}   added, changed or removed
    puzzles.changed   {"puzzles": MAP}           the puzzles' map changed
    asset.changed     {"path": ASSET, "version": VERSION or null}   added, changed or removed
    benches.changed   {"benches": {NAME: BENCH, ...}}   a bench, or its captures, changed
    project.removed   {"id": ID}                 its folder is gone

and "project" again if the project comes back (a git checkout, say).

PROJECT is {"id", "title"}: its codename, and its title or null. PATH is a
file of one of the project's parts (model.PARTS), from its folder; FILE is
{"part", "data"}, its part and content (home/schemas/PART.schema.json), or
{"part", "problem"} if it isn't as its schema has it, or {"part", "problem",
"data"} if it is but is at odds with the rest of the project. ASSET is a
file in the project's assets/, from its folder (/api/projects/ID/ASSET
serves it),
and VERSION a string that changes whenever the file does. MAP is the
puzzles' map, chapter by chapter (maniac.projects.puzzles). NAME is a
bench's name and BENCH {"aspect", "subject", "record", "outdated"}: its
aspect, its subject or null, its last record or null (maniac.benches.records,
captures.json; /api/projects/ID/captures/NAME/FILE serves the files it names)
and whether the bench's files, or the SDK, changed since.
"""

from __future__ import annotations

from pathlib import Path

from .files import ProjectFiles
from .model import Details, Project, changes, sort_key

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

    def state(self) -> dict[str, Project]:
        return {p.id: p for p in self.files.all()}

    def snapshot(self, state: dict[str, Project]) -> Event:
        return "projects", {"projects": [p.to_json() for p in sorted(state.values(), key=sort_key)]}

    def changes(self, before: dict[str, Project], after: dict[str, Project]) -> list[Event]:
        return [(c.event, c.to_json()) for c in changes(before, after)]


class ProjectScope:
    def __init__(self, files: ProjectFiles, id: str):
        self.files, self.id = files, id

    def watched(self) -> list[Path]:
        """The home, where the project's folder may go and come back, and
        while it is there the folder, its parts' folders, its assets/ with
        every folder in it, and its benches' folders and their captures'."""
        folder = self.files.folder(self.id)
        if folder is None:
            return [self.files.home]
        return [self.files.home, folder, *self.files.part_folders(folder), *self.files.asset_folders(folder),
                *self.files.bench_folders(folder)]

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
        for path in sorted(before.files.keys() | after.files.keys()):
            old, new = before.files.get(path), after.files.get(path)
            if old != new:
                events.append(("file.changed", {"path": path, "file": None if new is None else new.to_json()}))
        if before.puzzles != after.puzzles:
            events.append(("puzzles.changed", {"puzzles": after.puzzles}))
        for path in sorted(before.assets.keys() | after.assets.keys()):
            version = after.assets.get(path)
            if before.assets.get(path) != version:
                events.append(("asset.changed", {"path": path, "version": version}))
        if before.benches != after.benches:
            events.append(("benches.changed", {"benches": after.benches}))
        return events
