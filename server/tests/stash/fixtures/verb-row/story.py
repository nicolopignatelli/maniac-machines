# SPDX-License-Identifier: GPL-3.0-or-later
"""Verb Row: the compact interface with an inventory. One row of verbs under
the sentence line, a row of six inventory slots under them, and seven things
to carry, so the row scrolls."""

from maniac.stash.story import LOOK_AT, PICK_UP, USE, WALK_TO, Cursor, Game, VerbRow, say

game = Game("Verb Row", font="text", interface=VerbRow([WALK_TO, LOOK_AT, PICK_UP, USE]),
            cursor=Cursor("cursor.bmp", hotspot=(7, 7)))
hero = game.actor("hero", "you", costume="hero", walk_speed=(4, 2))
game.player = hero

beach = game.room("Beach", scene="beach")
boat = beach.object("boat", "the boat", look="Pulled up on the sand.")
for name in ("shell", "pebble", "starfish", "feather", "bottle"):
    game.item(name, f"the {name}", carried=True).look(f"A {name}.")
rope = game.item("rope", "the rope")
bucket = game.item("bucket", "the bucket")
beach.item(rope)
beach.item(bucket)
bucket.look("A red bucket.")
rope.on(USE, boat, say("The boat won't drift off now."))

game.start(beach, at="start")
