# SPDX-License-Identifier: GPL-3.0-or-later
"""Projects on disk: each a folder of the Studio's home, named after its
codename, holding the files of its known parts (model.PARTS), each checked
against its part's schema (schemas.py).

Every folder in the home is a project, except hidden ones (".git", ...) and
links (the Studio's, for agents); files there are ignored (more of the
Studio's links).
The files are the truth: the user, an agent or git may change them directly,
and the Studio follows (see events.py).
"""

from __future__ import annotations

import json
from pathlib import Path

from ..benches import records as bench_records
from . import layout, puzzles, schemas
from .model import (
    ASSETS,
    CHAPTERS,
    CHARACTERS,
    CONVERSATIONS,
    CORE,
    FACTS,
    ITEMS,
    PARTS,
    PLACES,
    PUZZLES,
    ROOMS,
    VERBS,
    BrokenDocument,
    Details,
    Document,
    Entry,
    Part,
    Project,
    assets_problem,
    chapters_problem,
    character_id,
    characters_problem,
    chart_id,
    conversation_id,
    conversations_problem,
    fact_id,
    facts_problem,
    item_id,
    items_problem,
    place_id,
    places_problem,
    room_id,
    rooms_problem,
    sort_key,
    stray_assets,
    verbs_problem,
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

    def documents(self, folder: Path, part: Part) -> dict[str, Document | BrokenDocument]:
        """The files of `part` in a project's folder, by their path from
        it, each broken if it isn't as the part's schema has it. Hidden
        files (an editor's, say) aren't the part's."""
        found = {}
        for path in sorted(folder.glob(part.pattern)):
            name = path.relative_to(folder).as_posix()
            if any(part.startswith(".") for part in name.split("/")):
                continue
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, UnicodeDecodeError, json.JSONDecodeError) as e:
                found[name] = BrokenDocument(f"{name} can't be read: {e}")
                continue
            problem = schemas.problem(part.name, name, data)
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
        a character there isn't are broken, for instance, and so are a
        character related to one there isn't, a place within one there
        isn't, a chapter's puzzles needing an item there isn't, solved at a
        spot there isn't or with a verb the game doesn't have, or leaving
        the chapter's goal out of reach (maniac.projects.puzzles), two
        verbs with one id, a room whose layout leaves it broken
        (maniac.projects.layout), and a file holding an asset that isn't
        there."""
        folder = self.folder(id)
        if folder is None:
            return None
        found = {part: self.documents(folder, part) for part in PARTS}
        characters = {character_id(path) for path in found[CHARACTERS]}
        for path, document in found[CHAPTERS].items():
            if isinstance(document, Document):
                problem = chapters_problem(path, document.data, characters)
                if problem is not None:
                    found[CHAPTERS][path] = BrokenDocument(problem, document.data)
        for path, document in found[CHARACTERS].items():
            if isinstance(document, Document):
                problem = characters_problem(path, document.data, characters)
                if problem is not None:
                    found[CHARACTERS][path] = BrokenDocument(problem, document.data)
        # A place whose file is broken is still there, though where it is isn't known.
        places = {place_id(path): d.data if isinstance(d, Document) else {} for path, d in found[PLACES].items()}
        for path, document in found[PLACES].items():
            if isinstance(document, Document):
                problem = places_problem(path, document.data, places)
                if problem is not None:
                    found[PLACES][path] = BrokenDocument(problem, document.data)
        rooms = {room_id(path): d.data if isinstance(d, Document) else None for path, d in found[ROOMS].items()}
        items = {item_id(path) for path in found[ITEMS]}
        contents = {item_id(path): d.data if isinstance(d, Document) else None for path, d in found[ITEMS].items()}
        for path, document in found[ITEMS].items():
            if isinstance(document, Document):
                problem = items_problem(path, item_id(path), contents)
                if problem is not None:
                    found[ITEMS][path] = BrokenDocument(problem, document.data)
        for path, document in found[ROOMS].items():
            if isinstance(document, Document):
                problem = (rooms_problem(path, document.data, set(places), rooms)
                           or layout.layout_problem(path, document.data, items))
                if problem is not None:
                    found[ROOMS][path] = BrokenDocument(problem, document.data)
        geography = puzzles.Geography(
            {id: {"place": room["place"], "exits": [e["to"] for e in room.get("exits", [])]}
             for id, room in rooms.items() if room is not None},
            {id: place.get("within") for id, place in places.items()})
        things = {"items": items, "characters": characters,
                  "places": set(places), "facts": {fact_id(path) for path in found[FACTS]}, "rooms": set(rooms)}
        for path, document in found[FACTS].items():
            if isinstance(document, Document):
                problem = facts_problem(path, document.data, things)
                if problem is not None:
                    found[FACTS][path] = BrokenDocument(problem, document.data)
        kinds = {fact_id(path): (d.data or {}).get("kind") for path, d in found[FACTS].items()}
        # The chapters' ids in order: none if there are no chapters, unknown if their file is broken.
        chapters = found[CHAPTERS].get(CHAPTERS.pattern)
        chapter_ids = ([] if chapters is None else [c["id"] for c in chapters.data]
                       if isinstance(chapters, Document) else None)
        # The characters the player can play, each holding their own items and having their own verbs.
        protagonists = tuple(sorted(character_id(path) for path, d in found[CHARACTERS].items()
                                    if isinstance(d, Document) and d.data.get("role") == "protagonist"))
        # The game's verbs by id: none if there is no verbs file, unknown if it is broken.
        for path, document in found[VERBS].items():
            if isinstance(document, Document):
                problem = verbs_problem(path, document.data)
                if problem is not None:
                    found[VERBS][path] = BrokenDocument(problem, document.data)
        verbs_file = found[VERBS].get(VERBS.pattern)
        verbs = ({} if verbs_file is None else {v["id"]: v for v in verbs_file.data}
                 if isinstance(verbs_file, Document) else None)
        for path, document in found[CONVERSATIONS].items():
            if isinstance(document, Document):
                problem = conversations_problem(path, document.data, {**things, "verbs": set(verbs or {})})
                if problem is not None:
                    found[CONVERSATIONS][path] = BrokenDocument(problem, document.data)
        conversations = {conversation_id(path): d.data if isinstance(d, Document) else None
                         for path, d in found[CONVERSATIONS].items()}
        charts = {chart_id(path): d.data if isinstance(d, Document) else None for path, d in found[PUZZLES].items()}
        spots = {id: None if room is None else {s["id"]: s for s in room.get("layout", {}).get("spots", [])}
                 for id, room in rooms.items()}
        countable = frozenset(id for id, item in contents.items() if (item or {}).get("countable"))
        shared_items = frozenset(id for id, item in contents.items() if (item or {}).get("shared"))
        points = {id: None if room is None else frozenset(p["id"] for p in room.get("layout", {}).get("points", []))
                  for id, room in rooms.items()}
        problems, mapped = puzzles.analyse(charts, chapter_ids, things, kinds, geography, spots, verbs, countable,
                                           points, protagonists, conversations, shared_items)
        for chapter, problem in problems.items():
            path = f"puzzles/{chapter}.json"
            found[PUZZLES][path] = BrokenDocument(problem, charts[chapter])
        # An event that happens after a while says whether its delay runs during conversations and cutscenes:
        # the director's decision, asked for once the event has a delay.
        for path, document in found[PUZZLES].items():
            delayed = next((e for e in (document.data or {}).get("events", []) if e.get("delay") and "clock" not in e),
                           None)
            if isinstance(document, Document) and delayed:
                found[PUZZLES][path] = BrokenDocument(
                    f"{path}: event {delayed['id']!r} happens after a while: say whether its delay runs during "
                    f"conversations and cutscenes (clock)", document.data)
        assets = self.assets(folder)
        present = set(assets)
        for part in PARTS:
            for path, document in found[part].items():
                if isinstance(document, Document):
                    problem = assets_problem(path, schemas.assets(part.name, document.data), present)
                    if problem is not None:
                        found[part][path] = BrokenDocument(problem, document.data)
        return Details(self.read(folder), {path: Entry(part.name, document) for part in PARTS
                                           for path, document in found[part].items()}, assets, mapped,
                       self.benches(folder))

    def benches(self, folder: Path) -> dict[str, dict]:
        """The benches of the project in `folder`, by name: each one's aspect,
        subject, last record (None before its first run) and whether the
        record is outdated (its files, or the SDK, changed since)."""
        out = {}
        for bench in bench_records.benches(folder):
            record = bench_records.read_record(bench)
            out[bench.name] = {"aspect": bench.aspect, "subject": bench.subject, "record": record,
                               "outdated": record is not None and bench_records.outdated(bench, record)}
        return out

    def bench_folders(self, folder: Path) -> list[Path]:
        """The folders whose changes change the project's benches: benches/ and
        build/benches/ and every folder in them, those there are."""
        roots = [folder / bench_records.BENCHES, folder / bench_records.BUILD]
        return [p for root in roots if root.is_dir() for p in [root, *sorted(d for d in root.rglob("*") if d.is_dir())]]

    def capture(self, id: str, path: str) -> Path | None:
        """The file at `path` (a bench's name, then a file its record names) in
        the project `id`'s captures, or None if it isn't one."""
        folder = self.folder(id)
        if folder is None:
            return None
        for bench in bench_records.benches(folder):
            record = bench_records.read_record(bench)
            if record is None or not path.startswith(bench.name + "/"):
                continue
            name = path[len(bench.name) + 1:]
            if name in {c.get("image") for c in record.get("captures", [])}:
                return bench.out / name
        return None

    def stray_assets(self, id: str) -> list[str]:
        """What is wrong with the files in the project `id`'s assets/ that
        no field holds, while every file of its parts is as its schema has
        it (a file that isn't may hold any of them)."""
        folder = self.folder(id)
        if folder is None:
            return []
        found = {part: self.documents(folder, part) for part in PARTS}
        documents = [(part, d) for part in PARTS for d in found[part].values()]
        if any(isinstance(d, BrokenDocument) for _, d in documents):
            return []
        held = {path for part, d in documents if isinstance(d, Document)
                for _, path in schemas.assets(part.name, d.data)}
        return stray_assets(set(self.assets(folder)), held)

    def part_folders(self, folder: Path) -> list[Path]:
        """The folders in a project's folder where its parts keep files
        (characters/, say), those there are."""
        names = {part.pattern.rpartition("/")[0] for part in PARTS} - {""}
        return [folder / name for name in sorted(names) if (folder / name).is_dir()]

    def all(self) -> list[Project]:
        return sorted((self.read(f) for f in self.folders()), key=sort_key)

    def watched(self) -> list[Path]:
        """Where the list's changes show: the home (projects added and
        removed) and each project's folder (its core, with its title)."""
        return [self.home, *self.folders()]

