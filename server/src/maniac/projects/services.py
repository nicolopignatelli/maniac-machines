# SPDX-License-Identifier: GPL-3.0-or-later
"""The projects' use cases, shared by the HTTP API and the command line.
Agents make a project by making its folder: the check tells them what is
wrong with it."""

from __future__ import annotations

import tempfile
from pathlib import Path

from . import layout
from .files import ProjectFiles
from .model import ROOMS, BrokenDocument, Details, Project, codename_problem


def list_projects(files: ProjectFiles) -> list[Project]:
    """Every project, by title, or by codename until it has one."""
    return files.all()


def open_project(files: ProjectFiles, id: str) -> Details | None:
    """The project `id` with what is in it, or None if there is none."""
    return files.details(id)


def asset(files: ProjectFiles, id: str, path: str) -> Path | None:
    """The file at `path` (from the project's folder) in the project `id`'s
    assets/, or None if there is none."""
    return files.asset(id, path)


def check_project(files: ProjectFiles, id: str) -> list[str] | None:
    """What is wrong with the project `id`: its folder's name as a codename,
    the files of every known part, as the Studio opens them
    (ProjectFiles.details), and files in its assets/ that no field holds,
    each problem naming its file. None if there is no such project."""
    details = files.details(id)
    if details is None:
        return None
    problems = [p for p in [codename_problem(id)] if p]
    problems += [e.document.problem for e in details.files.values() if isinstance(e.document, BrokenDocument)]
    return problems + files.stray_assets(id)


def draw_layout(files: ProjectFiles, id: str, room: str, out: Path | None) -> tuple[str | None, Path | None]:
    """A picture of the layout of the room `room` in the project `id`,
    written to `out` (by default a file in the system's temporary folder):
    (None, its path), or (what keeps it from being drawn, None): no such
    project or room, a room file that isn't as its schema has it, a room
    with no layout."""
    folder = files.folder(id)
    if folder is None:
        return f"there is no project {id}", None
    path = f"rooms/{room}.json"
    document = files.documents(folder, ROOMS).get(path)
    if document is None:
        return f"there is no room {room} ({path})", None
    if isinstance(document, BrokenDocument):
        return document.problem, None
    if "layout" not in document.data:
        return f"{path} has no layout yet", None
    target = out if out is not None else Path(tempfile.gettempdir()) / f"maniac-{id}-{room}-layout.png"
    return None, layout.draw(document.data, target)
