# SPDX-License-Identifier: GPL-3.0-or-later
"""Solvability: cross to the island on the ferry. A fixture for the solver
(maniac.stash.solve) and its engine check: a counter a condition compares (the
bell, rung by a game action written in ScummC with its `effect`), an actor
who arrives when it reaches three, two items made into a third, an item
lying in a room, a drawer that opens, and a dialogue with lines said once,
a line offered on a condition, a node to go to and what happens after the
dialogue ends. Its playtest is the walkthrough the solver finds
(tools/maniac solve tests/stash/fixtures/solvability --playtest ...)."""

from maniac.stash.story import (
    OPEN,
    TALK_TO,
    USE,
    Cursor,
    Game,
    VerbGrid,
    action,
    add,
    end_game,
    give,
    has,
    is_state,
    place,
    say,
    set_flag,
    set_state,
    take,
    talk,
    when,
)

game = Game("Solvability", font="text", interface=VerbGrid(), cursor=Cursor("cursor.bmp", hotspot=(7, 7)))
hero = game.actor("hero", "you", costume="hero", walk_speed=(4, 2))
ferryman = game.actor("ferryman", "the ferryman", costume="ferryman", talk_color=14)
game.player = hero

rings = game.counter("rings")
paid = game.flag("paid")
left = game.item("left_half", "the left half")
right = game.item("right_half", "the right half")
ticket = game.item("ticket", "the ticket")
left.look("Half a ferry ticket.")
right.look("The other half of a ticket.")
ticket.look("One ferry crossing.")
left.on(USE, right, take(left), take(right), give(ticket), say("Good as new."))

quay = game.room("Quay", scene="quay")
hut = game.room("Hut", scene="hut")
quay.exit("hut_door", "the hut", to=hut, at="from_quay")
hut.exit("door", "the door", to=quay, at="from_hut")
hut.item(left)

drawer = hut.object("drawer", "the drawer", states=["closed", "open"])
drawer.on(OPEN, when(is_state(drawer, "open"), say("Nothing else in it."),
                     otherwise=[set_state(drawer, "open"), give(right), say("A torn ticket.")]))


@action(changes=[rings], effect=add(rings, 1))
def ring():
    """The bell: written in ScummC, counted in `rings`."""
    return "rings += 1;"


bell = quay.object("bell", "the bell", look="For calling the ferry.")
bell.on(USE, ring(), say("Ding!"),
        when(rings.equals(3), place(ferryman, "ferryman"), say("Coming!", by=ferryman)))

chat = game.dialogue("chat")
hello = chat.node("hello")
hello.option("Who are you?", say("The ferryman.", by=ferryman), once=True)
hello.option("Take me across.", to="fare")
hello.option("Bye.", end=True)
fare = chat.node("fare")
fare.option("Here's my ticket.", take(ticket), set_flag(paid), say("Step aboard.", by=ferryman),
            when=has(ticket), end=True)
fare.option("I'll be back.", to="hello", say=False)
ferryman.on(TALK_TO, talk(chat), when(paid, say("To the island!"), end_game("THE END")))

game.start(quay, at="start")
