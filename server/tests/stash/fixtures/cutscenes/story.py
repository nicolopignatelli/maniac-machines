# SPDX-License-Identifier: GPL-3.0-or-later
"""Cutscenes: talking to the captain starts a cutscene that does a bit of
everything a cutscene can (lines, a counter, items, a condition, a horn and
a looping shanty, a pan and a follow, a fade, walks to an object and to an
actor, a colour cycle stopped, a screen effect, a game action). Esc skips
it, leaving the game as the whole cutscene would."""

from maniac.stash.story import (
    TALK_TO,
    Cursor,
    Game,
    VerbGrid,
    add,
    cutscene,
    face,
    fade,
    follow,
    give,
    has,
    pan_to,
    pause,
    place,
    play,
    say,
    screen_in,
    screen_out,
    scumm,
    set_flag,
    set_state,
    stop,
    take,
    walk_to,
    when,
)

game = Game("Cutscenes", font="text", interface=VerbGrid(), cursor=Cursor("cursor.bmp", hotspot=(7, 7)))
hero = game.actor("hero", "you", costume="hero", walk_speed=(4, 2))
captain = game.actor("captain", "the captain", costume="captain", talk_color=10)
game.player = hero
ticket = game.item("ticket", "the ticket")
coin = game.item("coin", "the coin", carried=True)
boarded = game.flag("boarded")
waves = game.counter("waves")
horn = game.sound("horn")
shanty = game.music("shanty")

pier = game.room("Pier", scene="pier")
pier.on_enter(place(captain, "captain"))
boat = pier.object("boat", "the boat")
gangway = pier.object("gangway", "the gangway", states=["up", "down"])
water = pier.cycle("water")

captain.on(TALK_TO, cutscene(
    say("Ahoy! A ticket for a coin.", by=captain),
    add(waves),
    play(horn),
    take(coin),
    give(ticket),
    when(has(ticket), set_flag(boarded), say("Welcome aboard.", by=captain),
         otherwise=say("No ticket, no boat.", by=captain)),
    play(shanty, loop=True),
    set_state(gangway, "down"),
    pan_to(boat),
    say("She's a beauty.", by=captain),
    fade(160),
    walk_to(pier.at("deck")),
    walk_to(gangway),
    walk_to(captain),
    face("east"),
    stop(water),
    pause(0.5),
    screen_out("dissolve"),
    screen_in("dissolve"),
    scumm("waves += 10;", changes=[waves]),
    follow(),
    say("Off we go."),
))

game.start(pier, at="start")
