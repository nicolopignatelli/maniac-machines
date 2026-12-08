# SPDX-License-Identifier: GPL-3.0-or-later
"""Music: General MIDI (music="gm"), a tune per room: entering one stops
the other's."""

from maniac.sdk.story import Cursor, Game, VerbGrid

game = Game("Music", font="text", interface=VerbGrid(), cursor=Cursor("cursor.bmp", hotspot=(7, 7)),
            music="gm")
hero = game.actor("hero", "you", costume="hero", walk_speed=(4, 2))
game.player = hero

shed = game.room("Shed", scene="shed")
garden = game.room("Garden", scene="garden")
shed.music = game.music("shed_theme")
garden.music = game.music("garden_theme")
shed.exit("door", "the door", to=garden, at="from_shed")
garden.exit("shed_door", "the shed", to=shed, at="from_garden")

game.start(shed, at="start")
