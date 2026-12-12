# SPDX-License-Identifier: GPL-3.0-or-later
"""Projects on disk: each a folder of the Studio's home, named after its id,
with a manifest, project.json:

    {"name": "The Lost Lighthouse"}

and, when it has one, its concept: concept.md, in Markdown.

Every folder in the home is a project, except hidden ones (".git", ...); files
there are ignored (the links the Studio puts there for agents, its lock).
The files are the truth: the user, an agent or git may change them directly,
and the Studio follows (see events.py).
"""

from __future__ import annotations

import contextlib
import fcntl
import json
import os
import secrets
import shutil
from pathlib import Path

from .model import BrokenConcept, BrokenProject, Concept, Details, Listed, Project, sort_key

MANIFEST = "project.json"
CONCEPT = "concept.md"
LOCK = ".lock"   # held while projects are created, by every process (the server, the CLI)


class ProjectFiles:
    """The projects in one Studio home."""

    def __init__(self, home: Path):
        self.home = home

    def folders(self) -> list[Path]:
        if not self.home.is_dir():
            return []
        return sorted(p for p in self.home.iterdir() if p.is_dir() and not p.name.startswith("."))

    def read(self, folder: Path) -> Listed:
        try:
            data = json.loads((folder / MANIFEST).read_text(encoding="utf-8"))
        except FileNotFoundError:
            return BrokenProject(folder.name, f"{MANIFEST} is missing")
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as e:
            return BrokenProject(folder.name, f"{MANIFEST} can't be read: {e}")
        name = data.get("name") if isinstance(data, dict) else None
        if not isinstance(name, str) or not name.strip():
            return BrokenProject(folder.name, f"{MANIFEST} has no name")
        return Project(folder.name, name)

    def folder(self, id: str) -> Path | None:
        """The folder of the project `id`, or None if there is none: an id
        finds only a project's folder (never a hidden folder, a file or a
        path elsewhere)."""
        return next((f for f in self.folders() if f.name == id), None)

    def concept(self, folder: Path) -> Concept | BrokenConcept | None:
        try:
            return Concept((folder / CONCEPT).read_text(encoding="utf-8"))
        except FileNotFoundError:
            return None
        except (OSError, UnicodeDecodeError) as e:
            return BrokenConcept(f"{CONCEPT} can't be read: {e}")

    def details(self, id: str) -> Details | None:
        """The project `id` with what is in it, or None if there is none."""
        folder = self.folder(id)
        return None if folder is None else Details(self.read(folder), self.concept(folder))

    def taken(self) -> set[str]:
        """The names a new project's folder can't have: everything in the home,
        lowercase (ids are), as file systems may ignore case."""
        return {p.name.casefold() for p in self.home.iterdir()} if self.home.is_dir() else set()

    def all(self) -> list[Listed]:
        return sorted((self.read(f) for f in self.folders()), key=sort_key)

    def create(self, project: Project) -> None:
        """The project's folder, with its manifest. FileExistsError if the
        folder exists. It appears whole: made under a hidden name, then
        renamed, so nobody watching sees a folder without its manifest."""
        self.home.mkdir(parents=True, exist_ok=True)
        folder = self.home / project.id
        if folder.exists():
            raise FileExistsError(folder)
        making = self.home / f".{project.id}.{secrets.token_hex(4)}.new"
        making.mkdir()
        try:
            write_json(making / MANIFEST, {"name": project.name})
            os.rename(making, folder)
        except BaseException:
            shutil.rmtree(making, ignore_errors=True)
            raise

    @contextlib.contextmanager
    def lock(self):
        """The home to oneself, among every process and thread that takes
        it: for changes whose rules depend on the other projects."""
        self.home.mkdir(parents=True, exist_ok=True)
        with open(self.home / LOCK, "a") as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(f, fcntl.LOCK_UN)

    def watched(self) -> list[Path]:
        """Where the list's changes show: the home (projects added and
        removed) and each project's folder (its manifest)."""
        return [self.home, *self.folders()]


def write_json(path: Path, data: dict) -> None:
    """`path` replaced whole: written aside under a hidden name, then renamed."""
    tmp = path.with_name(f".{path.name}.{secrets.token_hex(4)}.tmp")
    try:
        with open(tmp, "x", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
            f.write("\n")
        os.replace(tmp, path)
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise
