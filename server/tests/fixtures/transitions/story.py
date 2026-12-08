# SPDX-License-Identifier: GPL-3.0-or-later
"""Transitions: rooms come and go by an iris; the garden pushes the shed out
when the player goes out; the shed dims with its light off (a fade, which
the garden's daylight undoes); the sun sets at the end (a screen effect
out, a tint, a screen effect in)."""

from maniac.sdk.story import (
    USE,
    Cursor,
    Game,
    Transition,
    VerbGrid,
    clear_flag,
    end_game,
    fade,
    say,
    screen_in,
    screen_out,
    set_flag,
    when,
)

game = Game("Transitions", font="text", interface=VerbGrid(), cursor=Cursor("cursor.bmp", hotspot=(7, 7)),
            transition=Transition("iris", "iris"))   # rooms go and come by an iris
hero = game.actor("hero", "you", costume="hero", walk_speed=(4, 2))
game.player = hero
dark = game.flag("shedDark")

shed = game.room("Shed", scene="shed")
garden = game.room("Garden", scene="garden")
# Out into the garden, the garden pushes the shed out of the screen: the
# shed stays on screen ("none") for it to push.
shed.exit("door", "the door", to=garden, at="from_shed", transition=Transition("none", "scroll_left"))
garden.exit("shed_door", "the shed", to=shed, at="from_garden")

# The light: off, the shed dims (the screen's brightness, which stays as it
# is across rooms: the shed sets it on entering, the garden brings daylight
# back).
DARK = 96
switch = shed.object("light_switch", "the switch", area="switch")
switch.on(USE, when(dark, clear_flag(dark), say("On."), fade(255),
                    otherwise=[set_flag(dark), say("Off."), fade(DARK)]))
shed.on_enter(when(dark, fade(DARK, seconds=0)))
garden.on_enter(fade(255))

# The end: the sun sets. The garden dissolves away, comes back tinted.
SUNSET = (255, 170, 120)
bench = garden.object("bench", "the bench")
bench.on(USE, say("Time for a rest."), screen_out("dissolve"), fade(SUNSET, seconds=0),
         screen_in("dissolve"), end_game("THE END"))

game.start(shed, at="start")
