# SPDX-License-Identifier: GPL-3.0-or-later
"""The projects' use cases, shared by the HTTP API and the command line."""

from __future__ import annotations

from .files import ProjectFiles
from .model import Details, Listed, Project, check_unique, clean_name, new_id


def list_projects(files: ProjectFiles) -> list[Listed]:
    """Every project, by name; broken ones last."""
    return files.all()


def open_project(files: ProjectFiles, id: str) -> Details | None:
    """The project `id` with what is in it, or None if there is none."""
    return files.details(id)


def create_project(files: ProjectFiles, name: str) -> Project:
    """A new, empty project. InvalidName or NameTaken if the name won't do."""
    name = clean_name(name)
    # Creating checks the names and ids there are, then claims one: one
    # creation at a time, so two can't both pass the check.
    with files.lock():
        projects = files.all()
        check_unique(name, projects)
        project = Project(new_id(name, files.taken()), name)
        files.create(project)
    return project
