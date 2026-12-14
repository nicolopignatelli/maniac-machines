# SPDX-License-Identifier: GPL-3.0-or-later
"""Projects on disk: each a folder of the Studio's home, named after its
codename, holding the files of its known places (model.PLACES), each checked
against its place's schema (schemas.py).

Every folder in the home is a project, except hidden ones (".git", ...) and
links (the Studio's, for agents); files there are ignored (more of the
Studio's links).
The files are the truth: the user, an agent or git may change them directly,
and the Studio follows (see events.py).
"""

from __future__ import annotations

import json
from pathlib import Path

from . import schemas
from .model import (
    ASSETS,
    CHAPTERS,
    CHARACTERS,
    CORE,
    PLACES,
    BrokenDocument,
    Details,
    Document,
    Entry,
    Place,
    Project,
    assets_problem,
    chapters_problem,
    character_id,
    sort_key,
    stray_assets,
)


class ProjectFiles:
    """The projects in one Studio home."""

    def __init__(self, home: Path):
        self.home = home

    def folders(self) -> list[Path]:
        if not self.home.is_dir():
            return []
        return sorted(p for p in self.home.iterdir()
                      if p.is_dir() and not p.is_symlink() and not p.name.startswith("."))

    def read(self, folder: Path) -> Project:
        """The project in `folder`, with its title if its core has one."""
        core = self.documents(folder, CORE).get(CORE.pattern)
        title = core.data.get("title") if isinstance(core, Document) else None
        return Project(folder.name, title or None)

    def folder(self, id: str) -> Path | None:
        """The folder of the project `id`, or None if there is none: an id
        finds only a project's folder (never a hidden folder, a file or a
        path elsewhere)."""
        return next((f for f in self.folders() if f.name == id), None)

    def documents(self, folder: Path, place: Place) -> dict[str, Document | BrokenDocument]:
        """The files of `place` in a project's folder, by their path from
        it, each broken if it isn't as the place's schema has it. Hidden
        files (an editor's, say) aren't the place's."""
        found = {}
        for path in sorted(folder.glob(place.pattern)):
            name = path.relative_to(folder).as_posix()
            if any(part.startswith(".") for part in name.split("/")):
                continue
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, UnicodeDecodeError, json.JSONDecodeError) as e:
                found[name] = BrokenDocument(f"{name} can't be read: {e}")
                continue
            problem = schemas.problem(place.name, name, data)
            found[name] = Document(data) if problem is None else BrokenDocument(problem)
        return found

    def assets(self, folder: Path) -> dict[str, str]:
        """The files in a project's assets/ folder, at any depth, by their
        path from the project's folder, with their versions: hidden ones
        and links aside (a link could lead out of the project)."""
        root = folder / ASSETS
        if not root.is_dir():
            return {}
        found = {}
        for path in root.rglob("*"):
            name = path.relative_to(folder)
            if path.is_symlink() or not path.is_file() or any(part.startswith(".") for part in name.parts):
                continue
            stat = path.stat()
            found[name.as_posix()] = f"{stat.st_mtime_ns}-{stat.st_size}"
        return found

    def asset(self, id: str, path: str) -> Path | None:
        """The file at `path` in the project `id`'s assets/, or None if it
        isn't one (see assets)."""
        folder = self.folder(id)
        if folder is None or path not in self.assets(folder):
            return None
        return folder / path

    def asset_folders(self, folder: Path) -> list[Path]:
        """A project's assets/ folder and every folder in it, those there
        are, hidden ones and links aside."""
        root = folder / ASSETS
        if not root.is_dir() or root.is_symlink():
            return []
        return [root, *sorted(p for p in root.rglob("*") if p.is_dir() and not p.is_symlink()
                              and not any(part.startswith(".") for part in p.relative_to(folder).parts))]

    def details(self, id: str) -> Details | None:
        """The project `id` with what is in it, or None if there is none.
        Its files are checked against their schemas, then against each
        other and against what is in assets/: chapters advancing the arc of
        a character there isn't are broken, for instance, and so is a file
        holding an asset that isn't where it goes, or isn't there."""
        folder = self.folder(id)
        if folder is None:
            return None
        found = {place: self.documents(folder, place) for place in PLACES}
        characters = {character_id(path) for path in found[CHARACTERS]}
        for path, document in found[CHAPTERS].items():
            if isinstance(document, Document):
                problem = chapters_problem(path, document.data, characters)
                if problem is not None:
                    found[CHAPTERS][path] = BrokenDocument(problem)
        assets = self.assets(folder)
        present = set(assets)
        for place in PLACES:
            for path, document in found[place].items():
                if isinstance(document, Document):
                    problem = assets_problem(path, schemas.assets(place.name, document.data), present)
                    if problem is not None:
                        found[place][path] = BrokenDocument(problem)
        return Details(self.read(folder), {path: Entry(place.name, document) for place in PLACES
                                           for path, document in found[place].items()}, assets)

    def stray_assets(self, id: str) -> list[str]:
        """What is wrong with the files in the project `id`'s assets/ that
        no field holds, while every file of its places is as its schema has
        it (a file that isn't may hold any of them)."""
        folder = self.folder(id)
        if folder is None:
            return []
        found = {place: self.documents(folder, place) for place in PLACES}
        documents = [(place, d) for place in PLACES for d in found[place].values()]
        if any(isinstance(d, BrokenDocument) for _, d in documents):
            return []
        held = {path for place, d in documents if isinstance(d, Document)
                for _, path in schemas.assets(place.name, d.data)}
        return stray_assets(set(self.assets(folder)), held)

    def place_folders(self, folder: Path) -> list[Path]:
        """The folders in a project's folder where its places keep files
        (characters/, say), those there are."""
        names = {place.pattern.rpartition("/")[0] for place in PLACES} - {""}
        return [folder / name for name in sorted(names) if (folder / name).is_dir()]

    def all(self) -> list[Project]:
        return sorted((self.read(f) for f in self.folders()), key=sort_key)

    def watched(self) -> list[Path]:
        """Where the list's changes show: the home (projects added and
        removed) and each project's folder (its core, with its title)."""
        return [self.home, *self.folders()]

