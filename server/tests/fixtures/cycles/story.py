# SPDX-License-Identifier: GPL-3.0-or-later
"""Cycles: a lamp in the shed pulses backward (a colour cycle) and a switch
stops and starts it; it stays as the switch left it across visits and
saves. The garden's pond flows forward."""

from maniac.sdk.story import USE, Cursor, Game, VerbGrid, is_running, say, start, stop, when

game = Game("Cycles", font="text", interface=VerbGrid(), cursor=Cursor("cursor.bmp", hotspot=(7, 7)))
hero = game.actor("hero", "you", costume="hero", walk_speed=(4, 2))
game.player = hero

shed = game.room("Shed", scene="shed")
garden = game.room("Garden", scene="garden")
shed.exit("door", "the door", to=garden, at="from_shed")
garden.exit("shed_door", "the shed", to=shed, at="from_garden")

lamp = shed.cycle("lamp")
switch = shed.object("lamp_switch", "the switch", area="switch")
switch.on(USE, when(is_running(lamp), stop(lamp), say("Off."), otherwise=[start(lamp), say("On.")]))

game.start(shed, at="start")
