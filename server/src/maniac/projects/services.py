# SPDX-License-Identifier: GPL-3.0-or-later
"""The projects' use cases, shared by the HTTP API and the command line.
Agents make a project by making its folder: the check tells them what is
wrong with it."""

from __future__ import annotations

from .files import ProjectFiles
from .model import PLACES, BrokenDocument, Details, Project, codename_problem


def list_projects(files: ProjectFiles) -> list[Project]:
    """Every project, by title, or by codename until it has one."""
    return files.all()


def open_project(files: ProjectFiles, id: str) -> Details | None:
    """The project `id` with what is in it, or None if there is none."""
    return files.details(id)


def check_project(files: ProjectFiles, id: str) -> list[str] | None:
    """What is wrong with the project `id`: its folder's name as a codename,
    and the files of every known place, each problem naming its file. None
    if there is no such project."""
    folder = files.folder(id)
    if folder is None:
        return None
    problems = [p for p in [codename_problem(folder.name)] if p]
    return problems + [d.problem for place in PLACES for d in files.documents(folder, place).values()
                       if isinstance(d, BrokenDocument)]
