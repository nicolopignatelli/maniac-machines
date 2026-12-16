# SPDX-License-Identifier: GPL-3.0-or-later
"""A project's puzzles, chapter by chapter (puzzles.schema.json), checked
against each other and against what is in the project, and mapped over the
story.

Each chapter's chart (puzzles/CHAPTER.json) has a start, which changes what
is so when the chapter begins, its puzzles, each needing things to be so and
making things so or no longer so, and a goal, the puzzle that completes the
chapter. What can be so is an item held, a place open, a character there, a
fact true (facts/ID.json) or a verb the player has (verbs.json): a
condition, (kind, id). The game begins with the verbs the player has from
the start. A puzzle that says how it is solved (its solved_by: a verb done
to a spot of a room's layout or to an item carried) needs its verb. Where
a chapter's start names the room it begins in, a place a puzzle needs must
also be reachable from there: one of its rooms (rooms/ID.json), or of the
places within it, reached through exits into rooms whose place is open
(Geography); so must the room of a spot a puzzle is solved at, or, without
a room to begin in, its place must be open. Nothing is so that nothing made so, and what has
been learned or has happened (a fact of the kind knowledge or event) is
never taken back.

Charts are checked first for what they refer to, then played: every order
the player could solve a chapter's puzzles in is tried, from every way the
chapters before it can end, the way the solver tries a built game's moves.
A puzzle that can never be solved, a chapter whose goal can't be reached
and an order of play that leaves the goal out of reach (a dead end) are
problems of the chart they are in. A chapter's ways of ending are where the
next chapter starts from; after a chapter without a goal, or one with a
problem, where the later ones start from isn't known, and they aren't
played.

The same play makes the puzzles' map (analyse), for the app and for agents:
chapter by chapter, each puzzle with what it comes after and how it is
solved, each condition with whether it is so when the chapter starts and
ends and what makes it so, needs it and takes it, and each room with whether
it can be reached when the chapter starts and ends. `maniac puzzles --help`
says its shape, for the agents who read it.
"""

from __future__ import annotations

from collections import deque
from collections.abc import Mapping
from itertools import combinations, product
from types import MappingProxyType

KINDS = ("items", "places", "characters", "facts", "verbs", "lying", "playable")
NAMES = {"items": "item", "places": "place", "characters": "character", "facts": "fact", "verbs": "verb",
         "lying": "item lying at", "playable": "protagonist playable", "positions": "character at"}
POSITIONS = "positions"   # where a character is: ("positions", "CHARACTER@ROOM/POINT" or "CHARACTER@with/LEADER")
# Who holds what and who has which verb: ("holds", "HOLDER:ITEM"), ("has", "PROTAGONIST:VERB"); an item held, or a
# verb had, by anyone is so as well, ("items", ITEM) and ("verbs", VERB). A holder is a protagonist, the protagonists
# who can meet, together ("ANN+BO"), or all of them, for what they hold in common.
HOLDS, HAS = "holds", "has"
NAMES.update({HOLDS: "item held by", HAS: "verb had by"})
COUNTS = "counts"   # what is so, inside the play only: how many of a countable item a holder has, above one
NOBODY = "*"        # the protagonist of a game that has none yet: whoever the player plays
CHANGES = ("needs", "gives", "takes")
LASTING = {"knowledge": "what has been learned stays learned", "event": "what has happened stays happened"}
LIMIT = 20_000   # the most situations one chart's play may reach before the check gives up on it

Condition = tuple[str, str]
State = frozenset[Condition]
Amounts = dict[Condition, int]


def amounts(changes: dict | None) -> Amounts:
    """The conditions a puzzle's (or a start's) needs, gives or takes, each
    with how many: of a countable item, as many as it says; one otherwise."""
    found = {}
    for kind in KINDS:
        for entry in (changes or {}).get(kind, []):
            if isinstance(entry, dict):
                found[kind, entry["id"]] = entry.get("count", 1)
                if "room" in entry:   # a character there at a point of a room
                    found[POSITIONS, f"{entry['id']}@{entry['room']}/{entry['point']}"] = 1
            else:
                found[kind, entry] = 1
    return found


def conditions(changes: dict | None) -> State:
    """The conditions a puzzle's (or a start's) needs, gives or takes."""
    return frozenset(amounts(changes))


def needs_of(puzzle: dict, conversations: Mapping[str, dict | None] | None = None) -> Amounts:
    """What a puzzle needs: what it says it needs, and the verb it is solved
    with and the character it is solved on; or, solved by a choice said in
    a conversation (of `conversations`, by id), what the conversation needs
    to be held (who must be there among it) and the choice to be offered."""
    needs = amounts(puzzle.get("needs"))
    solved = puzzle.get("solved_by", {})
    if "verb" in solved:
        needs.setdefault(("verbs", solved["verb"]), 1)
    if "character" in solved.get("on", {}):
        needs.setdefault(("characters", solved["on"]["character"]), 1)
    if "say" in solved:
        conversation, said = conversation_of(solved["say"], conversations)
        for condition, n in {**amounts((conversation or {}).get("held")),
                             **amounts((said or {}).get("offered", {}).get("needs"))}.items():
            needs[condition] = max(n, needs.get(condition, 0))
    return needs


def conversation_of(say: str, conversations: Mapping[str, dict | None] | None) -> tuple[dict | None, dict | None]:
    """The conversation and the choice a puzzle is solved by saying (CONVERSATION/CHOICE), each None if not there."""
    id, choice = say.split("/", 1)
    conversation = (conversations or {}).get(id)
    said = next((c for node in (conversation or {}).get("nodes", []) for c in node.get("choices", [])
                 if c["id"] == choice), None)
    return conversation, said


def own(changes: Amounts, who: str, caps: Mapping[str, int], to: Mapping[Condition, str] | None = None,
        holder: str | None = None, common: str | None = None, shared_items: frozenset[str] = frozenset()) -> Amounts:
    """`changes` made by, or for, the protagonist `who`: the items are their
    holder's (`holder`: who holds them, by default `who`), those held in
    common (`shared_items`) all the protagonists' (`common`), and an item or
    a verb given to another (`to`, by condition) that one's; the verbs are
    theirs."""
    owned = {}
    for (kind, id), n in changes.items():
        named_to = (to or {}).get((kind, id))
        if kind == "items":
            owner = common if id in shared_items else named_to[0] if named_to else holder or who
            owned[HOLDS, f"{owner}:{id}"] = n
        elif kind == "verbs":
            for owner in named_to or (who,):
                owned[HAS, f"{owner}:{id}"] = n
        else:
            owned[kind, id] = n
    return owned


def recipients(changes: dict | None) -> dict[Condition, tuple[str, ...]]:
    """Who each item or verb given to protagonists by name goes to (its `to`: one, or for a verb, several), by
    condition."""
    return {(kind, e["id"]): (e["to"],) if isinstance(e["to"], str) else tuple(e["to"])
            for kind in ("items", "verbs") for e in (changes or {}).get(kind, []) if isinstance(e, dict) and "to" in e}


def shared(state: State) -> State:
    """`state` with what anyone holds or has so as well."""
    held = {id.split(":", 1)[1] for kind, id in state if kind == HOLDS}
    had = {id.split(":", 1)[1] for kind, id in state if kind == HAS}
    kept = {c for c in state if c[0] not in ("items", "verbs")}
    return frozenset(kept | {("items", id) for id in held} | {("verbs", id) for id in had})


def follows(state: State, character: str) -> str | None:
    """The room a character is in, in `state`: the one they stand in, or the
    room of whoever they follow ("CHARACTER@with/LEADER"); None if they
    aren't placed."""
    seen = set()
    while character not in seen:
        seen.add(character)
        prefix = f"{character}@"
        at = next((id[len(prefix):] for kind, id in state if kind == POSITIONS and id.startswith(prefix)), None)
        if at is None:
            return None
        place, rest = at.split("/", 1)
        if place != "with":
            return place
        character = rest
    return None


def position(state: State, character: str) -> tuple[str, str] | None:
    """Where a character is in `state`: (room, point), or None."""
    prefix = f"{character}@"
    at = next((id[len(prefix):] for kind, id in state if kind == POSITIONS and id.startswith(prefix)), None)
    if at is None:
        return None
    room, point = at.split("/", 1)
    return room, point


def count(state: State, key: str) -> int:
    """How many of an item a holder has in `state`, by HOLDER:ITEM."""
    if (HOLDS, key) not in state:
        return 0
    prefix = f"{key}="
    return next((int(id[len(prefix):]) for kind, id in state if kind == COUNTS and id.startswith(prefix)), 1)


def item_of(key: str) -> str:
    return key.split(":", 1)[1]


def holds(state: State, needs: Amounts, caps: Mapping[str, int]) -> bool:
    """Whether all of `needs` is so in `state`: at least as many of a countable item (`caps`, by id), held by its
    holder, or by anyone where no holder is said."""
    def enough(kind: str, id: str, n: int) -> bool:
        if kind == HOLDS and item_of(id) in caps:
            return count(state, id) >= n
        if kind == "items" and id in caps:
            return sum(count(state, held) for k, held in state if k == HOLDS and item_of(held) == id) >= n
        return (kind, id) in state
    return all(enough(kind, id, n) for (kind, id), n in needs.items())


def changed(state: State, adds: Amounts, removes: Amounts, caps: Mapping[str, int]) -> State:
    """`state` once `removes` is no longer so and `adds` is: a holder's
    number of a countable item goes down and up by as many, between none
    and its cap; an item taken with no holder said is taken from whoever
    holds it; a character is in one place at a time, and nowhere once gone."""
    new = set(state)

    def moved(character: str) -> None:
        new.difference_update({c for c in new if c[0] == POSITIONS and c[1].startswith(f"{character}@")})

    def counted(key: str, n: int) -> None:
        new.difference_update({(HOLDS, key)} | {c for c in new if c[0] == COUNTS and c[1].startswith(f"{key}=")})
        if n >= 1:
            new.add((HOLDS, key))
        if n > 1:
            new.add((COUNTS, f"{key}={n}"))

    for (kind, id), n in removes.items():
        if kind == HOLDS and item_of(id) in caps:
            counted(id, max(0, count(frozenset(new), id) - n))
        elif kind == "items":   # from whoever holds it
            for key in [k for c, k in new if c == HOLDS and item_of(k) == id]:
                counted(key, max(0, count(frozenset(new), key) - n) if id in caps else 0)
        elif kind == "verbs":   # from whoever has it
            new.difference_update({(HAS, k) for c, k in new if c == HAS and item_of(k) == id})
            new.discard((kind, id))
        else:
            new.discard((kind, id))
            if kind == "characters":
                moved(id)
    for (kind, id), n in adds.items():
        if kind == HOLDS and item_of(id) in caps:
            counted(id, min(caps[item_of(id)], count(frozenset(new), id) + n))
        else:
            if kind == POSITIONS:
                moved(id.split("@", 1)[0])
            new.add((kind, id))
    return frozenset(new)


def splits(n: int, k: int) -> list[tuple[int, ...]]:
    """Every way of sharing out n among k, in order."""
    if k == 1:
        return [(n,)]
    return [(first, *rest) for first in range(n + 1) for rest in splits(n - first, k - 1)]


def unnamed(condition: Condition) -> bool:
    """Whether a condition is about the unnamed protagonist of a game that has none yet."""
    kind, id = condition
    return (kind == "playable" and id == NOBODY) or (kind in (HOLDS, HAS) and id.startswith(f"{NOBODY}:"))


def named(condition: Condition) -> str:
    kind, id = condition
    return f"the {NAMES[kind]} {id!r}"


def file(chapter: str) -> str:
    return f"puzzles/{chapter}.json"


def how(states, condition: Condition) -> str | None:
    """Whether `condition` is so in all of `states`, some or none (None if they aren't known)."""
    if states is None:
        return None
    holding = [condition in state for state in states]
    return "always" if holding and all(holding) else "some" if any(holding) else "never"


class Geography:
    """The project's rooms, each with its place and the rooms its exits
    lead to, and the places' nesting (each place's id, with the place it is
    within, or None): where the player can go."""

    def __init__(self, rooms: dict[str, dict], within: dict[str, str | None]):
        self.rooms = rooms
        self.within = within
        self.reached: dict = {}

    def inside(self, place: str, container: str) -> bool:
        """Whether `place` is `container` or within it, however deep."""
        seen = set()
        while place is not None and place not in seen:
            if place == container:
                return True
            seen.add(place)
            place = self.within.get(place)
        return False

    def reach(self, start: str | None, state: State) -> frozenset[str]:
        """The rooms that can be reached in `state` from the room `start`:
        through exits, into rooms whose place is open. Without a start, the
        rooms whose place is open."""
        if (start, state) not in self.reached:
            open_ = {id for kind, id in state if kind == "places"}
            if start is None:
                found = {r for r, room in self.rooms.items() if room["place"] in open_}
            else:
                found = {start} if self.rooms.get(start, {}).get("place") in open_ else set()
                queue = deque(found)
                while queue:
                    for to in self.rooms[queue.popleft()]["exits"]:
                        if to in self.rooms and to not in found and self.rooms[to]["place"] in open_:
                            found.add(to)
                            queue.append(to)
            self.reached[start, state] = frozenset(found)
        return self.reached[start, state]

    def reachable(self, start: str, state: State, place: str) -> bool:
        """Whether a room of `place`, or of a place within it, can be reached in `state` from `start`."""
        return any(self.inside(self.rooms[r]["place"], place) for r in self.reach(start, state))


NO_GEOGRAPHY = Geography({}, {})
NO_VERBS: Mapping[str, dict] = MappingProxyType({})   # a game without verbs.json


def analyse(charts: dict[str, dict | None], chapters: list[str] | None, things: dict[str, set[str]],
            kinds: dict[str, str], geography: Geography = NO_GEOGRAPHY,
            spots: dict[str, dict[str, dict] | None] | None = None,
            verbs: Mapping[str, dict] | None = NO_VERBS,
            countable: frozenset[str] = frozenset(),
            points: Mapping[str, frozenset[str] | None] | None = None,
            protagonists: tuple[str, ...] = (),
            conversations: Mapping[str, dict | None] | None = None,
            shared_items: frozenset[str] = frozenset()) -> tuple[dict[str, str], dict]:
    """What is wrong with the charts, and their map. `charts` is each
    chart's content by its chapter's id (None if its file is broken),
    `chapters` the chapters' ids in order (None if they can't be told),
    `things` the project's items, places, characters, facts and rooms,
    their ids by kind, `kinds` the facts' kinds, by id, `geography` the
    rooms and how places nest, `spots` each room's layout's spots, by
    the room's id and theirs (None where they can't be told: a room whose
    file is broken), `verbs` the game's verbs by id (None if their file
    is broken: then nothing is played, for what the game begins with isn't
    known), `countable` the items held by number, and `points` each room's
    layout's named points (None where they can't be told), where characters
    stand, `protagonists` the characters the player can play, each holding
    their own items, having their own verbs and standing in their own room
    (with none yet, an unnamed one, always playable), `conversations` the
    game's conversations by id (None where a file is broken), whose choices
    can solve puzzles, and `shared_items` the items the protagonists hold in
    common. One problem per chart, by its chapter's id.

    The game begins with the items lying at the spots of the rooms' layouts
    that hold them from the start (not later); everything else is what the
    first chapter's start gives."""
    found: dict[str, str] = {}
    known = verbs or {}
    lying = {f"{room}/{id}": spot for room, held in (spots or {}).items() for id, spot in (held or {}).items()
             if spot.get("item")}
    things = {**things, "verbs": set(known), "lying": set(lying), "countable": set(countable),
              "protagonists": set(protagonists), "playable": set(protagonists), "shared": set(shared_items)}
    for chapter, chart in charts.items():
        if chart is not None:
            problem = references(chapter, chart, chapters, things, kinds, spots or {}, verbs, points or {},
                                 conversations or {})
            if problem is not None:
                found[chapter] = problem
    mapped = []
    # A countable item is counted up to as many as anything needs, gives or takes of it, and all that is taken:
    # more would play alike.
    caps = {item: 1 for item in countable}
    for chart in charts.values():
        for source in [(chart or {}).get("start", {})] + list((chart or {}).get("puzzles", [])):
            for change in CHANGES:
                for (kind, id), n in amounts(source.get(change)).items():
                    if kind == "items" and id in caps:
                        caps[id] += n
    beginning = frozenset({("lying", at) for at, spot in lying.items() if not spot.get("later")}
                          | ({("playable", NOBODY)} if not protagonists else set()))
    entries: set[State] | None = {beginning} if verbs is not None else None
    held = {at: spot["item"] for at, spot in lying.items()}
    for chapter in chapters or []:
        chart = charts.get(chapter, {}) or {}
        playable = chapter not in charts or (charts[chapter] is not None and chapter not in found)
        played = (play(chapter, chart, entries, geography, held, caps, protagonists, conversations, shared_items)
                  if playable and entries is not None else None)
        if played is not None and played["problem"] is not None:
            found[chapter] = played["problem"]
        mapped.append(chart_map(chapter, chart, played, geography, protagonists, conversations))
        entries = played["ends"] if played is not None else None
    return found, {"chapters": mapped}


def references(chapter: str, chart: dict, chapters: list[str] | None, things: dict[str, set[str]],
               kinds: dict[str, str], spots: dict[str, dict[str, dict] | None] | None = None,
               verbs: Mapping[str, dict] | None = NO_VERBS,
               points: Mapping[str, frozenset[str] | None] | None = None,
               conversations: Mapping[str, dict | None] | None = None) -> str | None:
    """What is wrong with what the chart refers to: its chapter, its
    puzzles' ids, its goal, the items, places, characters, facts and verbs
    its start and puzzles need, give and take, and facts taken that last;
    and how its puzzles are solved: with one of the game's verbs, on a spot
    the player can click in one of the rooms or on an item the puzzle needs,
    using an item only with a verb that takes one, and always with one, an
    item the puzzle needs and not the one it is used on.
    While the verbs can't be told (`verbs` is None), what refers to them
    isn't checked."""
    where = file(chapter)
    if chapters is not None and chapter not in chapters:
        return f"{where}: there is no chapter {chapter!r} (chapters.json) for it to be the puzzles of"
    seen = set()
    for puzzle in chart.get("puzzles", []):
        if puzzle["id"] in seen:
            return f"{where}: two puzzles are called {puzzle['id']!r}"
        seen.add(puzzle["id"])
    solvable = set(seen)
    for event in chart.get("events", []):
        if event["id"] in seen:
            return f"{where}: the event {event['id']!r} is called as a puzzle or another event is"
        seen.add(event["id"])
    goal = chart.get("goal")
    if goal is not None and goal not in solvable:
        return f"{where}: its goal is {goal!r}, which isn't one of its puzzles"
    room = chart.get("start", {}).get("room")
    if room is not None and room not in things.get("rooms", set()):
        return f"{where}: it begins in {room!r}, which isn't one of the rooms (rooms/{room}.json)"
    protagonists = things.get("protagonists", set())
    start = chart.get("start", {})
    unlike = "who isn't one of the protagonists (characters/ID.json, role protagonist)"
    player = start.get("player")
    if player is not None and player not in protagonists:
        return f"{where}: its start has the player begin as {player!r}, {unlike}"
    events = list(chart.get("events", []))
    for source in [start] + events:
        who = "its start" if source is start else f"event {source['id']!r}"
        for kind in ("items", "verbs"):
            for entry in (source.get("gives") or {}).get(kind, []):
                to = entry.get("to") if isinstance(entry, dict) else None
                id = entry["id"] if isinstance(entry, dict) else entry
                held_by_all = kind == "items" and id in things.get("shared", set())   # nobody's in particular
                if to is None and len(protagonists) > 1 and not held_by_all:
                    return (f"{where}: {who} gives {named((kind, id))}, but not to whom: the game has several "
                            f"protagonists, so say which of them gets it (to)")
                for one in ([to] if isinstance(to, str) else to or []):
                    if one not in protagonists:
                        return f"{where}: {who} gives {named((kind, id))} to {one!r}, {unlike}"
    for puzzle in chart.get("puzzles", []):
        for to in recipients(puzzle.get("gives")).values():
            for one in to:
                if one not in protagonists:
                    return f"{where}: puzzle {puzzle['id']!r} gives something to {one!r}, {unlike}"
        by = puzzle.get("solved_by", {}).get("by")
        if by is not None and by not in protagonists:
            return f"{where}: puzzle {puzzle['id']!r} is solved by {by!r}, {unlike}"
    sources = [("its start", chart.get("start", {}), ("gives", "takes"))]
    sources += [(f"puzzle {p['id']!r}", p, CHANGES) for p in chart.get("puzzles", [])]
    sources += [(f"event {e['id']!r}", e, CHANGES) for e in chart.get("events", [])]
    for who, what, changes in sources:
        for change in changes:
            ids = [e["id"] if isinstance(e, dict) else e for e in (what.get(change) or {}).get("items", [])]
            twice = next((id for id in ids if ids.count(id) > 1), None)
            if twice is not None:
                return f"{where}: {who} {change} {named(('items', twice))} twice"
            for (kind, id), n in sorted(amounts(what.get(change)).items()):
                if kind == "verbs" and verbs is None:
                    continue
                if kind == POSITIONS:
                    character, at = id.split("@", 1)
                    room, point = at.split("/", 1)
                    if room not in things.get("rooms", set()):
                        return (f"{where}: {who} {change} {named(('characters', character))} in {room!r}, which "
                                f"isn't one of the rooms (rooms/{room}.json)")
                    known_points = (points or {}).get(room, frozenset())
                    if known_points is not None and point not in known_points:
                        return (f"{where}: {who} {change} {named(('characters', character))} at {point!r}, which "
                                f"isn't one of the room {room!r}'s points (its layout's points)")
                    continue
                if kind == "lying" and id not in things.get("lying", set()):
                    return (f"{where}: {who} {change} {named((kind, id))}, which isn't a spot an item lies at "
                            f"(ROOM/SPOT: a spot of a room's layout with its item)")
                if kind != "lying" and id not in things[kind]:
                    return (f"{where}: {who} {change} {named((kind, id))}, which isn't one of the {kind} "
                            f"({'verbs.json' if kind == 'verbs' else f'{kind}/{id}.json'})")
                if n != 1 and id not in things.get("countable", set()):
                    return (f"{where}: {who} {change} {n} of {named((kind, id))}, which isn't countable "
                            f"(items/{id}.json)")
                if change == "takes" and kind == "facts" and kinds.get(id) in LASTING:
                    return (f"{where}: {who} takes {named((kind, id))}, which is {kinds[id]}: "
                            f"{LASTING[kinds[id]]}")
    for puzzle in chart.get("puzzles", []):
        problem = solved_problem(puzzle, things, spots or {}, verbs, conversations)
        if problem is not None:
            return f"{where}: puzzle {puzzle['id']!r} {problem}"
    return None


def solved_problem(puzzle: dict, things: dict[str, set[str]], spots: dict[str, dict[str, dict] | None],
                   verbs: Mapping[str, dict] | None,
                   conversations: Mapping[str, dict | None] | None = None) -> str | None:
    """What is wrong with how the puzzle is solved (its solved_by), said of it."""
    solved = puzzle.get("solved_by")
    if solved is None:
        return None
    if "say" in solved:
        id, choice = solved["say"].split("/", 1)
        if id not in (conversations or {}):
            return (f"is solved by saying {solved['say']!r}, but there is no conversation {id!r} "
                    f"(conversations/{id}.json)")
        conversation, said = conversation_of(solved["say"], conversations)
        if conversation is not None and said is None:
            return f"is solved by saying {solved['say']!r}, but the conversation {id!r} has no choice {choice!r}"
        return None
    on, verb, item = solved["on"], solved["verb"], solved.get("item")
    needed = (puzzle.get("needs") or {}).get("items", [])
    if "room" in on:
        room, spot = on["room"], on["spot"]
        if room not in things.get("rooms", set()):
            return f"is solved in {room!r}, which isn't one of the rooms (rooms/{room}.json)"
        known = spots.get(room, {})
        if known is not None:
            if spot not in known:
                return f"is solved at the spot {spot!r}, which isn't one of the room {room!r}'s (its layout's spots)"
            if known[spot].get("scenery"):
                return f"is solved at the spot {spot!r}, which is scenery: the player can't click it"
        target = "the spot"
    elif "character" in on:
        target = "the character"
        if on["character"] not in things.get("characters", set()):
            return (f"is solved on {on['character']!r}, which isn't one of the characters "
                    f"(characters/{on['character']}.json)")
    else:
        target = "the item"
        if on["item"] not in needed:
            return f"is solved on {named(('items', on['item']))}, which isn't one of the items it needs"
        if on["item"] == item:
            return f"is solved using {named(('items', item))} on itself"
    if verbs is None:
        return None
    if verb not in verbs:
        return f"is solved with the verb {verb!r}, which isn't one of the game's verbs (verbs.json)"
    preposition = verbs[verb].get("preposition")
    if item is None:
        if preposition is not None:
            return (f"is solved with the verb {verb!r}, which takes an item ({verb} it {preposition} {target}), "
                    f"but says nothing of which: give it, with `item`")
        return None
    if preposition is None:
        return f"is solved with the verb {verb!r} and an item, but the verb takes no item (it has no preposition)"
    if item not in needed:
        return f"is solved with {named(('items', item))}, which isn't one of the items it needs"
    return None


def play(chapter: str, chart: dict, entries: set[State], geography: Geography = NO_GEOGRAPHY,
         lying: Mapping[str, str] | None = None, caps: Mapping[str, int] | None = None,
         protagonists: tuple[str, ...] = (), conversations: Mapping[str, dict | None] | None = None,
         shared_items: frozenset[str] = frozenset()) -> dict:
    """Every order the chart's puzzles can be solved in, from each of the
    states the chapter can begin in (`entries`): {"problem", "begins",
    "ends", "solved"}: its problem, if it has one; the states it begins in,
    once its start has changed them; the states it can end in (None if it
    has no goal, or a problem that leaves where it ends unknown); and how
    each puzzle is solved on the ways through it ("always", "some",
    "never"). Where the chapter begins in a room, a place a puzzle needs
    must also be reachable from there (`geography`).

    Besides solving puzzles, the player picks up what lies at the spots of
    the rooms they can reach (`lying`: each spot's item, by "ROOM/SPOT"),
    unless a puzzle is solved at that spot: then that puzzle is how; one
    that gives the spot's item needs it lying there, and takes it from
    there. A repeatable puzzle can be solved again. `caps`: the countable
    items, each with the most of it the play counts.

    The protagonists (`protagonists`; a game with none has an unnamed one)
    act only while the player can play them (playable): each solves puzzles
    with what they hold and the verbs they have, from their own room (where
    they stand, the room of whoever they follow, or the one the chapter
    begins in), and gets what the puzzle gives, unless it says to whom; a
    puzzle that says who solves it is theirs only. What lies around goes to
    whoever picks it up. What a chapter's start or an event gives goes to
    whom it says, or to the only protagonist; what it takes, it takes from
    whoever holds or has it. What the protagonists hold in common
    (`shared_items`) is all of theirs.

    Playable protagonists who can meet (reach a room in common, or each
    reach one who can meet the other) can hand each other anything, so
    which of them holds what doesn't matter while they can: the play keeps
    what they hold as one pool, held by all of them (HOLDS "ANN+BO:ITEM"),
    and shares it out, in every way it can be, when they can no longer
    meet, or one of them can no longer be played."""
    where = file(chapter)
    lying = lying or {}
    caps = caps or {}
    cast = protagonists or (NOBODY,)
    common = "+".join(sorted(cast))
    start = chart.get("start", {})
    room = start.get("room")
    only = cast[0] if len(cast) == 1 else None   # who receives what isn't said to whom: the only protagonist
    pools: dict[State, dict[str, str]] = {}

    def room_of(who: str | None, state: State) -> str | None:
        """The room a protagonist is in: where they stand, or follow someone, or the one the chapter begins in."""
        return (follows(state, who) if who is not None else None) or room

    def pool(state: State) -> dict[str, str]:
        """Who holds each protagonist's items in `state`: the playable ones, all who can meet them ("ANN+BO")."""
        if state not in pools:
            players = [who for who in cast if ("playable", who) in state]
            reached = {who: geography.reach(room_of(who, state), state) for who in players}
            group = {who: {who} for who in cast}
            for a, b in combinations(players, 2):
                if reached[a] & reached[b] and group[a] is not group[b]:
                    merged = group[a] | group[b]
                    for who in merged:
                        group[who] = merged
            pools[state] = {who: "+".join(sorted(group[who])) for who in cast}
        return pools[state]

    def settle(state: State) -> list[State]:
        """`state` with what each protagonist holds pooled with the playable ones who can meet them: one state,
        or, where some who could meet no longer can, one for each way of sharing out what they held."""
        held = pool(state)
        amounts_by: dict[str, dict[str, int]] = {}   # item: {holder: how many}
        for kind, key in state:
            if kind == HOLDS:
                who, item = key.split(":", 1)
                amounts_by.setdefault(item, {})[who] = count(state, key)
        rest = {c for c in state if c[0] not in (HOLDS, COUNTS)}
        choices = []
        for item, by in amounts_by.items():
            for who, n in by.items():
                if who == common and len(cast) > 1 and item in shared_items:
                    choices.append([((common, item, n),)])   # held in common: never shared out
                    continue
                holders = sorted({held[member] for member in who.split("+") if member in held}) or [who]
                if item not in caps:
                    choices.append([((holder, item, 1),) for holder in holders])
                else:   # every way of sharing out n of it among the holders
                    choices.append([tuple((h, item, k) for h, k in zip(holders, split, strict=True) if k)
                                    for split in splits(n, len(holders))])
        out = []
        for each in product(*choices):
            totals: dict[tuple[str, str], int] = {}
            for part in each:
                for holder, item, n in part:
                    totals[holder, item] = totals.get((holder, item), 0) + n
            new = set(rest)
            for (holder, item), n in totals.items():
                n = min(n, caps.get(item, 1))
                new.add((HOLDS, f"{holder}:{item}"))
                if n > 1:
                    new.add((COUNTS, f"{holder}:{item}={n}"))
            out.append(shared(frozenset(new)))
        return out

    def holder(who: str, state: State) -> str:
        return pool(state)[who]

    def mine(changes: Amounts, who: str, state: State, to: Mapping[Condition, str] | None = None) -> Amounts:
        return own(changes, who, caps, to, holder(who, state), common, shared_items)

    puzzles: dict[str, tuple[Amounts, Amounts, Amounts]] = {}
    taken_at = set()   # the spots a puzzle is solved at: what lies there is taken only by puzzles
    for p in chart.get("puzzles", []):
        needs, adds, removes = needs_of(p, conversations), amounts(p.get("gives")), amounts(p.get("takes"))
        on = p.get("solved_by", {}).get("on", {})
        at = f"{on['room']}/{on['spot']}" if "room" in on else None
        if at is not None:
            taken_at.add(at)
            if ("items", lying.get(at)) in adds:
                needs[("lying", at)] = removes[("lying", at)] = 1
        puzzles[p["id"]] = (needs, adds, removes)
    given_to = {p["id"]: recipients(p.get("gives")) for p in chart.get("puzzles", [])}
    by = {p["id"]: p["solved_by"]["by"] for p in chart.get("puzzles", []) if "by" in p.get("solved_by", {})}
    repeatable = {p["id"] for p in chart.get("puzzles", []) if p.get("repeatable")}
    # The character each puzzle is solved on, where it says: wherever they stand, their room must be reachable.
    met = {p["id"]: [p["solved_by"]["on"]["character"]] for p in chart.get("puzzles", [])
           if "character" in p.get("solved_by", {}).get("on", {})}
    talks = {p["id"] for p in chart.get("puzzles", []) if "say" in p.get("solved_by", {})}
    met.update({id: (conversation_of(next(p for p in chart["puzzles"] if p["id"] == id)["solved_by"]["say"],
                                     conversations)[0] or {}).get("characters", []) for id in talks})

    def meets(id: str, state: State, who: str) -> bool:
        """Whether whoever the puzzle is solved on, or with, stands where the protagonist can reach."""
        for character in met.get(id, []):
            at = follows(state, character)
            if at is None and geography.rooms and id not in talks:   # not placed: nowhere to meet them
                return False
            if at is not None and at in geography.rooms and at not in geography.reach(room_of(who, state), state):
                return False
        return True
    # The room each puzzle is solved in, where it says and the room is known.
    rooms = {p["id"]: p["solved_by"]["on"]["room"] for p in chart.get("puzzles", [])
             if p.get("solved_by", {}).get("on", {}).get("room") in geography.rooms}
    order = [p["id"] for p in chart.get("puzzles", [])]
    # What the game makes happen by itself: once what an event needs is so, it may happen at any moment, so every
    # order of it and the player's moves is played; what it gives goes to whom it says.
    events = {e["id"]: (amounts(e.get("needs")), amounts(e.get("gives")), amounts(e.get("takes")),
                        recipients(e.get("gives"))) for e in chart.get("events", [])}
    recurring = {e["id"] for e in chart.get("events", []) if e.get("repeat")}
    goal = chart.get("goal")

    def given(changes: Amounts, to: Mapping[Condition, str], state: State) -> Amounts:
        """What a start or an event gives, each item or verb to whom it says, or to the only protagonist."""
        return own(changes, only or cast[0], caps, to, None, common, shared_items) if changes else changes

    begins = {after for entry in entries for after in settle(changed(
        entry, given(amounts(start.get("gives")), recipients(start.get("gives")), entry), amounts(start.get("takes")),
        caps))}
    result = {"problem": None, "begins": begins, "ends": None, "solved": {id: "never" for id in order + list(events)},
              "states": begins}
    if protagonists and any(not any(("playable", who) in state for who in cast) for state in begins):
        result["problem"] = (f"{where}: as it begins, the player can play none of the protagonists: its start, or an "
                             f"earlier chapter's, makes them playable (playable)")
        return result
    if room is not None and room in geography.rooms:
        place = geography.rooms[room]["place"]
        if any(("places", place) not in state for state in begins):
            result["problem"] = f"{where}: it begins in the room {room!r}, but its place, {place!r}, isn't open then"
            return result

    def solvable(id: str, state: State, who: str) -> bool:
        needs = mine(puzzles[id][0], who, state)
        here = room_of(who, state)
        return holds(state, needs, caps) and (here is None or all(
            geography.reachable(here, state, p) for kind, p in needs if kind == "places")) and (
            id not in rooms or rooms[id] in geography.reach(here, state)) and meets(id, state, who)

    if not order and not events:   # a chapter without puzzles goes on as it begins
        result["ends"] = begins
        return result

    # Situations: what is so, and which puzzles are solved. Each one's way in: the one before, and the puzzle solved.
    begin = [(state, frozenset()) for state in sorted(begins, key=sorted)]
    came: dict = {situation: None for situation in begin}
    queue = deque(begin)
    ending: list = []            # the situations the goal is solved in
    onward: dict = {}            # each situation's next ones
    while queue:
        situation = queue.popleft()
        state, solved = situation
        onward[situation] = []
        if goal in solved:
            ending.append(situation)
            continue
        moves = []
        for id in order:
            _, adds, removes = puzzles[id]
            if id in solved and id not in repeatable:
                continue
            for who in ([by[id]] if id in by else cast):
                if ("playable", who) in state and solvable(id, state, who):
                    for after in settle(changed(state, mine(adds, who, state, given_to[id]), mine(removes, who, state),
                                                caps)):
                        moves.append((("solving", id), (after, solved | {id})))
        for id, (needs, adds, removes, to) in events.items():
            if (id in solved and id not in recurring) or not holds(state, needs, caps):
                continue
            for after in settle(changed(state, given(adds, to, state), removes, caps)):
                moves.append((("happening", id), (after, solved | {id})))
        players = [who for who in cast if ("playable", who) in state]
        reached = {who: geography.reach(room_of(who, state), state) for who in players}
        for kind, at in sorted(state):
            if kind != "lying" or at not in lying or at in taken_at:
                continue
            spot_room, item = at.split("/", 1)[0], lying[at]
            for who in players:
                if spot_room in geography.rooms and spot_room not in reached[who]:
                    continue
                for after in settle(changed(state, mine({("items", item): 1}, who, state), {("lying", at): 1}, caps)):
                    moves.append((("taking", item), (after, solved)))
        for step, after in moves:
            if after == situation:
                continue
            onward[situation].append(after)
            if after not in came:
                if len(came) >= LIMIT:
                    result["problem"] = (f"{where}: its puzzles can be solved in too many orders to check them all "
                                         f"(more than {LIMIT} situations)")
                    result["solved"] = {id: None for id in result["solved"]}
                    return result
                came[after] = (situation, step)
                queue.append(after)

    result["states"] = {state for state, _ in came}
    # A character has one conversation held at a time: talking to them opens it.
    for state, _ in came:
        held: dict[str, list[str]] = {}
        for id, conversation in sorted((conversations or {}).items()):
            if conversation and holds(state, amounts(conversation.get("held")), caps):
                for character in conversation.get("characters", []):
                    held.setdefault(character, []).append(id)
        both = next(((c, ids) for c, ids in sorted(held.items()) if len(ids) > 1), None)
        if both is not None:
            character, ids = both
            result["problem"] = (f"{where}: the conversations {ids[0]!r} and {ids[1]!r} are both held with "
                                 f"{named(('characters', character))} at once: make what each needs to be held "
                                 f"exclude the other's")
            return result
    reached = set().union(*(solved for _, solved in came))
    for id in result["solved"]:
        if id in reached:
            everywhere = ending and all(id in solved for _, solved in ending)
            result["solved"][id] = "always" if everywhere else "some"
    for id in ([goal] if goal else []) + [i for i in order if i != goal]:
        if id not in reached:
            needs = puzzles[id][0]
            ever = set().union(*(state for state, _ in came))
            never = sorted(set(needs) - ever)
            short = sorted((n, c) for c, n in needs.items() if n > 1 and c[0] == "items" and c[1] in caps
                           and max(count(state, c[1]) for state, _ in came) < n)
            together = [state for state, _ in came if holds(state, needs, caps)]
            cut_off = sorted(p for kind, p in needs if kind == "places" and room is not None
                             and not any(geography.reachable(room, state, p) for state in together))
            away = id in rooms and not any(rooms[id] in geography.reach(room, state) for state in together)
            unmet = id in met and together and not any(meets(id, state, who) for state in together for who in cast)
            nowhere = unmet and geography.rooms and id not in talks and all(
                follows(state, met[id][0]) is None for state in together)
            why = (f"nothing makes {named(never[0])} so in time" if never
                   else f"there are never {short[0][0]} of {named(short[0][1])} in time" if short
                   else f"the place {cut_off[0]!r} is open, but no exit leads to any of its rooms from the room "
                        f"{room!r} through open places" if together and cut_off
                   else f"it is solved in the room {rooms[id]!r}, but no exit leads there from the room {room!r} "
                        f"through open places while what it needs is so" if together and away and room is not None
                   else f"it is solved in the room {rooms[id]!r}, whose place isn't open while what it needs is so"
                   if together and away
                   else f"it is solved on {named(('characters', met[id][0]))}, who stands nowhere: place them (at a "
                        f"point of a room, or with a protagonist)" if nowhere
                   else f"it is solved {'with' if id in talks else 'on'} {named(('characters', met[id][0]))}, whose "
                        f"room can't be reached while what it needs is so" if unmet
                   else "what it needs is never all so at once")
            if id == goal:
                result["problem"] = f"{where}: its goal, {id!r}, can never be solved: {why}"
                return result
            result["problem"] = f"{where}: puzzle {id!r} can never be solved: {why}"
            break
    if not goal:
        return result

    # Dead ends: situations the goal can't be reached from, the first found by the fewest puzzles solved.
    reach = set(ending)
    before: dict = {}
    for situation, nexts in onward.items():
        for after in nexts:
            before.setdefault(after, []).append(situation)
    queue = deque(ending)
    while queue:
        for situation in before.get(queue.popleft(), []):
            if situation not in reach:
                reach.add(situation)
                queue.append(situation)
    dead = next((s for s in came if s not in reach), None)   # in the order they were found: fewest puzzles first
    if dead is not None:
        steps = []
        while came[dead] is not None:
            dead, step = came[dead]
            steps.append(step)
        said, last = [], None
        for verb, what in reversed(steps):   # "solving 'a', 'b', then taking the item 'key'"
            said.append(repr(what) if verb == last == "solving" else f"{verb} {what!r}" if verb == "solving"
                        else f"{what!r} happening" if verb == "happening" else f"{verb} the item {what!r}")
            last = verb
        result["problem"] = (f"{where}: {', then '.join(said)} leaves its goal out of reach" if steps else
                             f"{where}: from one of the ways the chapters before it can end, its goal is out of reach")
        return result
    result["ends"] = {state for state, _ in ending}

    # Each room, whether it can be reached at some point on every way through the chapter ("always": no way
    # from a beginning to the goal avoids it), on some ("some"), or none ("never").
    reaching = {situation: reach_all(geography, room, protagonists, situation[0]) for situation in came}
    finished = set(ending)

    def avoided(r: str) -> bool:
        queue = deque(s for s in begin if r not in reaching[s])
        seen = set(queue)
        while queue:
            situation = queue.popleft()
            if situation in finished:
                return True
            for after in onward.get(situation, []):
                if after not in seen and r not in reaching[after]:
                    seen.add(after)
                    queue.append(after)
        return False

    ever = set().union(*reaching.values())
    result["during"] = {r: "never" if r not in ever else "some" if avoided(r) else "always" for r in geography.rooms}
    return result


def reach_all(geography: Geography, room: str | None, protagonists: tuple[str, ...], state: State) -> frozenset[str]:
    """The rooms the player can reach in `state`: from where each protagonist
    they can play is (or follows someone), or the room the chapter begins in."""
    players = [who for who in protagonists if ("playable", who) in state] or [None]
    return frozenset().union(*(geography.reach((follows(state, who) if who else None) or room, state)
                               for who in players))


def chart_map(chapter: str, chart: dict, played: dict | None, geography: Geography = NO_GEOGRAPHY,
              protagonists: tuple[str, ...] = (), conversations: Mapping[str, dict | None] | None = None) -> dict:
    """The chapter's part of the map (see the module's doc), from its chart
    and how it was played (None if it wasn't)."""
    start = chart.get("start", {})
    start_gives = conditions(start.get("gives"))
    steps = list(chart.get("puzzles", [])) + list(chart.get("events", []))
    happenings = {e["id"] for e in chart.get("events", [])}
    givers: dict[Condition, list[str]] = {}
    for puzzle in steps:
        for condition in conditions(puzzle.get("gives")):
            givers.setdefault(condition, []).append(puzzle["id"])
    puzzles = []
    for puzzle in steps:
        needs = needs_of(puzzle, conversations)
        after = sorted({g for c in needs for g in givers.get(c, []) if g != puzzle["id"]})
        puzzles.append({"id": puzzle["id"], "after": after, "start": bool(set(needs) & start_gives),
                        "goal": puzzle["id"] == chart.get("goal"), "event": puzzle["id"] in happenings,
                        "solved": played["solved"].get(puzzle["id"]) if played else None})
    referred: dict[Condition, dict] = {}

    def entry(condition: Condition) -> dict:
        return referred.setdefault(condition, {"kind": condition[0], "id": condition[1], "start_gives": False,
                                               "start_takes": False, "made_so_by": [], "needed_by": [],
                                               "taken_by": []})

    for condition in start_gives:
        entry(condition)["start_gives"] = True
    for condition in conditions(start.get("takes")):
        entry(condition)["start_takes"] = True
    for puzzle in steps:
        for change, said in (("gives", "made_so_by"), ("needs", "needed_by"), ("takes", "taken_by")):
            for condition in (needs_of(puzzle, conversations) if change == "needs" else conditions(puzzle.get(change))):
                entry(condition)[said].append(puzzle["id"])
    if played is not None:
        for state in played["begins"]:
            for condition in state:
                if condition[0] != COUNTS and not unnamed(condition):   # nor how many, nor the unnamed protagonist
                    entry(condition)
        for state in played["ends"] or []:   # who holds what and has which verb, as the chapter ends
            for condition in state:
                if condition[0] in (HOLDS, HAS) and not unnamed(condition):
                    entry(condition)
    for condition, said in referred.items():
        said["at_start"] = how(played["begins"] if played else None, condition)
        said["at_end"] = how(played["ends"] if played else None, condition)
    room = start.get("room")

    def reaching(states) -> dict[str, str | None]:
        reached = None if states is None else [reach_all(geography, room, protagonists, state) for state in states]
        return {r: how(reached, r) for r in geography.rooms}

    at_start = reaching(played["begins"] if played else None)
    at_end = reaching(played["ends"] if played else None)
    # During, exactly where the chapter was played to its goal (play); otherwise only what is known: "always"
    # where every way reaches it as the chapter begins, "some" where a way seen reaches it, unknown elsewhere.
    if played and "during" in played:
        during = played["during"]
    else:
        seen = played["states"] if played else []
        ever = set().union(*(reach_all(geography, room, protagonists, state) for state in seen))
        during = {r: "always" if at_start[r] == "always" else "some" if r in ever else None for r in geography.rooms}
    rooms = [{"id": r, "at_start": at_start[r], "during": during[r], "at_end": at_end[r]}
             for r in sorted(geography.rooms)]
    return {"chapter": chapter, "played": played is not None and played["problem"] is None, "room": room,
            "puzzles": puzzles, "conditions": [referred[c] for c in sorted(referred)], "rooms": rooms}
