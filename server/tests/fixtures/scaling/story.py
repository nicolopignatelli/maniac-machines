# SPDX-License-Identifier: GPL-3.0-or-later
"""Scaling: a path back to a pond, where the player gets smaller the
further back they go (a walkbox with a Scale)."""

from maniac.sdk.story import Cursor, Game, VerbGrid

game = Game("Scaling", font="text", interface=VerbGrid(), cursor=Cursor("cursor.bmp", hotspot=(7, 7)))
hero = game.actor("hero", "you", costume="hero", walk_speed=(4, 2))
game.player = hero

lawn = game.room("Lawn", scene="lawn")
lawn.object("pond", "the pond", look="The water ripples.")   # at the far end of the path

game.start(lawn, at="start")
