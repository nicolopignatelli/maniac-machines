# SPDX-License-Identifier: GPL-3.0-or-later
"""maniac.engine.runtime.driver: approach, walking toward something off screen in a room
wider than the screen; click_object scrolling the inventory to an item."""

import unittest

from fakes import SYMBOLS, FakeBridge

from maniac.engine.build.symbols import Symbols
from maniac.engine.runtime.bridge import BridgeError
from maniac.engine.runtime.driver import Driver, edge_click, room_thing, thing_x
from maniac.engine.runtime.game import Game

SCREEN = {"w": 320, "h": 200, "main_top": 0, "main_h": 144, "scroll_x": 0, "room_w": 720, "room_h": 144}


class WideRoom(FakeBridge):
    """A 720-wide room: the player walks to where a click lands (clamped to
    the room), and the camera follows, centring on them within the room."""

    def __init__(self, door_at=8, blocked_at=None):
        super().__init__()
        self.ego_x, self.scroll, self.blocked_at = 40, 0, blocked_at
        self.objs = [{"id": 18, "name": "the door", "x": door_at, "y": 52, "w": 32, "h": 48, "untouchable": False},
                     {"id": 19, "name": "the bell", "x": 640, "y": 40, "w": 16, "h": 16, "untouchable": False}]

    def state(self):
        objs = []
        for o in self.objs:
            sx = o["x"] - self.scroll
            objs.append(dict(o, screen=[sx, o["y"], o["w"], o["h"]], on_screen=0 <= sx + o["w"] // 2 < 320))
        cam_x = self.scroll + 160
        return dict(super().state(), objects=objs, screen=dict(SCREEN, scroll_x=self.scroll),
                    ego={"id": 1, "x": self.ego_x, "y": 120, "moving": 0},
                    camera={"x": cam_x, "mode": "follow", "follows": 1},
                    actors=[{"id": 1, "name": "you", "in_room": True, "x": self.ego_x, "y": 120,
                             "on_screen": True, "drawn": {"rect": [self.ego_x - self.scroll - 8, 96, 16, 24]}}])

    def command(self, line):
        self.sent.append(line)
        if line.startswith("click "):
            x = int(line.split()[1]) + self.scroll
            if self.blocked_at is not None:
                x = min(x, self.blocked_at)
            self.ego_x = max(8, min(711, x))
            self.scroll = max(0, min(400, self.ego_x - 160)) // 8 * 8
            return {}
        if line.startswith("wait_idle"):
            return {"idle": True}
        return super().command(line)


def driver(bridge) -> Driver:
    return Driver(session=None, bridge=bridge, game=Game(bridge, SYMBOLS))  # type: ignore[arg-type]


class ApproachTest(unittest.TestCase):
    def test_walks_until_it_is_on_screen(self):
        b = WideRoom()
        reply = driver(b).run("approach bell")
        self.assertEqual(reply["walks"], 3)
        self.assertTrue(room_thing(b.state(), 19)["on_screen"])
        self.assertEqual([c for c in b.sent if c.startswith("click")], ["click 311 120"] * 3)
        self.assertEqual(driver(b).run("approach bell")["walks"], 0)  # there already

    def test_back_to_the_left(self):
        b = WideRoom()
        b.ego_x, b.scroll = 700, 400
        self.assertEqual(driver(b).run("approach 18")["walks"], 3)
        self.assertEqual(b.state()["screen"]["scroll_x"], 0)

    def test_never_clicks_on_something(self):
        # The door fills the right edge at the player's height: click left of it.
        st = WideRoom(door_at=600).state()
        st["objects"][0]["screen"] = [290, 100, 30, 40]
        self.assertEqual(edge_click(st, left=False), (287, 120))
        self.assertEqual(edge_click(st, left=True), (8, 120))
        st["objects"][0]["screen"] = [0, 0, 320, 144]
        with self.assertRaisesRegex(BridgeError, "no free spot"):
            edge_click(st, left=True)

    def test_a_blocked_way_fails(self):
        b = WideRoom(blocked_at=200)
        with self.assertRaisesRegex(BridgeError, "doesn't scroll the room"):
            driver(b).run("approach bell")
        with self.assertRaisesRegex(BridgeError, "usage: approach"):
            driver(b).run("approach")

    def test_where_things_are(self):
        st = WideRoom().state()
        self.assertEqual(thing_x(room_thing(st, 19)), 648)  # an object's middle
        self.assertEqual(thing_x(room_thing(st, 1)), 40)    # an actor's feet
        self.assertIsNone(room_thing(st, 99))


if __name__ == "__main__":
    unittest.main()


class Inventory(FakeBridge):
    """Four carried items, two slots: InvUp and InvDown scroll a row of one."""

    def __init__(self):
        super().__init__(inventory={60: "a", 61: "b", 62: "c", 63: "d"})
        self.offset = 0

    def state(self):
        verbs = [{"id": 48 + i, "name": "", "mode": "visible", "image": True, "object": 60 + self.offset + i}
                 for i in range(2)]
        verbs += [{"id": 41, "name": "^", "mode": "visible" if self.offset else "hidden", "image": False, "object": 0},
                  {"id": 42, "name": "v", "mode": "visible" if self.offset < 2 else "hidden", "image": False,
                   "object": 0}]
        return dict(super().state(), verbs=verbs)

    def command(self, line):
        if line.startswith("click_object "):
            self.sent.append(line)
            obj = int(line.split()[1])
            if not any(v["object"] == obj for v in self.state()["verbs"]):
                raise BridgeError(f"object {obj} is not in the current room nor shown by a verb")
            return {"x": 0, "y": 0}
        if line in ("click_verb 41", "click_verb 42"):
            self.sent.append(line)
            self.offset += 1 if line.endswith("42") else -1
            return {"x": 0, "y": 0}
        if line.startswith("wait_idle"):
            return {"idle": True}
        return super().command(line)


class InventoryTest(unittest.TestCase):
    def setUp(self):
        self.b = Inventory()
        symbols = Symbols(SYMBOLS.entries + [{"type": "verb", "name": "InvUp", "id": 41},
                                             {"type": "verb", "name": "InvDown", "id": 42}])
        self.d = Driver(session=None, bridge=self.b, game=Game(self.b, symbols))  # type: ignore[arg-type]

    def test_clicking_an_item_scrolls_the_inventory_to_it(self):
        self.d.run("click_object 63")
        self.assertEqual([c for c in self.b.sent if c.startswith("click")],
                         ["click_object 63", "click_verb 42", "click_verb 42", "click_object 63"])

    def test_back_up_too(self):
        self.b.offset = 2
        self.d.run("click_object 60")
        self.assertEqual(self.b.offset, 0)

    def test_an_item_not_carried_still_fails(self):
        with self.assertRaisesRegex(BridgeError, "nor shown by a verb"):
            self.d.run("click_object 70")


class StringsTest(unittest.TestCase):
    def test_the_engines_bytes_are_read_as_what_they_are(self):
        from maniac.engine.runtime.bridge import _read_strings
        # As json.loads gives them: each byte one character (\u00XX).
        name, path = "Nicolò 5€".encode("cp1252").decode("latin-1"), "/a/più.png".encode().decode("latin-1")
        got = _read_strings({"verbs": [{"name": name}], "path": path, "n": 3})
        self.assertEqual(got, {"verbs": [{"name": "Nicolò 5€"}], "path": "/a/più.png", "n": 3})


class QuoteTest(unittest.TestCase):
    def test_an_argument_with_spaces_is_one_word_for_the_bridge(self):
        from maniac.engine.runtime.bridge import quote
        self.assertEqual(quote("/Users/me/Maniac Machines/a.png"), '"/Users/me/Maniac Machines/a.png"')
        with self.assertRaises(ValueError):
            quote('say "hi"')
