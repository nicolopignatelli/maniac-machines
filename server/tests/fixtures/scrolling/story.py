# SPDX-License-Identifier: GPL-3.0-or-later
"""Scrolling: a garden 720 pixels wide. The camera follows the player, and
the first time pans to the gardener at the far end and back (a cutscene)."""

from maniac.sdk.story import Cursor, Game, VerbGrid, cutscene, follow, once, pan_to, place, say

game = Game("Scrolling", font="text", interface=VerbGrid(), cursor=Cursor("cursor.bmp", hotspot=(7, 7)))
hero = game.actor("hero", "you", costume="hero", walk_speed=(4, 2))
gardener = game.actor("gardener", "the gardener", costume="gardener", talk_color=10)
game.player = hero
met = game.flag("gardenerSeen")

garden = game.room("Garden", scene="garden")
garden.on_enter(place(gardener, "gardener"),
                once(met, cutscene(pan_to(gardener), say("Mind the roses!", by=gardener), follow())))
garden.object("can", "the watering can", look="Empty.")
garden.object("flowerbed", "the roses", look="Thirsty roses.")

game.start(garden, at="start")
