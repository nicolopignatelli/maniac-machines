# SPDX-License-Identifier: GPL-3.0-or-later
"""A project: a game made in the Studio.

A project is a folder of the Studio's home, named after its codename: chosen
when the project is made, it never changes, and it is how the API and the
command line refer to the project (its id). Like a studio's codename, it is
not the game's title: the title is a creative decision, part of its core,
and may change, or not be there yet.

What is in a project has known parts (PARTS), each optional, so that a
project can be incomplete at any time and the work can start anywhere: the
files of a part are JSON documents, each checked against the part's schema
(maniac.projects.schemas), and where one refers to another's (a chapter to a
character), against what is there (chapters_problem, characters_problem,
places_problem; maniac.projects.puzzles for the puzzles).

A project's assets (the files its data holds by their path: its images) are
all in its assets/ folder, each a file or a folder of files, and nothing is
there that no field holds; how they are laid out in it is the agent's, by
the assets skill's method.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

CODENAME = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")


@dataclass(frozen=True)
class Project:
    """A project as listed: its id (codename) and its title, if its core
    has one."""
    id: str
    title: str | None = None

    def to_json(self) -> dict:
        return {"id": self.id, "title": self.title}


@dataclass(frozen=True)
class Part:
    """A known part of a project: the files in its folder matching
    `pattern`, each checked against the schema called `name`."""
    name: str
    pattern: str


CORE = Part("core", "core.json")                    # what the game is, in a nutshell: title, premise
STORY = Part("story", "story.json")                 # its story's foundation: outline, world, goal, conflict
CHAPTERS = Part("chapters", "chapters.json")        # the story's chapters, in order
CHARACTERS = Part("character", "characters/*.json")    # one file per character
PLACES = Part("place", "places/*.json")                # one file per place
ROOMS = Part("room", "rooms/*.json")                   # one file per room
ITEMS = Part("item", "items/*.json")                   # one file per item
FACTS = Part("fact", "facts/*.json")                   # one file per fact
PUZZLES = Part("puzzles", "puzzles/*.json")            # one file per chapter: its puzzles
VERBS = Part("verbs", "verbs.json")                 # what the player can do: the game's verbs
CONVERSATIONS = Part("conversation", "conversations/*.json")   # one file per conversation
VISUALS = Part("visuals", "visuals.json")           # how it looks: its visual direction
PARTS = (CORE, STORY, CHAPTERS, CHARACTERS, PLACES, ROOMS, ITEMS, FACTS, PUZZLES, VERBS, CONVERSATIONS, VISUALS)
ASSETS = "assets"


def character_id(path: str) -> str:
    """The id of the character whose file is `path` (characters/ID.json)."""
    return path.removeprefix("characters/").removesuffix(".json")


def place_id(path: str) -> str:
    """The id of the place whose file is `path` (places/ID.json)."""
    return path.removeprefix("places/").removesuffix(".json")


def item_id(path: str) -> str:
    """The id of the item whose file is `path` (items/ID.json)."""
    return path.removeprefix("items/").removesuffix(".json")


def room_id(path: str) -> str:
    """The id of the room whose file is `path` (rooms/ID.json)."""
    return path.removeprefix("rooms/").removesuffix(".json")


OPPOSITE = {"left": "right", "right": "left", "back": "front", "front": "back", "back-left": "front-right",
            "front-right": "back-left", "back-right": "front-left", "front-left": "back-right", "up": "down",
            "down": "up", "travel": "travel"}


def rooms_problem(file: str, room: dict, places: set[str], rooms: dict[str, dict | None]) -> str | None:
    """What is wrong with `room`, the content of `file`, as its schema has
    it, that the schema can't tell: being part of a place the project
    doesn't have (`places`, their ids); an exit to a room it doesn't have
    (`rooms`: every room's content by id, None if its file is broken), or
    to itself; or a way that doesn't agree with the way back: none, where
    it doesn't go one way only, or one on a side that isn't the opposite."""
    id = room_id(file)
    if room["place"] not in places:
        return f"{file}: it is part of {room['place']!r}, which isn't one of the places (places/{room['place']}.json)"
    for exit in room.get("exits", []):
        to = exit["to"]
        if to == id:
            return f"{file}: an exit leads to the room itself"
        if to not in rooms:
            return f"{file}: an exit leads to {to!r}, which isn't one of the rooms (rooms/{to}.json)"
        if rooms[to] is None or exit.get("one_way") or "side" not in exit:
            continue
        back = [e for e in rooms[to].get("exits", []) if e["to"] == id]
        if not back:
            return (f"{file}: the way {exit['side']} to {to!r} has no way back from there: give it one, "
                    f"or say it goes one way only (one_way)")
        sides = {e.get("side") for e in back}
        if OPPOSITE[exit["side"]] not in sides and None not in sides:
            return (f"{file}: the way {exit['side']} to {to!r} comes back {' or '.join(sorted(sides))}, "
                    f"not {OPPOSITE[exit['side']]}: ways agree on opposite sides")
    return None


def conversation_id(path: str) -> str:
    """The id of the conversation whose file is `path` (conversations/ID.json)."""
    return path.removeprefix("conversations/").removesuffix(".json")


def conversations_problem(file: str, conversation: dict, things: dict[str, set[str]]) -> str | None:
    """What is wrong with a conversation, as its schema has it, that the
    schema can't tell: a character the project doesn't have (`things`: the
    ids of the items, places, characters, facts and verbs, by kind), two
    nodes or two choices with one id, an opening or a choice leading to a
    node it doesn't have, a choice offered after one it doesn't have, a
    line said by someone not in it, a need for something the project
    doesn't have, or no say of which of its characters must be there."""
    talking = set(conversation["characters"])
    for character in conversation["characters"]:
        if character not in things["characters"]:
            return f"{file}: it is with {character!r}, who isn't one of the characters (characters/{character}.json)"
    nodes, choices = set(), set()
    for node in conversation["nodes"]:
        if node["id"] in nodes:
            return f"{file}: two nodes are called {node['id']!r}"
        nodes.add(node["id"])
        for choice in node.get("choices", []):
            if choice["id"] in choices:
                return f"{file}: two choices are called {choice['id']!r}"
            choices.add(choice["id"])
    if conversation["opening"] not in nodes:
        return f"{file}: it opens at {conversation['opening']!r}, which isn't one of its nodes"

    def wanting(needs: dict | None) -> str | None:
        for kind in ("items", "places", "characters", "facts", "verbs"):
            for entry in (needs or {}).get(kind, []):
                id = entry["id"] if isinstance(entry, dict) else entry
                if id not in things.get(kind, set()):
                    return f"the {kind[:-1]} {id!r}, which isn't one of the {kind}"
        return None

    held = wanting(conversation.get("held"))
    if held is not None:
        return f"{file}: it is held when there is {held}"
    present = {e["id"] if isinstance(e, dict) else e for e in (conversation.get("held") or {}).get("characters", [])}
    if not present & talking:
        return (f"{file}: it doesn't say which of its characters must be there for it to be held: name them in "
                f"what it needs (held, characters)")
    for node in conversation["nodes"]:
        said = list(node.get("lines", [])) + list(node.get("exhausted", []))
        for choice in node.get("choices", []):
            said += choice.get("reply", [])
            if choice.get("then") not in (None, "back", "end") and choice["then"] not in nodes:
                return f"{file}: the choice {choice['id']!r} leads to {choice['then']!r}, which isn't one of its nodes"
            for before in choice.get("offered", {}).get("after", []):
                if before not in choices:
                    return (f"{file}: the choice {choice['id']!r} is offered after {before!r}, which isn't one of its "
                            f"choices")
            needed = wanting(choice.get("offered", {}).get("needs"))
            if needed is not None:
                return f"{file}: the choice {choice['id']!r} is offered when there is {needed}"
        for line in said:
            if line["by"] != "player" and line["by"] not in talking:
                return (f"{file}: a line in {node['id']!r} is said by {line['by']!r}, who isn't in it: one of its "
                        f"characters, or the player")
            needed = wanting(line.get("needs"))
            if needed is not None:
                return f"{file}: a line in {node['id']!r} is said when there is {needed}"
    return None


def fact_id(path: str) -> str:
    """The id of the fact whose file is `path` (facts/ID.json)."""
    return path.removeprefix("facts/").removesuffix(".json")


def facts_problem(file: str, fact: dict, things: dict[str, set[str]]) -> str | None:
    """What is wrong with `fact`, the content of `file`, as its schema has
    it, that the schema can't tell: being about a character, a place or an
    item the project doesn't have (`things`: their ids, by kind), or about
    what its kind can't be about: a mind is about a character, a state
    about a place, an item or a character (what they wear, what they have
    become)."""
    about = fact.get("about", {})
    for kind, folder in (("character", "characters"), ("place", "places"), ("item", "items")):
        if kind in about and about[kind] not in things[folder]:
            return (f"{file}: it is about {about[kind]!r}, which isn't one of the {folder} "
                    f"({folder}/{about[kind]}.json)")
    kind = fact.get("kind")
    if kind == "mind" and "character" not in about:
        return f"{file}: it is a mind, so it is about a character: say which (about.character)"
    if kind == "state" and not ({"place", "item", "character"} & about.keys()):
        return (f"{file}: it is a state, so it is about a place, an item or a character: say which (about.place, "
                f"about.item, about.character)")
    return None


def chart_id(path: str) -> str:
    """The id of the chapter whose puzzles are in `path` (puzzles/ID.json)."""
    return path.removeprefix("puzzles/").removesuffix(".json")


def items_problem(file: str, id: str, items: dict[str, dict | None]) -> str | None:
    """What is wrong with an item, as its schema has it, that the schema
    can't tell: being another form (form_of) of an item there isn't, or of
    itself, through however many forms. `items` holds each item's content
    by id (None if its file is broken)."""
    seen = [id]
    form_of = (items.get(id) or {}).get("form_of")
    while form_of is not None:
        if form_of not in items:
            return f"{file}: it is a form of {form_of!r}, which isn't one of the items (items/{form_of}.json)"
        if form_of in seen:
            through = " of ".join(repr(i) for i in seen[1:])
            return f"{file}: it is a form of itself" + (f", through {through}" if through else "")
        seen.append(form_of)
        form_of = (items[form_of] or {}).get("form_of")
    return None


def characters_problem(file: str, character: dict, characters: set[str]) -> str | None:
    """What is wrong with `character`, the content of `file`, as its schema
    has it, that the schema can't tell: a relationship with a character the
    project doesn't have (`characters`, their ids), with itself, or with one
    character twice."""
    id, seen = character_id(file), set()
    for relationship in character.get("relationships", []):
        other = relationship["character"]
        if other == id:
            return f"{file}: it has a relationship with itself"
        if other in seen:
            return f"{file}: it has two relationships with {other!r}"
        if other not in characters:
            return (f"{file}: it has a relationship with {other!r}, who isn't one of the characters "
                    f"(characters/{other}.json)")
        seen.add(other)
    return None


def places_problem(file: str, place: dict, places: dict[str, dict]) -> str | None:
    """What is wrong with `place`, the content of `file`, as its schema has
    it, that the schema can't tell: being within a place the project
    doesn't have, or within itself, directly or through the places it is
    in (`places`: every place's content, by its id). A place within a loop
    it isn't part of is fine: the loop's places tell of it."""
    id, within = place_id(file), place.get("within")
    seen = [id]
    while within is not None:
        if within not in places:
            return f"{file}: it is within {within!r}, which isn't one of the places (places/{within}.json)"
        if within in seen[1:]:
            return None
        if within == id:
            through = " in ".join(repr(p) for p in seen[1:])
            return f"{file}: it is within itself" + (f", through {through}" if through else "")
        seen.append(within)
        within = places[within].get("within")
    return None


def chapters_problem(file: str, chapters: list[dict], characters: set[str]) -> str | None:
    """What is wrong with the chapters, as their schema has them, that the
    schema can't tell: two chapters with one id, or a chapter advancing the
    arc of a character the project doesn't have (`characters`, their ids).
    One problem at a time, as the schema's."""
    seen = set()
    for chapter in chapters:
        id = chapter["id"]
        if id in seen:
            return f"{file}: two chapters are called {id!r}"
        seen.add(id)
        arc = chapter.get("character_arc")
        if arc is not None and arc not in characters:
            return (f"{file}: chapter {id!r} advances the arc of {arc!r}, who isn't one of the characters "
                    f"(characters/{arc}.json)")
    return None


def verbs_problem(file: str, verbs: list[dict]) -> str | None:
    """What is wrong with the verbs, as their schema has them, that the
    schema can't tell: two verbs with one id, or a verb that takes an item
    without saying in which order its two things go (order)."""
    seen = set()
    for verb in verbs:
        if verb["id"] in seen:
            return f"{file}: two verbs are called {verb['id']!r}"
        seen.add(verb["id"])
        if verb.get("preposition") and "order" not in verb:
            return (f"{file}: the verb {verb['id']!r} takes an item: say whether using one thing with another works "
                    f"in either order or only as said (order)")
    return None


def holds(asset: str, path: str) -> bool:
    """Whether the asset `asset` (a file, or a folder of files) holds the
    file at `path`."""
    return path == asset or path.startswith(f"{asset}/")


def assets_problem(file: str, assets: list[tuple[tuple[str, ...], str]], present: set[str]) -> str | None:
    """What is wrong with the assets `file` holds (where each is, its path),
    that its schema can't tell: an asset that isn't there, as a file or a
    folder with files in it (`present`: the files in assets/). One problem
    at a time, as the schema's."""
    for where, asset in assets:
        if not any(holds(asset, path) for path in present):
            return f"{file}: {'.'.join(where)} is {asset!r}, which isn't there"
    return None


def stray_assets(present: set[str], held: set[str]) -> list[str]:
    """What is wrong with the files in assets/ (`present`) that no asset
    the project's data holds (`held`) holds."""
    return [f"{path}: no field holds it" for path in sorted(present)
            if not any(holds(asset, path) for asset in held)]


@dataclass(frozen=True)
class Document:
    """A file of a part, as its schema has it: an object, or a list (the
    chapters)."""
    data: dict | list

    def to_json(self) -> dict:
        return {"data": self.data}


@dataclass(frozen=True)
class BrokenDocument:
    """A file of a part with a problem: one that can't be read or isn't as
    its schema has it, or one that is but is at odds with the rest of the
    project (a chapter's puzzles with a dead end, say), whose content is
    kept as `data`, for it can still be shown."""
    problem: str
    data: object = None

    def to_json(self) -> dict:
        return {"problem": self.problem, **({} if self.data is None else {"data": self.data})}


@dataclass(frozen=True)
class Entry:
    """A file of a project, with the part it belongs to."""
    part: str
    document: Document | BrokenDocument

    def to_json(self) -> dict:
        return {"part": self.part, **self.document.to_json()}


@dataclass(frozen=True)
class Details:
    """A project with what is in it: the files of its parts, and the files
    in its assets/ with their versions (which change whenever a file does),
    each by its path in its folder; its puzzles' map; and its benches, by
    name, each with its aspect, subject, last record (maniac.benches.records,
    None before its first run) and whether that is outdated."""
    project: Project
    files: dict[str, Entry]
    assets: dict[str, str]
    puzzles: dict = field(default_factory=lambda: {"chapters": []})   # their map (maniac.projects.puzzles)
    benches: dict = field(default_factory=dict)

    def to_json(self) -> dict:
        return {"project": self.project.to_json(), "files": {path: e.to_json() for path, e in self.files.items()},
                "assets": self.assets, "puzzles": self.puzzles, "benches": self.benches}


def codename_problem(codename: str) -> str | None:
    """What is wrong with `codename`, or None: a codename is lowercase ASCII
    letters and digits, in words joined by "-", safe as a folder's name on
    any file system and in an address."""
    if CODENAME.fullmatch(codename):
        return None
    return (f"the folder's name {codename!r} won't do as a codename: use lowercase letters a-z, digits "
            "and single hyphens between them (night-shift)")


def sort_key(p: Project) -> tuple:
    """Projects by title, or by codename until they have one."""
    return ((p.title or p.id).casefold(), p.id)


@dataclass(frozen=True)
class Change:
    """How one project in the list changed: "added", "changed" or "removed"."""
    kind: str
    id: str
    project: Project | None   # None when removed

    @property
    def event(self) -> str:
        return f"project.{self.kind}"

    def to_json(self) -> dict:
        return {"id": self.id} if self.project is None else {"project": self.project.to_json()}


def changes(before: dict[str, Project], after: dict[str, Project]) -> list[Change]:
    """What changed between two states of the list, each keyed by id: projects
    added, changed (their title) and removed, in id order."""
    out = []
    for pid in sorted(before.keys() | after.keys()):
        old, new = before.get(pid), after.get(pid)
        if old is None:
            out.append(Change("added", pid, new))
        elif new is None:
            out.append(Change("removed", pid, None))
        elif old != new:
            out.append(Change("changed", pid, new))
    return out
