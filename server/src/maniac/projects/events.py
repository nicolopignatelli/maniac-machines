# SPDX-License-Identifier: GPL-3.0-or-later
"""The "projects" scope of live updates (maniac.studio.live): the list of
projects, kept fresh while a client shows it.

A subscriber first gets the whole list, then the list's changes:

    projects          {"projects": [PROJECT, ...]}
    project.added     {"project": PROJECT}
    project.changed   {"project": PROJECT}       renamed, broken or mended
    project.removed   {"id": ID}

PROJECT is {"id", "name"}, or {"id", "problem"} for a broken project.
"""

from __future__ import annotations

from pathlib import Path

from .files import ProjectFiles
from .model import Listed, changes, sort_key

type State = dict[str, Listed]


class ProjectsScope:
    def __init__(self, files: ProjectFiles):
        self.files = files

    def watched(self) -> list[Path]:
        return self.files.watched()

    def state(self) -> State:
        return {p.id: p for p in self.files.all()}

    def snapshot(self, state: State) -> tuple[str, dict]:
        return "projects", {"projects": [p.to_json() for p in sorted(state.values(), key=sort_key)]}

    def changes(self, before: State, after: State) -> list[tuple[str, dict]]:
        return [(c.event, c.to_json()) for c in changes(before, after)]
