# SPDX-License-Identifier: GPL-3.0-or-later
"""The projects' use cases, shared by the HTTP API and the command line.
Agents make a project by making its folder: the check tells them what is
wrong with it."""

from __future__ import annotations

from pathlib import Path

from .files import ProjectFiles
from .model import BrokenDocument, Details, Project, codename_problem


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
    the files of every known place, as the Studio opens them
    (ProjectFiles.details), and files in its assets/ that no field holds,
    each problem naming its file. None if there is no such project."""
    details = files.details(id)
    if details is None:
        return None
    problems = [p for p in [codename_problem(id)] if p]
    problems += [e.document.problem for e in details.files.values() if isinstance(e.document, BrokenDocument)]
    return problems + files.stray_assets(id)
