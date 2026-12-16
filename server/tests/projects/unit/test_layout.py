# SPDX-License-Identifier: GPL-3.0-or-later
"""A room's layout: what its schema can't tell, and its picture."""

import tempfile
import unittest
from pathlib import Path

from maniac.projects import layout, schemas
from maniac.projects.model import rooms_problem

FILE = "rooms/kitchen.json"
FLOOR = [{"id": "floor", "corners": [[0.1, 0.6], [0.9, 0.6], [1, 1], [0, 1]], "size": {"back": 0.6, "front": 1}}]


def room(**layout_):
    return {"name": "Kitchen", "place": "house", "exits": [{"to": "hall", "side": "left"}],
            "layout": {"screens": 1, "floor": FLOOR,
                       "spots": [{"id": "door", "name": "door", "area": [0, 0.3, 0.1, 0.5], "stand": [0.05, 0.9],
                                  "facing": "left", "exit": "hall"}], **layout_}}


class LayoutTest(unittest.TestCase):
    def problem(self, data, items=frozenset({"key"})):
        return layout.layout_problem(FILE, data, set(items))

    def test_a_room_with_no_layout_or_a_sound_one_has_no_problem(self):
        self.assertIsNone(self.problem({"name": "K", "place": "house"}))
        self.assertIsNone(self.problem(room()))
        self.assertIsNone(self.problem(room(
            spots=[{"id": "door", "name": "door", "area": [0, 0.3, 0.1, 0.5], "exit": "hall"},
                   {"id": "key", "name": "key", "area": [0.5, 0.5, 0.05, 0.05], "stand": [0.5, 0.8], "item": "key"},
                   {"id": "flag", "name": "flag", "area": [0.7, 0.1, 0.1, 0.1], "scenery": True,
                    "states": ["still", "waving"]}],
            layers=[{"id": "table", "shape": [[0.4, 0.8], [0.6, 0.8], [0.6, 1]], "over": ["floor"]}],
            points=[{"id": "arrive", "at": [0.5, 0.9]}])))

    def test_ids_are_unique_among_their_kind(self):
        self.assertEqual(self.problem(room(points=[{"id": "p", "at": [0.5, 0.9]}, {"id": "p", "at": [0.5, 0.8]}])),
                         f"{FILE}: its layout's points use the id 'p' more than once")

    def test_a_floor_shape_neither_crosses_itself_nor_turns_in(self):
        for corners in ([[0, 0.6], [1, 1], [1, 0.6], [0, 1]],            # edges that cross
                        [[0, 0.6], [1, 0.6], [0.5, 0.7], [0.5, 1]],       # a corner turning in
                        [[0, 0.6], [0.5, 0.6], [1, 0.6], [0.2, 0.6]]):    # no area
            self.assertEqual(self.problem(room(floor=[{"id": "floor", "corners": corners}])),
                             f"{FILE}: the floor shape 'floor' has edges that cross or a corner that turns in: give "
                             "its corners in order around it, and split a shape that bends into shapes that don't",
                             corners)
        triangle = [[0, 0.6], [1, 1], [0, 1], [0, 1]]                     # two corners at one point
        self.assertIsNone(self.problem(room(floor=[{"id": "floor", "corners": triangle}],
                                            spots=[{"id": "door", "name": "d", "area": [0, 0, 0.1, 0.1],
                                                    "stand": [0.1, 0.9], "exit": "hall"}])))

    def test_the_floor_is_in_one_piece(self):
        far = {"id": "far", "corners": [[0, 0.1], [0.2, 0.1], [0.2, 0.2], [0, 0.2]]}
        pieces = (f"{FILE}: the floor is in pieces: 'far' isn't joined to 'floor', nor to any shape that is. Shapes "
                  "are joined where a side of each lies along the same level or upright line, sharing a stretch of "
                  "it: not on a slant, at a corner, or by overlapping")
        self.assertEqual(self.problem(room(floor=[*FLOOR, far])), pieces)
        joined = {"id": "path", "corners": [[0.4, 0.3], [0.6, 0.3], [0.6, 0.6], [0.4, 0.6]]}   # a level side shared
        closed = {"id": "bridge", "corners": [[0.4, 0.1], [0.6, 0.1], [0.6, 0.3], [0.4, 0.3]], "closed": True}
        self.assertIsNone(self.problem(room(floor=[*FLOOR, joined, closed])))
        upright = {"id": "far", "corners": [[0.9, 0.6], [1, 0.6], [1, 1], [0.9, 1]]}     # an upright side shared
        side = [{"id": "floor", "corners": [[0.1, 0.6], [0.9, 0.6], [0.9, 1], [0, 1]]}]
        self.assertIsNone(self.problem(room(floor=[*side, upright])))
        # The engine doesn't join shapes on a slant, at a corner, or by overlapping.
        slant = {"id": "far", "corners": [[0.9, 0.6], [1, 0.6], [1, 0.9], [0.975, 0.9]]}  # along the floor's slant
        corner = {"id": "far", "corners": [[0.9, 0.4], [1, 0.4], [1, 0.6], [0.9, 0.6]]}   # at its corner only
        overlap = {"id": "far", "corners": [[0.3, 0.5], [0.5, 0.5], [0.5, 0.8], [0.3, 0.8]]}
        for shape in (slant, corner, overlap):
            self.assertEqual(self.problem(room(floor=[*FLOOR, shape])), pieces, shape)

    def test_layers_are_over_floor_shapes_there_are(self):
        self.assertEqual(self.problem(room(layers=[{"id": "t", "shape": [[0, 0], [1, 0], [1, 1]], "over": ["x"]}])),
                         f"{FILE}: the layer 't' is over the floor shape 'x', which the floor hasn't")

    def test_a_room_hides_characters_behind_seven_sets_of_layers_at_most(self):
        floor = [{"id": f"f{i}", "corners": [[i / 10, 0.6], [(i + 1) / 10, 0.6], [(i + 1) / 10, 1], [i / 10, 1]]}
                 for i in range(9)]
        layers = [{"id": f"l{i}", "shape": [[0, 0], [1, 0], [1, 1]], "over": [f"f{i}"]} for i in range(8)]
        spot = {"id": "door", "name": "d", "area": [0, 0, 0.1, 0.1], "exit": "hall"}
        self.assertEqual(self.problem(room(floor=floor, layers=layers, spots=[spot])),
                         f"{FILE}: its floor shapes have 8 different sets of layers over them, and a room can hide "
                         "characters behind 7 at most: give more shapes the same layers")
        layers[7]["over"] = ["f6", "f7", "f8"]   # f6 and f7 under l6 and l7, f8 under l7: eight sets still
        layers[6]["over"] = ["f6", "f7"]
        self.assertIsNotNone(self.problem(room(floor=floor, layers=layers, spots=[spot])))
        layers = layers[:7]
        self.assertIsNone(self.problem(room(floor=floor, layers=layers, spots=[spot])))

    def test_who_stands_stands_on_the_floor(self):
        off = room(spots=[{"id": "door", "name": "d", "area": [0, 0.3, 0.1, 0.5], "stand": [0.5, 0.2],
                           "exit": "hall"}])
        self.assertEqual(self.problem(off), f"{FILE}: the spot 'door' is used standing off the floor: put its "
                                            "stand point on it")
        self.assertEqual(self.problem(room(points=[{"id": "p", "at": [0.5, 0.1]}])),
                         f"{FILE}: the point 'p' is off the floor: put it on it")
        closeup = room(floor=[])                    # a close-up: nobody walks, so there's no floor to stand on
        closeup["layout"]["spots"][0]["stand"] = [0.5, 0.1]
        self.assertIsNone(self.problem(closeup))

    def test_a_spot_stays_in_the_room(self):
        self.assertEqual(self.problem(room(spots=[{"id": "door", "name": "d", "area": [0.95, 0, 0.1, 0.1],
                                                   "exit": "hall"}])),
                         f"{FILE}: the spot 'door' reaches past the room's edge")

    def test_spots_stand_for_exits_and_items_there_are_and_every_exit_has_one(self):
        exit_ = {"id": "door", "name": "d", "area": [0, 0, 0.1, 0.1], "exit": "hall"}
        self.assertEqual(self.problem(room(spots=[exit_, {**exit_, "id": "hatch", "exit": "cellar"}])),
                         f"{FILE}: the spot 'hatch' is a way out to 'cellar', which isn't one of the room's exits")
        self.assertEqual(self.problem(room(spots=[exit_, {"id": "k", "name": "k", "area": [0, 0, 0.1, 0.1],
                                                          "item": "lamp"}])),
                         f"{FILE}: the spot 'k' holds 'lamp', which isn't one of the items (items/lamp.json)")
        self.assertEqual(self.problem(room(spots=[])),
                         f"{FILE}: the way out to 'hall' has no spot in the layout: say where the player finds it "
                         "(a spot whose exit is 'hall')")

    def test_an_item_lies_in_one_room(self):
        def with_key():
            return {"layout": {"screens": 1, "spots": [{"id": "k", "name": "k", "area": [0, 0, 0.1, 0.1],
                                                        "item": "key"}]}}
        lying = layout.items_lying({"kitchen": with_key(), "hall": with_key(), "yard": None})
        self.assertEqual(lying, {"key": ["hall", "kitchen"]})
        self.assertEqual(layout.lying_problem(FILE, "kitchen", lying),
                         f"{FILE}: 'key' lies here and in 'hall' too: an item lies in one room")
        self.assertIsNone(layout.lying_problem(FILE, "yard", lying))

    def test_a_wide_room_is_measured_as_it_looks(self):
        # A shape square on a room two screens wide is no square in proportions; crossings are judged as drawn.
        wide = room(screens=2)
        self.assertIsNone(self.problem(wide))

    def test_its_picture_shows_it(self):
        data = room(layers=[{"id": "t", "shape": [[0.4, 0.8], [0.6, 0.8], [0.6, 1]], "over": ["floor"]}],
                    points=[{"id": "arrive", "at": [0.5, 0.9]}])
        data["layout"]["screens"] = 2
        with tempfile.TemporaryDirectory() as folder:
            out = layout.draw(data, Path(folder) / "kitchen.png", height=200)
            from PIL import Image
            with Image.open(out) as image:
                self.assertEqual(image.size, (641, 201))


class DiagonalSidesTest(unittest.TestCase):
    def test_diagonal_ways_agree_on_opposite_diagonals(self):
        for side, opposite in (("back-left", "front-right"), ("back-right", "front-left")):
            kitchen = {"name": "K", "place": "house", "exits": [{"to": "hall", "side": side}]}
            hall = {"name": "H", "place": "house", "exits": [{"to": "kitchen", "side": opposite}]}
            self.assertIsNone(rooms_problem(FILE, kitchen, {"house"}, {"kitchen": kitchen, "hall": hall}))
            self.assertIsNone(rooms_problem("rooms/hall.json", hall, {"house"}, {"kitchen": kitchen, "hall": hall}))


class LayoutSchemaTest(unittest.TestCase):
    def problem(self, data) -> str | None:
        return schemas.problem("room", FILE, data)

    def test_a_layout_is_as_its_schema_has_it(self):
        self.assertIsNone(self.problem(room()))
        self.assertIsNone(self.problem({"name": "K", "place": "house", "layout": {"screens": 1}}))
        for layout_ in ({}, {"screens": 0.5},
                        {"screens": 1, "floor": [{"id": "f", "corners": [[0, 0], [1, 0], [1, 1]]}]},
                        {"screens": 1, "floor": [{"id": "f", "corners": [[0, 0], [2, 0], [1, 1], [0, 1]]}]},
                        {"screens": 1, "floor": [{"id": "f", "corners": [[0, 0], [1, 0], [1, 1], [0, 1]], "size": 0}]},
                        {"screens": 1, "spots": [{"id": "s", "name": "s", "area": [0, 0, 1]}]},
                        {"screens": 1, "spots": [{"id": "s", "name": "s", "area": [0, 0, 1, 1], "exit": "h",
                                                  "item": "k"}]},
                        {"screens": 1, "spots": [{"id": "s", "name": "s", "area": [0, 0, 1, 1], "states": ["one"]}]},
                        {"screens": 1, "spots": [{"id": "s", "name": "s", "area": [0, 0, 1, 1], "facing": "north"}]},
                        {"screens": 1, "points": [{"id": "Arrive", "at": [0, 0]}]}):
            self.assertIsNotNone(self.problem({"name": "K", "place": "house", "layout": layout_}), layout_)
