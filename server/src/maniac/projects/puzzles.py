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
from types import MappingProxyType

KINDS = ("items", "places", "characters", "facts", "verbs")
NAMES = {"items": "item", "places": "place", "characters": "character", "facts": "fact", "verbs": "verb"}
CHANGES = ("needs", "gives", "takes")
LASTING = {"knowledge": "what has been learned stays learned", "event": "what has happened stays happened"}
LIMIT = 20_000   # the most situations one chart's play may reach before the check gives up on it

Condition = tuple[str, str]
State = frozenset[Condition]


def conditions(changes: dict | None) -> State:
    """The conditions a puzzle's (or a start's) needs, gives or takes."""
    return frozenset((kind, id) for kind in KINDS for id in (changes or {}).get(kind, []))


def needs_of(puzzle: dict) -> State:
    """What a puzzle needs: what it says it needs, and the verb it is solved with."""
    needs = conditions(puzzle.get("needs"))
    return needs | {("verbs", puzzle["solved_by"]["verb"])} if "solved_by" in puzzle else needs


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
            verbs: Mapping[str, dict] | None = NO_VERBS) -> tuple[dict[str, str], dict]:
    """What is wrong with the charts, and their map. `charts` is each
    chart's content by its chapter's id (None if its file is broken),
    `chapters` the chapters' ids in order (None if they can't be told),
    `things` the project's items, places, characters, facts and rooms,
    their ids by kind, `kinds` the facts' kinds, by id, `geography` the
    rooms and how places nest, `spots` each room's layout's spots, by
    the room's id and theirs (None where they can't be told: a room whose
    file is broken), and `verbs` the game's verbs by id (None if their file
    is broken: then nothing is played, for what the game begins with isn't
    known). One problem per chart, by its chapter's id."""
    found: dict[str, str] = {}
    known = verbs or {}
    things = {**things, "verbs": set(known)}
    for chapter, chart in charts.items():
        if chart is not None:
            problem = references(chapter, chart, chapters, things, kinds, spots or {}, verbs)
            if problem is not None:
                found[chapter] = problem
    mapped = []
    beginning = frozenset(("verbs", id) for id, verb in known.items() if not verb.get("later"))
    entries: set[State] | None = {beginning} if verbs is not None else None
    for chapter in chapters or []:
        chart = charts.get(chapter, {}) or {}
        playable = chapter not in charts or (charts[chapter] is not None and chapter not in found)
        played = play(chapter, chart, entries, geography) if playable and entries is not None else None
        if played is not None and played["problem"] is not None:
            found[chapter] = played["problem"]
        mapped.append(chart_map(chapter, chart, played, geography))
        entries = played["ends"] if played is not None else None
    return found, {"chapters": mapped}


def references(chapter: str, chart: dict, chapters: list[str] | None, things: dict[str, set[str]],
               kinds: dict[str, str], spots: dict[str, dict[str, dict] | None] | None = None,
               verbs: Mapping[str, dict] | None = NO_VERBS) -> str | None:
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
    goal = chart.get("goal")
    if goal is not None and goal not in seen:
        return f"{where}: its goal is {goal!r}, which isn't one of its puzzles"
    room = chart.get("start", {}).get("room")
    if room is not None and room not in things.get("rooms", set()):
        return f"{where}: it begins in {room!r}, which isn't one of the rooms (rooms/{room}.json)"
    sources = [("its start", chart.get("start", {}), ("gives", "takes"))]
    sources += [(f"puzzle {p['id']!r}", p, CHANGES) for p in chart.get("puzzles", [])]
    for who, what, changes in sources:
        for change in changes:
            for kind, id in sorted(conditions(what.get(change))):
                if kind == "verbs" and verbs is None:
                    continue
                if id not in things[kind]:
                    return (f"{where}: {who} {change} {named((kind, id))}, which isn't one of the {kind} "
                            f"({'verbs.json' if kind == 'verbs' else f'{kind}/{id}.json'})")
                if change == "takes" and kind == "facts" and kinds.get(id) in LASTING:
                    return (f"{where}: {who} takes {named((kind, id))}, which is {kinds[id]}: "
                            f"{LASTING[kinds[id]]}")
    for puzzle in chart.get("puzzles", []):
        problem = solved_problem(puzzle, things, spots or {}, verbs)
        if problem is not None:
            return f"{where}: puzzle {puzzle['id']!r} {problem}"
    return None


def solved_problem(puzzle: dict, things: dict[str, set[str]], spots: dict[str, dict[str, dict] | None],
                   verbs: Mapping[str, dict] | None) -> str | None:
    """What is wrong with how the puzzle is solved (its solved_by), said of it."""
    solved = puzzle.get("solved_by")
    if solved is None:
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


def play(chapter: str, chart: dict, entries: set[State], geography: Geography = NO_GEOGRAPHY) -> dict:
    """Every order the chart's puzzles can be solved in, from each of the
    states the chapter can begin in (`entries`): {"problem", "begins",
    "ends", "solved"}: its problem, if it has one; the states it begins in,
    once its start has changed them; the states it can end in (None if it
    has no goal, or a problem that leaves where it ends unknown); and how
    each puzzle is solved on the ways through it ("always", "some",
    "never"). Where the chapter begins in a room, a place a puzzle needs
    must also be reachable from there (`geography`)."""
    where = file(chapter)
    start = chart.get("start", {})
    gives, takes = conditions(start.get("gives")), conditions(start.get("takes"))
    puzzles = {p["id"]: (needs_of(p), conditions(p.get("gives")), conditions(p.get("takes")))
               for p in chart.get("puzzles", [])}
    # The room each puzzle is solved in, where it says and the room is known.
    rooms = {p["id"]: p["solved_by"]["on"]["room"] for p in chart.get("puzzles", [])
             if p.get("solved_by", {}).get("on", {}).get("room") in geography.rooms}
    order = [p["id"] for p in chart.get("puzzles", [])]
    goal = chart.get("goal")
    begins = {(entry - takes) | gives for entry in entries}
    result = {"problem": None, "begins": begins, "ends": None, "solved": {id: "never" for id in order},
              "states": begins}
    room = start.get("room")
    if room is not None and room in geography.rooms:
        place = geography.rooms[room]["place"]
        if any(("places", place) not in state for state in begins):
            result["problem"] = f"{where}: it begins in the room {room!r}, but its place, {place!r}, isn't open then"
            return result

    def solvable(id: str, state: State) -> bool:
        needs = puzzles[id][0]
        return needs <= state and (room is None or all(
            geography.reachable(room, state, p) for kind, p in needs if kind == "places")) and (
            id not in rooms or rooms[id] in geography.reach(room, state))

    if not order:   # a chapter without puzzles goes on as it begins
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
        for id in order:
            _, adds, removes = puzzles[id]
            if id in solved or not solvable(id, state):
                continue
            after = ((state - removes) | adds, solved | {id})
            onward[situation].append(after)
            if after not in came:
                if len(came) >= LIMIT:
                    result["problem"] = (f"{where}: its puzzles can be solved in too many orders to check them all "
                                         f"(more than {LIMIT} situations)")
                    result["solved"] = {id: None for id in order}
                    return result
                came[after] = (situation, id)
                queue.append(after)

    result["states"] = {state for state, _ in came}
    reached = set().union(*(solved for _, solved in came))
    for id in order:
        if id in reached:
            everywhere = ending and all(id in solved for _, solved in ending)
            result["solved"][id] = "always" if everywhere else "some"
    for id in ([goal] if goal else []) + [i for i in order if i != goal]:
        if id not in reached:
            needs = puzzles[id][0]
            ever = set().union(*(state for state, _ in came))
            never = sorted(needs - ever)
            together = [state for state, _ in came if needs <= state]
            cut_off = sorted(p for kind, p in needs if kind == "places" and room is not None
                             and not any(geography.reachable(room, state, p) for state in together))
            away = id in rooms and not any(rooms[id] in geography.reach(room, state) for state in together)
            why = (f"nothing makes {named(never[0])} so in time" if never
                   else f"the place {cut_off[0]!r} is open, but no exit leads to any of its rooms from the room "
                        f"{room!r} through open places" if together and cut_off
                   else f"it is solved in the room {rooms[id]!r}, but no exit leads there from the room {room!r} "
                        f"through open places while what it needs is so" if together and away and room is not None
                   else f"it is solved in the room {rooms[id]!r}, whose place isn't open while what it needs is so"
                   if together and away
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
            dead, id = came[dead]
            steps.append(repr(id))
        result["problem"] = (f"{where}: solving {', then '.join(reversed(steps))} leaves its goal out of reach"
                             if steps else
                             f"{where}: from one of the ways the chapters before it can end, its goal is out of reach")
        return result
    result["ends"] = {state for state, _ in ending}

    # Each room, whether it can be reached at some point on every way through the chapter ("always": no way
    # from a beginning to the goal avoids it), on some ("some"), or none ("never").
    reaching = {situation: geography.reach(room, situation[0]) for situation in came}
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


def chart_map(chapter: str, chart: dict, played: dict | None, geography: Geography = NO_GEOGRAPHY) -> dict:
    """The chapter's part of the map (see the module's doc), from its chart
    and how it was played (None if it wasn't)."""
    start = chart.get("start", {})
    start_gives = conditions(start.get("gives"))
    givers: dict[Condition, list[str]] = {}
    for puzzle in chart.get("puzzles", []):
        for condition in conditions(puzzle.get("gives")):
            givers.setdefault(condition, []).append(puzzle["id"])
    puzzles = []
    for puzzle in chart.get("puzzles", []):
        needs = needs_of(puzzle)
        after = sorted({g for c in needs for g in givers.get(c, []) if g != puzzle["id"]})
        puzzles.append({"id": puzzle["id"], "after": after, "start": bool(needs & start_gives),
                        "goal": puzzle["id"] == chart.get("goal"),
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
    for puzzle in chart.get("puzzles", []):
        for change, said in (("gives", "made_so_by"), ("needs", "needed_by"), ("takes", "taken_by")):
            for condition in (needs_of(puzzle) if change == "needs" else conditions(puzzle.get(change))):
                entry(condition)[said].append(puzzle["id"])
    if played is not None:
        for state in played["begins"]:
            for condition in state:
                entry(condition)
    for condition, said in referred.items():
        said["at_start"] = how(played["begins"] if played else None, condition)
        said["at_end"] = how(played["ends"] if played else None, condition)
    room = start.get("room")

    def reaching(states) -> dict[str, str | None]:
        reached = None if states is None else [geography.reach(room, state) for state in states]
        return {r: how(reached, r) for r in geography.rooms}

    at_start = reaching(played["begins"] if played else None)
    at_end = reaching(played["ends"] if played else None)
    # During, exactly where the chapter was played to its goal (play); otherwise only what is known: "always"
    # where every way reaches it as the chapter begins, "some" where a way seen reaches it, unknown elsewhere.
    if played and "during" in played:
        during = played["during"]
    else:
        ever = set().union(*(geography.reach(room, state) for state in played["states"])) if played else set()
        during = {r: "always" if at_start[r] == "always" else "some" if r in ever else None for r in geography.rooms}
    rooms = [{"id": r, "at_start": at_start[r], "during": during[r], "at_end": at_end[r]}
             for r in sorted(geography.rooms)]
    return {"chapter": chapter, "played": played is not None and played["problem"] is None, "room": room,
            "puzzles": puzzles, "conditions": [referred[c] for c in sorted(referred)], "rooms": rooms}
