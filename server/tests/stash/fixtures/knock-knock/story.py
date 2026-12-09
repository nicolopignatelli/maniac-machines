# SPDX-License-Identifier: GPL-3.0-or-later
"""Knock Knock: the smallest complete Maniac Machines game.
One room, one hero, one door, one joke."""

from maniac.stash.story import (
    LOOK_AT,
    USE,
    WALK_TO,
    Cursor,
    Game,
    VerbRow,
    cutscene,
    end_game,
    hide,
    once,
    place,
    play,
    say,
    set_state,
    stop,
    walk_to,
)

# The verbs in a row under the room, the sentence line above them.
game = Game("Knock Knock", font="text",
            interface=VerbRow([WALK_TO, LOOK_AT, USE], x=[24, 128, 240]),
            cursor=Cursor("cursor.bmp", hotspot=(7, 7)))

# 30 frames a second, 2 px a frame: 60 px a second. One walk cycle covers
# 24 px (two 12 px steps), i.e. 12 frames; with four poses that is a new pose
# every 3 frames.
hero = game.actor("hero", "you", costume="hero", walk_speed=(2, 1), anim_speed=3)
host = game.actor("host", talk_color=14, ignore_boxes=True)  # behind the door: never seen, only heard
game.player = hero
intro_done = game.flag("introDone")
knock = game.sound("knock")  # knock.voc, made by assets.py
hum = game.sound("hum")
theme = game.music("theme")  # theme.mid, made by assets.py

street = game.room("Street", scene="street")
street.music = theme  # loops while the player is in the street
street.on_enter(
    place(host, "host"),
    place(hero, "start"),  # the intro walk passes behind the street lamp
    once(intro_done, cutscene(walk_to("arrive"), say("This is the place."))),
)

lamp = street.object("lamp", "the street lamp")  # painted into the background
lamp.on(LOOK_AT, play(hum), say("It hums. Somewhere a moth is very happy."), stop(hum))
lamp.on(USE, say("It's bolted to the pavement."))

door = street.object("door", "the door", states=["closed", "open"])
door.on(LOOK_AT, say("A sturdy wooden door. The porch light is on."))
door.on(USE, cutscene(
    play(knock, wait=True),
    say("Knock knock."),
    say("Who's there?", by=host),
    say("..."),
    say("I forgot the rest of the joke."),
    set_state(door, "open"),
    say("Then come in and remember it over soup.", by=host),
    walk_to("inside"),
    hide(hero),
    set_state(door, "closed"),
    end_game("THE END", at=(160, 40)),
))

game.start(street)
