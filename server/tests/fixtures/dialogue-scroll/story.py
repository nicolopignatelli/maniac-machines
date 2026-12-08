# SPDX-License-Identifier: GPL-3.0-or-later
"""Dialogue Scroll: a dialogue node with more lines than the verb grid shows
(seven lines, four rows), scrolled by arrows beside them."""

from maniac.sdk.story import TALK_TO, Cursor, Game, VerbGrid, place, say, talk

game = Game("Dialogue Scroll", font="text", interface=VerbGrid(), cursor=Cursor("cursor.bmp", hotspot=(7, 7)))
hero = game.actor("hero", "you", costume="hero")
keeper = game.actor("keeper", "the keeper", costume="keeper", talk_color=10)
game.player = hero

lamp_room = game.room("LampRoom", scene="lamp_room")
lamp_room.on_enter(place(keeper, "keeper"))

chat = game.dialogue("chat")
questions = chat.node("questions")
for word in ("one", "two", "three", "four", "five"):
    questions.option(f"Question {word}?", say(f"Answer {word}.", by=keeper))
questions.option("Just once?", say("Only once.", by=keeper), once=True)
questions.option("Bye.", end=True)
keeper.on(TALK_TO, talk(chat))

game.start(lamp_room, at="start")
