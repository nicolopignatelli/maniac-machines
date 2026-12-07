# SPDX-License-Identifier: GPL-3.0-or-later
"""Greenhouse: water the roses before the gardener's tea break ends.

A test fixture for what the story layer offers beyond Knock Knock: the
classic verb grid, an inventory (an item carried from the start, one lying
in a room, ones given by actions), two-object verbs (Use ... with,
Give ... to), a dialogue graph, two rooms with exits, a condition, a
game action written in ScummC, a tune per room on General MIDI, a
garden wider than the screen: the camera follows the player, and pans to
the gardener the first time; voices: both speak aloud (eSpeak NG),
except for the gardener's "Here.", which the game has a recording of
(assets.py makes it); and the scene's depth and colour: a path where
actors get smaller further back, a pond whose water flows (a colour
cycle) and a pulsing lamp in the shed that a switch stops and starts."""

from maniac.story import (
    GIVE,
    LOOK_AT,
    OPEN,
    TALK_TO,
    USE,
    Cursor,
    Game,
    VerbGrid,
    Voice,
    action,
    cutscene,
    end_game,
    follow,
    give,
    is_running,
    is_state,
    not_,
    once,
    pan_to,
    place,
    say,
    set_flag,
    set_state,
    start,
    stop,
    take,
    talk,
    when,
)

game = Game("Greenhouse", font="text", interface=VerbGrid(), cursor=Cursor("cursor.bmp", hotspot=(7, 7)),
            music="gm")

hero = game.actor("hero", "you", costume="hero", walk_speed=(4, 2), voice=Voice("en-gb", pitch=55))
gardener = game.actor("gardener", "the gardener", costume="gardener", talk_color=10,
                      voice=Voice("en-gb", variant="grandpa", pitch=35, speed=150))
game.player = hero

note = game.item("note", "the note", carried=True)
key = game.item("key", "the key")
gloves = game.item("gloves", "the gloves")
can = game.item("can", "the watering can")
glad = game.flag("gardenerHasGloves")
key_given = game.flag("keyGiven")
met = game.flag("gardenerSeen")
waterings = game.counter("waterings")

note.look("Water the roses. The key is with me. - G.")
key.look("A small brass key.")
gloves.look("Gardening gloves, a bit muddy.")
can.look("Full of water.")

# -- the shed --------------------------------------------------------------------------
shed = game.room("Shed", scene="shed")
garden = game.room("Garden", scene="garden")
shed.music = game.music("shed_theme")       # each room its tune: entering one stops the other's
garden.music = game.music("garden_theme")

cabinet = shed.object("cabinet", "the cabinet", states=["locked", "open"])
cabinet.on(LOOK_AT, when(is_state(cabinet, "open"), say("Empty now."), otherwise=say("Locked.")))
cabinet.on(OPEN, when(is_state(cabinet, "open"), say("It is open."), otherwise=say("It's locked.")))
key.on(USE, cabinet,
       set_state(cabinet, "open"), take(key), give(gloves), say("The gloves were inside."))
shed.exit("door", "the door", to=garden, at="from_shed")
lamp = shed.cycle("lamp")                   # the scene's pulsing lamp: a colour cycle
switch = shed.object("lamp_switch", "the switch", area="switch")
switch.on(USE, when(is_running(lamp), stop(lamp), say("Off."), otherwise=[start(lamp), say("On.")]))

# -- the garden -------------------------------------------------------------------------
garden.on_enter(place(gardener, "gardener"),
                once(met, cutscene(pan_to(gardener), say("Mind the roses!", by=gardener), follow())))
garden.exit("shed_door", "the shed", to=shed, at="from_garden")
garden.item(can)
flowerbed = garden.object("flowerbed", "the roses", look="Thirsty roses.")
garden.object("pond", "the pond", look="The water ripples.")   # at the far end of the path


@action(changes=[waterings])
def water(times):
    """Pour: written in ScummC, counted in `waterings`."""
    return "\n".join([f"waterings += {times};", "egoSay(\"Glug.\");", "waitForMessage();"])


can.on(USE, flowerbed, water(1),
       when(glad, say("That's them done."), end_game("THE END"),
            otherwise=say("The gardener should see this.")))

chat = game.dialogue("chat")
hello = chat.node("hello")
hello.option("Who are you?", say("The gardener. On my tea break.", by=gardener), once=True)
hello.option("Can I help?", to="help")
hello.option("Bye.", end=True)
help_ = chat.node("help")
help_.option("What needs doing?", say("Water the roses. My gloves are in the shed cabinet.", by=gardener))
help_.option("I'll need the key.", say("Here.", by=gardener), give(key), set_flag(key_given),
             when=not_(key_given))
help_.option("Back.", to="hello", say=False)
gardener.on(TALK_TO, talk(chat))
gloves.on(GIVE, gardener, take(gloves), set_flag(glad), say("Thank you!", by=gardener))

game.start(shed, at="start")
