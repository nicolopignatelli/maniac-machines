# SPDX-License-Identifier: GPL-3.0-or-later
"""Right Click: the right mouse button uses each thing's own verb, shown
highlighted while the pointer is on it: Talk to for the robot, Walk to
through the door, Pick up for the nail on the floor, Open for the toolbox,
Look at for the rest, and Use for the wrench, which says so."""

from maniac.sdk.story import (
    OPEN,
    TALK_TO,
    USE,
    Cursor,
    Game,
    VerbGrid,
    is_state,
    place,
    say,
    set_state,
    when,
)

game = Game("Right Click", font="text", interface=VerbGrid(), cursor=Cursor("cursor.bmp", hotspot=(7, 7)))
hero = game.actor("hero", "you", costume="hero", walk_speed=(4, 2))
robot = game.actor("robot", "the robot", costume="robot", talk_color=10)
game.player = hero

workshop = game.room("Workshop", scene="workshop")
yard = game.room("Yard", scene="yard")
workshop.on_enter(place(robot, "robot"))
workshop.exit("door", "the door", to=yard, at="from_workshop")
yard.exit("workshop_door", "the workshop", to=workshop, at="from_yard")

toolbox = workshop.object("toolbox", "the toolbox", states=["closed", "open"])
toolbox.on(OPEN, when(is_state(toolbox, "open"), say("It's open."),
                      otherwise=[set_state(toolbox, "open"), say("Spanners, mostly.")]))
workshop.object("poster", "the poster", look="A robot, in a hat.")
nail = game.item("nail", "the nail")
workshop.item(nail)
nail.look("Bent.")
robot.on(TALK_TO, say("Beep.", by=robot))

game.item("note", "the note", carried=True).look("Fix the robot's hat.")
wrench = game.item("wrench", "the wrench", carried=True)
wrench.look("Adjustable.")
wrench.right_click(USE)
wrench.on(USE, robot, say("Tighter.", by=robot))

game.start(workshop, at="start")
