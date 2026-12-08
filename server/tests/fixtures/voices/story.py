# SPDX-License-Identifier: GPL-3.0-or-later
"""Voices: both actors speak aloud with eSpeak NG, except for the
gardener's "Here.", which the game has a recording of (assets.py makes it);
their mouths move with what they say."""

from maniac.sdk.story import TALK_TO, Cursor, Game, VerbGrid, Voice, place, say

game = Game("Voices", font="text", interface=VerbGrid(), cursor=Cursor("cursor.bmp", hotspot=(7, 7)))
hero = game.actor("hero", "you", costume="hero", voice=Voice("en-gb", pitch=55))
gardener = game.actor("gardener", "the gardener", costume="gardener", talk_color=10,
                      voice=Voice("en-gb", variant="grandpa", pitch=35, speed=150))
game.player = hero

lawn = game.room("Lawn", scene="lawn")
lawn.on_enter(place(gardener, "gardener"))
lawn.object("sign", "the sign", look="Keep off the grass.")
gardener.on(TALK_TO, say("Hello."), say("Mind the roses!", by=gardener), say("Here.", by=gardener))

game.start(lawn, at="start")
