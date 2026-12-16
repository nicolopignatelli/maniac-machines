# SPDX-License-Identifier: GPL-3.0-or-later
"""A room's layout (room.schema.json): its geometry before any art, every
position a proportion of the room. What the schema can't tell about it is
checked here, and only what leaves the room broken: ids used twice, a
layer over a floor shape there isn't, more sets of layers over the floor
than the engine can hide characters behind, a floor shape whose edges cross or
whose corner turns in, a floor in pieces (joined as the engine joins walk
boxes), a point nobody can stand on, a
spot for an exit the room doesn't have or an item the project doesn't
have, and an exit without a spot. Where things are, and how the room is
composed, is the room's own.

`draw` pictures a layout, for whoever lays it out (`maniac layout`).
"""

from __future__ import annotations

from pathlib import Path

# A screen's shape, width to height: the engine's room view (320 by 200), to draw layouts in.
SCREEN = (16, 10)
# How many planes a room can hide characters behind: the engine gives each walk box one, the layers over it.
PLANES = 7
EPSILON = 1e-6

Point = tuple[float, float]


def _cross(o: Point, a: Point, b: Point) -> float:
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def _point(p: list[float]) -> Point:
    return (p[0], p[1])


def _in_world(points: list[Point], screens: float) -> list[Point]:
    """Points in proportions of the room, in a space where both axes have
    the same unit (a screen's height), so that angles and crossings are
    as they look."""
    width = screens * SCREEN[0] / SCREEN[1]
    return [(x * width, y) for x, y in points]


def convex(corners: list[Point]) -> bool:
    """Whether a shape's corners, in order around it, make a shape with no
    crossing edges and no corner turning in; corners may coincide."""
    turns = []
    n = len(corners)
    for i in range(n):
        a, b, c = corners[i], corners[(i + 1) % n], corners[(i + 2) % n]
        if a == b or b == c:
            continue
        turn = _cross(a, b, c)
        if abs(turn) > EPSILON:
            turns.append(turn > 0)
    # A shape with no area turns nowhere. Same-signed turns could still wind twice round, but four corners can't.
    return len(set(turns)) == 1


def _on_segment(p: Point, a: Point, b: Point) -> bool:
    if abs(_cross(a, b, p)) > EPSILON:
        return False
    return (min(a[0], b[0]) - EPSILON <= p[0] <= max(a[0], b[0]) + EPSILON
            and min(a[1], b[1]) - EPSILON <= p[1] <= max(a[1], b[1]) + EPSILON)


def inside(p: Point, shape: list[Point]) -> bool:
    """Whether `p` is in a convex shape or on its edge."""
    n = len(shape)
    if any(_on_segment(p, shape[i], shape[(i + 1) % n]) for i in range(n)):
        return True
    signs = {_cross(shape[i], shape[(i + 1) % n], p) > 0
             for i in range(n) if shape[i] != shape[(i + 1) % n]}
    return len(signs) == 1


def _sides(shape: list[Point]) -> list[tuple[Point, Point]]:
    return [(shape[i], shape[(i + 1) % len(shape)]) for i in range(len(shape))]


def _along(a: float, b: float, c: float, d: float) -> bool:
    """Whether the spans a-b and c-d, on one line, share a stretch, or a
    span of no length lies within the other."""
    (a, b), (c, d) = sorted((a, b)), sorted((c, d))
    if abs(b - a) < EPSILON or abs(d - c) < EPSILON:
        return a >= c - EPSILON and b <= d + EPSILON or c >= a - EPSILON and d <= b + EPSILON
    return min(b, d) - max(a, c) > EPSILON


def joined(one: list[Point], other: list[Point]) -> bool:
    """Whether characters can walk from one floor shape to the other, as
    the engine has it: a side of each lies on the same level or upright
    line, and the two share a stretch of it. Shapes that meet on a slant,
    at a corner only, or only overlap, aren't joined."""
    for (a, b) in _sides(one):
        for (c, d) in _sides(other):
            if all(abs(p[0] - a[0]) < EPSILON for p in (b, c, d)) and _along(a[1], b[1], c[1], d[1]):
                return True
            if all(abs(p[1] - a[1]) < EPSILON for p in (b, c, d)) and _along(a[0], b[0], c[0], d[0]):
                return True
    return False


def layout_problem(file: str, room: dict, items: set[str]) -> str | None:
    """What is wrong with the layout of `room`, the content of `file`, as
    its schema has it, that the schema can't tell (`items`: the project's
    items' ids), or None if it has none or it is right."""
    layout = room.get("layout")
    if layout is None:
        return None
    for kind in ("floor", "layers", "spots", "points"):
        ids = [x["id"] for x in layout.get(kind, [])]
        twice = sorted({i for i in ids if ids.count(i) > 1})
        if twice:
            return f"{file}: its layout's {kind} use the id {twice[0]!r} more than once"
    screens = layout["screens"]
    floor = {f["id"]: _in_world([_point(c) for c in f["corners"]], screens) for f in layout.get("floor", [])}
    for id, corners in floor.items():
        if not convex(corners):
            return (f"{file}: the floor shape {id!r} has edges that cross or a corner that turns in: give its "
                    f"corners in order around it, and split a shape that bends into shapes that don't")
    for layer in layout.get("layers", []):
        for over in layer["over"]:
            if over not in floor:
                return f"{file}: the layer {layer['id']!r} is over the floor shape {over!r}, which the floor hasn't"
    sets = {frozenset(layer["id"] for layer in layout.get("layers", []) if shape in layer["over"]) for shape in floor}
    if len(sets - {frozenset()}) > PLANES:
        return (f"{file}: its floor shapes have {len(sets - {frozenset()})} different sets of layers over them, and "
                f"a room can hide characters behind {PLANES} at most: give more shapes the same layers")
    # The floor is in one piece: every shape is joined to the others, through those it is joined to.
    if floor:
        ids = list(floor)
        reached, queue = {ids[0]}, [ids[0]]
        while queue:
            here = queue.pop()
            for other in ids:
                if other not in reached and joined(floor[here], floor[other]):
                    reached.add(other)
                    queue.append(other)
        apart = [i for i in ids if i not in reached]
        if apart:
            return (f"{file}: the floor is in pieces: {apart[0]!r} isn't joined to {ids[0]!r}, nor to any shape "
                    f"that is. Shapes are joined where a side of each lies along the same level or upright line, "
                    f"sharing a stretch of it: not on a slant, at a corner, or by overlapping")

    def on_floor(point: list[float]) -> bool:
        p = _in_world([_point(point)], screens)[0]
        return any(inside(p, shape) for shape in floor.values())

    exits = {e["to"] for e in room.get("exits", [])}
    for spot in layout.get("spots", []):
        x, y, w, h = spot["area"]
        if x + w > 1 + EPSILON or y + h > 1 + EPSILON:
            return f"{file}: the spot {spot['id']!r} reaches past the room's edge"
        if floor and "stand" in spot and not on_floor(spot["stand"]):
            return f"{file}: the spot {spot['id']!r} is used standing off the floor: put its stand point on it"
        if "exit" in spot and spot["exit"] not in exits:
            return (f"{file}: the spot {spot['id']!r} is a way out to {spot['exit']!r}, which isn't one of the "
                    f"room's exits")
        if "item" in spot and spot["item"] not in items:
            return (f"{file}: the spot {spot['id']!r} holds {spot['item']!r}, which isn't one of the items "
                    f"(items/{spot['item']}.json)")
    for point in layout.get("points", []):
        if floor and not on_floor(point["at"]):
            return f"{file}: the point {point['id']!r} is off the floor: put it on it"
    spotted = {s["exit"] for s in layout.get("spots", []) if "exit" in s}
    for exit in room.get("exits", []):
        if exit["to"] not in spotted:
            return (f"{file}: the way out to {exit['to']!r} has no spot in the layout: say where the player "
                    f"finds it (a spot whose exit is {exit['to']!r})")
    return None


def lying_problem(file: str, id: str, lying: dict[str, list[str]]) -> str | None:
    """What is wrong with the room `id` (its file `file`) for the items
    lying in it (`lying`, from items_lying): an item lying in another room
    as well."""
    for item, where in lying.items():
        if id in where and len(where) > 1:
            others = ", ".join(repr(r) for r in where if r != id)
            return f"{file}: {item!r} lies here and in {others} too: an item lies in one room"
    return None


def items_lying(rooms: dict[str, dict | None]) -> dict[str, list[str]]:
    """Each item lying in the rooms' layouts, with the rooms it lies in."""
    lying: dict[str, list[str]] = {}
    for id, room in sorted(rooms.items()):
        for spot in ((room or {}).get("layout") or {}).get("spots", []):
            if "item" in spot:
                lying.setdefault(spot["item"], []).append(id)
    return lying


# Which way each facing points on the picture.
FACING = {"left": (-1, 0), "right": (1, 0), "back": (0, -1), "front": (0, 1)}

# What `draw` colours each kind of thing in.
COLOURS = {"floor": (143, 168, 240), "closed": (150, 150, 160), "layer": (90, 96, 110), "exit": (230, 160, 40),
           "item": (170, 110, 230), "fixture": (40, 160, 190), "scenery": (130, 130, 140), "point": (60, 170, 110)}


def draw(room: dict, out: Path, height: int = 480) -> Path:
    """A picture of `room`'s layout, written to `out` (PNG): its floor, the
    layers in front, its spots by kind (ways out, items, fixtures,
    scenery) with the points the player stands at, and its named points,
    each labelled with its id. A room view is `height` pixels high."""
    from PIL import Image, ImageDraw, ImageFont

    layout = room["layout"]
    width = round(height * layout["screens"] * SCREEN[0] / SCREEN[1])
    image = Image.new("RGB", (width + 1, height + 1), (250, 250, 247))
    pen = ImageDraw.Draw(image, "RGBA")
    font = ImageFont.load_default(size=max(12, height // 32))
    at = lambda p: (p[0] * width, p[1] * height)  # noqa: E731
    for screen in range(1, int(layout["screens"] + 0.999)):
        x = screen * height * SCREEN[0] / SCREEN[1]
        for y in range(0, height, 12):
            pen.line([(x, y), (x, y + 6)], fill=(200, 200, 200))
    for shape in layout.get("floor", []):
        corners = [at(c) for c in shape["corners"]]
        colour = COLOURS["closed" if shape.get("closed") else "floor"]
        pen.polygon(corners, fill=(*colour, 70), outline=colour, width=2)
        cx = sum(x for x, _ in corners) / len(corners)
        cy = sum(y for _, y in corners) / len(corners)
        size = shape.get("size")
        said = "" if size is None else f" {size:g}" if isinstance(size, (int, float)) \
            else f" {size['back']:g} to {size['front']:g}"
        pen.text((cx, cy), f"{shape['id']}{said}{' (closed)' if shape.get('closed') else ''}", fill=colour,
                 font=font, anchor="mm")
    for layer in layout.get("layers", []):
        pen.polygon([at(c) for c in layer["shape"]], fill=(*COLOURS["layer"], 120), outline=COLOURS["layer"])
        x, y = at(layer["shape"][0])
        pen.text((x + 4, y + 4), f"in front: {layer['id']}", fill=(40, 40, 40), font=font)
    for spot in layout.get("spots", []):
        kind = "exit" if "exit" in spot else "item" if "item" in spot else "scenery" if spot.get("scenery") \
            else "fixture"
        x, y, w, h = spot["area"]
        colour = COLOURS[kind]
        pen.rectangle([at((x, y)), at((x + w, y + h))], outline=colour, width=2)
        pen.text((at((x, y))[0] + 3, at((x, y))[1] - 2), spot["id"], fill=colour, font=font, anchor="lb")
        if "stand" in spot:
            sx, sy = at(spot["stand"])
            pen.ellipse([sx - 5, sy - 5, sx + 5, sy + 5], fill=colour)
            dx, dy = FACING.get(spot.get("facing"), (0, 0))
            if dx or dy:
                pen.line([(sx, sy), (sx + dx * 14, sy + dy * 14)], fill=colour, width=3)
    for point in layout.get("points", []):
        px, py = at(point["at"])
        pen.line([(px - 6, py - 6), (px + 6, py + 6)], fill=COLOURS["point"], width=2)
        pen.line([(px - 6, py + 6), (px + 6, py - 6)], fill=COLOURS["point"], width=2)
        pen.text((px + 8, py), point["id"], fill=COLOURS["point"], font=font, anchor="lm")
    pen.rectangle([0, 0, width, height], outline=(60, 60, 60))
    out.parent.mkdir(parents=True, exist_ok=True)
    image.save(out)
    return out
