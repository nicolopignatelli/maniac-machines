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
    chapters_problem,
    character_id,
    sort_key,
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

    def details(self, id: str) -> Details | None:
        """The project `id` with what is in it, or None if there is none.
        Its files are checked against their schemas, then against each
        other: chapters advancing the arc of a character there isn't are
        broken, for instance."""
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
        return Details(self.read(folder), {path: Entry(place.name, document) for place in PLACES
                                           for path, document in found[place].items()})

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

