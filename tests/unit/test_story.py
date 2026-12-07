# SPDX-License-Identifier: GPL-3.0-or-later
"""maniac.story and maniac.storyc: the story model, its checks and the code it becomes."""

import tempfile
import unittest
from pathlib import Path

from PIL import Image

from maniac import music, sound, voice
from maniac.assets import Palette, Scene
from maniac.story import (
    GIVE,
    LOOK_AT,
    PICK_UP,
    TALK_TO,
    USE,
    WALK_TO,
    Game,
    StoryError,
    Transition,
    VerbGrid,
    VerbRow,
    Voice,
    cutscene,
    describe,
    end_game,
    fade,
    follow,
    give,
    go_to,
    has,
    is_running,
    pan_to,
    play,
    say,
    screen_in,
    screen_out,
    set_flag,
    set_state,
    start,
    stop,
    take,
    talk,
    when,
)
from maniac.storyc import Compiler, StoryErrors, compile_story, story_line

VIEW = 144  # VerbGrid's room view


def write_scene(out: Path, name="hall", height=VIEW, icons=("key",), width=320):
    """A scene with a door (picture "open"), a key lying (picture "here"),
    a window without pictures and two points; and item icons."""
    s = Scene(name, Image.new("P", (width, height), 3))
    s.area("door", (64, 40, 32, 64), hotspot=(80, 120), facing="north",
           pictures={"open": Image.new("P", (32, 64), 5)})
    s.area("key", (160, 120, 8, 8), hotspot=(164, 130), pictures={"here": Image.new("P", (8, 8), 6)})
    s.area("window", (200, 20, 40, 30), hotspot=(220, 120))
    s.point("start", (40, 130))
    s.point("by_door", (80, 125))
    s.save(out, Palette())
    for i in icons:
        Image.new("P", (24, 16), 4).save(out / f"icon_{i}.bmp")


def small_game():
    game = Game("Test", font="text", interface=VerbGrid())
    hero = game.actor("hero", "you")
    game.player = hero
    hall = game.room("Hall", scene="hall")
    game.start(hall, at="start")
    return game, hero, hall


class ModelTest(unittest.TestCase):
    def test_verb_names_and_keys(self):
        self.assertEqual(LOOK_AT.ident, "LookAt")
        self.assertEqual(PICK_UP.ident, "PickUp")
        self.assertEqual(LOOK_AT.key, "l")
        self.assertEqual(USE.prep, "with")

    def test_errors_point_at_the_story_line(self):
        game, _, hall = small_game()
        with self.assertRaises(StoryError) as e:
            hall.object("two words", "x")
        self.assertIn("test_story.py:", str(e.exception))
        door = hall.object("door", "the door", states=["closed", "open"])
        with self.assertRaisesRegex(StoryError, "no state 'shut'"):
            set_state(door, "shut")
        with self.assertRaisesRegex(StoryError, "already used"):
            hall.object("door", "another door")

    def test_a_handler_is_given_once(self):
        _, _, hall = small_game()
        lamp = hall.object("lamp", "the lamp")
        lamp.on(LOOK_AT, say("Bright."))
        with self.assertRaisesRegex(StoryError, "already handled"):
            lamp.on(LOOK_AT, say("Again."))

    def test_one_object_verbs_take_no_target(self):
        game, hero, hall = small_game()
        key = game.item("key", "the key")
        lamp = hall.object("lamp", "the lamp")
        with self.assertRaisesRegex(StoryError, "takes one object"):
            lamp.on(LOOK_AT, key, say("x"))

    def test_game_text_is_checked(self):
        with self.assertRaisesRegex(StoryError, "not allowed"):
            say('He said "hi"')

    def test_describe(self):
        game, hero, hall = small_game()
        garden = game.room("Garden")
        hall.exit("door", "the door", to=garden, at="start")
        key = game.item("key", "the key")
        hall.item(key)
        key.on(LOOK_AT, say("Brass."))
        text = describe(game)
        self.assertIn("Test: starts in Hall at start, player hero", text)
        self.assertIn('exit door "the door" at door -> Garden.start', text)
        self.assertIn('item key "the key" (in Hall)\n    Look at: player says "Brass."', text)

    def test_presets_fit_the_screen(self):
        row = VerbRow([WALK_TO, LOOK_AT, USE]).layout(has_items=False)
        self.assertEqual(row.view_height, 176)
        self.assertEqual([b.x for b in row.buttons], [24, 114, 205])
        with_items = VerbRow([WALK_TO, LOOK_AT, USE]).layout(has_items=True)
        self.assertLess(with_items.view_height, 176)
        self.assertEqual(len(with_items.slots), 6)
        grid = VerbGrid().layout(has_items=True)
        self.assertEqual(grid.view_height, VIEW)
        self.assertEqual(len(grid.buttons), 9)
        self.assertEqual(len(grid.slots), 4)
        for b in grid.buttons:
            self.assertLess(b.y, 200)


class CompilerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.out = Path(self.tmp.name)
        write_scene(self.out)

    def tearDown(self):
        self.tmp.cleanup()

    def errors(self, game) -> str:
        with self.assertRaises(StoryErrors) as e:
            compile_story(game, self.out)
        return str(e.exception)

    def test_names_must_match_the_scene(self):
        game, _, hall = small_game()
        hall.object("sofa", "the sofa")
        hall.object("door", "the door", states=["shut", "ajar"])
        game.start(hall, at="nowhere")
        msg = self.errors(game)
        self.assertIn("no area 'sofa' (it has: door, key, window)", msg)
        self.assertIn("a picture 'open' for it, but it has no such state", msg)
        self.assertIn("no point 'nowhere'", msg)

    def test_scene_must_fit_the_view(self):
        write_scene(self.out, "short", height=176)
        game, _, _ = small_game()
        game.room("Short", scene="short")
        self.assertIn("its scene is 176 rows high, but the interface leaves 144", self.errors(game))

    def test_go_to_ends_a_handler(self):
        game, _, hall = small_game()
        other = game.room("Other", scene="hall")
        door = hall.object("door", "the door", states=["closed", "open"])
        door.on(USE, go_to(other, "start"), say("Too late."))
        self.assertIn("nothing can follow go_to", self.errors(game))

    def test_items_need_a_way_in(self):
        game, _, _ = small_game()
        game.item("key", "the key")
        self.assertIn("nothing gives it to the player", self.errors(game))

    def test_dialogues_are_checked(self):
        game, hero, hall = small_game()
        host = game.actor("host")
        chat = game.dialogue("chat")
        start = chat.node("start")
        start.option("Hello.", to="nowhere")
        chat.node("lost").option("Bye.", end=True)
        host.on(TALK_TO, talk(chat))
        msg = self.errors(game)
        self.assertIn("goes to 'nowhere', which is not a node", msg)
        self.assertIn("no line leads to node lost", msg)

    def test_custom_actions_declare_what_they_touch(self):
        from maniac.story import action
        game, _, hall = small_game()
        game.flag("rung")
        lamp = hall.object("window", "the window")

        @action()
        def ring():
            return "rung = 1;"

        lamp.on(USE, ring())
        self.assertIn("action ring mentions rung but doesn't list it", self.errors(game))

    def test_state_numbers_follow_the_pictures(self):
        game, _, hall = small_game()
        door = hall.object("door", "the door", states=["closed", "open", "broken"])
        c = Compiler(game, self.out)
        c.load_scenes()
        self.assertEqual([c.state_number(door, s) for s in door.states], [0, 1, 2])
        self.assertIn('states = { { 16, 80, "hall_door_open.bmp" } };', c.room_file(hall))

    def test_two_object_handlers_move_to_the_item(self):
        game, hero, hall = small_game()
        key = game.item("key", "the key")
        hall.item(key)
        door = hall.object("door", "the door", states=["closed", "open"])
        door.on(USE, key, set_state(door, "open"))      # "Use key with door"
        key.on(LOOK_AT, say("Brass."))
        sources = compile_story(game, self.out).sources
        items = (self.out / "items.scc").read_text()
        self.assertIn("case Use:\n            if(objB == Hall::door) {", items)
        self.assertIn("Story::defaultReply(vrb, objA, objB);", items)
        room = (self.out / "room_Hall.scc").read_text()
        # The key lying in the hall: picking it up gives the item and hides it.
        self.assertIn("case PickUp:\n            pickupObject(Items::key, Items);", room)
        self.assertIn("setObjectState(Hall::key, 0);", room)
        self.assertIn('states = { { 4, 10, "hall_key_here.bmp" } };\n        state = 1;', room)
        self.assertEqual(sources[0].name, "maniac.scc")
        self.assertEqual({p.name for p in sources[1:]}, {"story.scc", "items.scc", "room_Hall.scc"})
        # Use waits for a second object on the key: it has no handler of its own.
        story = (self.out / "story.scc").read_text()
        self.assertIn("if(vrb == Use) libResult = Prep", story)
        self.assertNotIn("if(obj == Items::key && vrb == Use) libResult = 0;", story)

    def test_an_item_takes_itself_last(self):
        # The engine stops an item's scripts when it leaves the inventory.
        game, hero, hall = small_game()
        key = game.item("key", "the key", carried=True)
        door = hall.object("door", "the door", states=["closed", "open"])
        key.on(USE, door, take(key), set_state(door, "open"))
        compile_story(game, self.out)
        items = (self.out / "items.scc").read_text()
        self.assertLess(items.index("setObjectState(Hall::door, 1);"), items.index("setObjectOwner(Items::key, 0);"))
        game2, _, hall2 = small_game()
        key2 = game2.item("key", "the key", carried=True)
        door2 = hall2.object("door", "the door", states=["closed", "open"])
        key2.on(USE, door2, cutscene(take(key2), say("Gone.")))
        self.assertIn("would stop the handler there", self.errors(game2))

    def test_generated_lines_lead_back_to_the_story(self):
        src = self.out / "x.scc"
        src.write_text("room A {\n    object b {  // story.py:12\n        x = 0;\n    }\n}\n")
        self.assertEqual(story_line(src, 3), "story.py:12")
        self.assertIsNone(story_line(src, 1))

    def test_dialogue_code(self):
        game, hero, hall = small_game()
        host = game.actor("host")
        asked = game.flag("asked")
        chat = game.dialogue("chat")
        start = chat.node("start")
        start.option("Who are you?", say("Your host.", by=host), set_flag(asked), once=True)
        start.option("Nice house.", when=asked, to="house")
        start.option("Bye.", end=True)
        chat.node("house").option("Back.", to="start", say=False)
        host.on(TALK_TO, talk(chat))
        compile_story(game, self.out)
        story = (self.out / "story.scc").read_text()
        self.assertIn("if(!chat_said1) {\n                    Lib::offer(1);", story)
        self.assertIn("if((asked)) {", story)
        self.assertIn("case 2:", story)
        self.assertIn("node = 2;", story)
        self.assertIn("if(act == host && vrb == TalkTo) libResult = 1;", story)
        self.assertIn("bit asked, chat_said1;", (self.out / "story.sch").read_text())

    def test_conditions_and_end(self):
        game, hero, hall = small_game()
        key = game.item("key", "the key", carried=True)
        win = hall.object("window", "the window")
        win.on(LOOK_AT, when(has(key), say("I could open it."), otherwise=say("Locked.")))
        win.on(USE, give(key), end_game("THE END"))
        win.on(GIVE, key, say("No."))
        compile_story(game, self.out)
        items = (self.out / "items.scc").read_text()
        self.assertIn("if(objB == Hall::window)", items)
        room = (self.out / "room_Hall.scc").read_text()
        self.assertIn("if(getObjectOwner(Items::key) == VAR_EGO) {", room)
        self.assertIn("Lib::endGame();", room)
        story = (self.out / "story.scc").read_text()
        self.assertIn("pickupObject(Items::key, Items);\n        putActorAt(VAR_EGO, 40, 130, Hall);", story)

    def test_wide_rooms_follow_the_player(self):
        write_scene(self.out, "long", width=640)
        game, hero, hall = small_game()
        hero.walk_speed = (4, 2)
        long = game.room("Long", scene="long")
        guard = game.actor("guard", "the guard", walk_speed=(3, 1))
        win = long.object("window", "the window")
        win.on(LOOK_AT, cutscene(pan_to(guard), say("Halt!", by=guard), pan_to("by_door"), pan_to(win, speed=2),
                                 follow()))
        win.on(USE, follow(guard))
        compile_story(game, self.out)
        room = (self.out / "room_Long.scc").read_text()
        entry = room[room.index("local script entry()"):]
        self.assertIn("// The scene is 640 wide, wider than the screen: the camera follows the player.\n"
                      "        Lib::cameraOn(VAR_EGO);", entry)
        # Pans go at the player's walking speed unless they say otherwise;
        # follow scrolls back at the followed actor's.
        self.assertIn("Lib::panTo(getObjectX(guard), 4);\n"
                      "                do breakScript() while(isScriptRunning(Lib::panTo));", room)
        self.assertIn("Lib::panTo(80, 4);", room)       # the point by_door
        self.assertIn("Lib::panTo(220, 2);", room)      # the window's middle: 200 + 40 / 2
        self.assertIn("Lib::follow(VAR_EGO, 4);\n"
                      "                do breakScript() while(isScriptRunning(Lib::follow));", room)
        self.assertIn("Lib::follow(guard, 3);", room)
        self.assertNotIn("cameraOn", (self.out / "room_Hall.scc").read_text())  # as wide as the screen
        self.assertIn("camera to guard; guard says", describe(game))
        self.assertIn("camera to window (speed 2)", describe(game))
        plain, _, _ = small_game()  # the engine's walking speed, without walk_speed
        self.assertEqual(Compiler(plain, self.out).walk_speed(None), 8)
        self.assertIn("camera follows player", describe(game))

    def test_camera_actions_are_checked(self):
        game, hero, hall = small_game()
        key = game.item("key", "the key", carried=True)
        win = hall.object("window", "the window")
        win.on(LOOK_AT, pan_to(key))
        win.on(USE, pan_to("nowhere"))
        win.on(GIVE, key, pan_to(3))  # type: ignore[arg-type]
        errors = self.errors(game)
        self.assertIn("pan_to: key is an item; pan to where it lies", errors)
        self.assertIn("has no point 'nowhere'", errors)
        self.assertIn("pan_to: 3 is not a point, an object or an actor", errors)
        for bad in (0, 9, 2.5):
            with self.assertRaisesRegex(StoryError, "pixels a frame from 1 to 8"):
                pan_to(win, speed=bad)  # type: ignore[arg-type]
        with self.assertRaisesRegex(StoryError, "follow: speed 0"):
            follow(speed=0)
        other, _, _ = small_game()
        stranger = other.actor("stranger", "a stranger")
        game2, _, hall2 = small_game()
        hall2.object("window", "the window").on(USE, follow(stranger))
        self.assertIn("follow: Actor('stranger') is not an actor of this game", self.errors(game2))

    def test_rooms_have_a_width_limit(self):
        from maniac.scene import MAX_WIDTH, SceneError
        with self.assertRaisesRegex(SceneError, "the engine draws rooms up to 3272"):
            Scene("vast", Image.new("P", (MAX_WIDTH + 8, VIEW), 0))
        Scene("vast", Image.new("P", (MAX_WIDTH, VIEW), 0))

    def test_sounds(self):
        game, hero, hall = small_game()
        sound.save_voc(sound.tone(800, 0.1), self.out / "bell.voc")
        bell = game.sound("bell")
        window = hall.object("window", "the window")
        window.on(USE, play(bell, wait=True), say("Ding."))
        window.on(LOOK_AT, play(bell), stop(bell))
        compile_story(game, self.out)
        self.assertIn("room Sounds { sound bell; }", (self.out / "story.sch").read_text())
        self.assertIn('sound bell = "bell.soun";', (self.out / "sounds.scc").read_text())
        room = (self.out / "room_Hall.scc").read_text()
        self.assertIn("startSound(Sounds::bell);\n"
                      "            do breakScript() while(isSoundRunning(Sounds::bell));", room)
        self.assertIn("stopSound(Sounds::bell);", room)
        self.assertIn("sounds: bell", describe(game))
        self.assertIn("play bell (and wait)", describe(game))

    def test_voices(self):
        game, hero, hall = small_game()
        hero.voice = Voice("en-gb")
        host = game.actor("host", "the host")                  # no voice
        welcome = voice.line_id("host", "Welcome!")
        sound.save_wav(sound.tone(140, 0.3, shape="triangle", volume=0.7),
                       self.out / "voices" / f"{welcome}.wav")
        sound.save_wav(sound.tone(140, 0.3), self.out / "voices" / "host_goodbye_0000.wav")
        window = hall.object("window", "the window")
        window.on(LOOK_AT, say("Dusty."), say("Welcome!", by=host), say("Shh.", by=host))
        result = compile_story(game, self.out)
        room = (self.out / "room_Hall.scc").read_text()
        # Each voiced line plays its voice; the room declares the voices its scripts say.
        dusty = voice.line_id("hero", "Dusty.")
        self.assertIn(f'egoSay("%V{{voice_{dusty}}}Dusty.");', room)
        self.assertIn(f'actorSay(host, "%V{{voice_{welcome}}}Welcome!");', room)
        self.assertIn('actorSay(host, "Shh.");', room)             # no recording, no voice
        self.assertIn(f'trans = 0;\n    voice voice_{dusty} = {{ "voice_{dusty}.voc", ', room)
        self.assertIn(f'voice voice_{welcome} = {{ "voice_{welcome}.voc" }};  // recording, 0.3s', room)
        # The player's verb replies are voiced too, in the Story room.
        story = (self.out / "story.scc").read_text()
        self.assertIn('egoSay("%V{voice_hero_that_doesn_t_do_anything_1b52}That doesn\'t do anything.");', story)
        self.assertIn("    voice voice_hero_that_doesn_t_do_anything_1b52 = {", story)
        self.assertEqual(result.warnings,
                         ["voices/host_goodbye_0000.wav: no line of the story has this name "
                          "(tools/maniac voices lists them)"])
        self.assertIn("voice en-gb", describe(game))

    def test_voices_are_checked(self):
        game, hero, hall = small_game()
        hero.voice = Voice("en", variant="nobody")
        self.assertIn("actor hero: eSpeak NG has no voice variant 'nobody'", self.errors(game))

    def test_sounds_are_checked(self):
        game, hero, hall = small_game()
        sound.save_voc(sound.tone(800, 0.1), self.out / "bell.voc")
        game.sound("bell")
        with self.assertRaisesRegex(StoryError, "already used"):
            game.sound("bell")
        with self.assertRaisesRegex(StoryError, "is not a sound"):
            play("bell")  # type: ignore[arg-type]
        other, _, _ = small_game()
        horn = other.sound("horn")
        hall.object("window", "the window").on(USE, play(horn))
        errors = self.errors(game)
        self.assertIn("Sound('horn') is not a sound of this game", errors)

    def test_sound_files_are_checked(self):
        game, hero, hall = small_game()
        game.sound("bell")
        game.music("theme")
        (self.out / "theme.voc").write_bytes(sound.voc_bytes(sound.tone(100, 0.1)))
        errors = self.errors(game)
        self.assertIn("effect bell: no bell.voc; write it in assets.py with maniac.assets.sound", errors)
        self.assertIn("theme.voc is a sound effect (game.sound), but theme is declared as music", errors)

    def test_what_plays_the_music(self):
        game, hero, hall = small_game()
        self.assertEqual(compile_story(game, self.out).music, "adlib")
        game = Game("Test", font="text", music="gm")
        self.assertEqual(game.music_driver, "gm")
        with self.assertRaisesRegex(StoryError, "music 'midi': one of adlib, gm"):
            Game("Test", font="text", music="midi")

    def test_music_loops_in_its_room(self):
        game, hero, hall = small_game()
        song = music.Song()
        song.part("Vibraphone").play("C4:8")
        song.save(self.out / "theme.mid")
        song.length = 1
        song.parts[0].notes.clear()
        song.save(self.out / "jingle.mid")
        theme, jingle = game.music("theme"), game.music("jingle")
        hall.music = theme
        hall.object("window", "the window").on(LOOK_AT, play(jingle), stop(theme))
        compile_story(game, self.out)
        room = (self.out / "room_Hall.scc").read_text()
        self.assertIn("        unless(isSoundRunning(Sounds::theme)) {\n"
                      "            stopSound(Sounds::jingle);\n"
                      "            startSound(Sounds::theme);\n"
                      "            soundKludge([ 265, Sounds::theme, 32767, 1, 0, 9, 0 ]);", room)
        self.assertIn("music: theme", describe(game))
        with self.assertRaisesRegex(StoryError, "only music loops"):
            play(game.sound("bell"), loop=True)
        hall.object("door", "the door").on(USE, play(jingle, loop=True))
        sound.save_voc(sound.tone(800, 0.1), self.out / "bell.voc")
        self.assertIn("jingle.mid is too short to loop", self.errors(game))

    def cycle_scene(self, delays=(6, 8)):
        """The hall again, with two colour cycles: glow (forward) and flame (backward)."""
        pal = Palette()
        glow, flame = pal.cycle("glow", [(9, 9, 9), (99, 99, 99)]), pal.cycle("flame", [(200, 0, 0), (250, 90, 0)])
        s = Scene("hall", Image.new("P", (320, VIEW), 3))
        s.area("window", (200, 20, 40, 30), hotspot=(220, 120))
        s.point("start", (40, 130))
        s.cycle("glow", glow, delay=delays[0])
        s.cycle("flame", flame, delay=delays[1], backward=True)
        s.save(self.out, pal)
        return glow, flame

    def test_colour_cycles(self):
        glow, flame = self.cycle_scene()
        game, _, hall = small_game()
        lamp = hall.cycle("glow", running=False)            # the story starts and stops glow; flame just runs
        win = hall.object("window", "the window")
        win.on(USE, when(is_running(lamp), stop(lamp), otherwise=[start(lamp)]))
        compile_story(game, self.out)
        room = (self.out / "room_Hall.scc").read_text()
        self.assertIn(f"    cycle glow @ 1 = {{ 6, 0, {glow[0]}, {glow[1]} }};", room)
        self.assertIn(f"    cycle flame @ 2 = {{ 8, 2, {flame[0]}, {flame[1]} }};", room)   # 2: backward
        # Entering, the room's cycles start afresh: a stopped one is stopped again.
        self.assertIn("        unless(cycle_Hall_glow) setRoomCycleDelay(1, 0);", room)
        self.assertIn("if(cycle_Hall_glow) {", room)
        self.assertIn("cycle_Hall_glow = 0;", room)
        self.assertIn("if(VAR_ROOM == Hall) setRoomCycleDelay(1, 0);", room)
        # Started again at the scene's speed: the engine sets delay 16384 / (31 * 76) = 6.
        self.assertIn("cycle_Hall_glow = 1;", room)
        self.assertIn("if(VAR_ROOM == Hall) setRoomCycleDelay(1, 31);", room)
        self.assertIn("cycle_Hall_glow", (self.out / "story.sch").read_text())
        self.assertNotIn("cycle_Hall_glow = 1;", (self.out / "story.scc").read_text())   # stopped at first
        text = describe(game)
        self.assertIn("cycle glow (stopped at first)", text)
        self.assertIn("if Hall.glow runs: stop Hall.glow else: start Hall.glow", text)

        running, _, hall2 = small_game()
        hall2.cycle("flame")
        compile_story(running, self.out)
        self.assertIn("        cycle_Hall_flame = 1;", (self.out / "story.scc").read_text())

    def test_colour_cycles_are_checked(self):
        self.cycle_scene(delays=(22, 8))
        game, _, hall = small_game()
        glow = hall.cycle("glow")
        hall.cycle("nope")
        hall.object("window", "the window").on(USE, start(glow))
        game.flag("flame")
        errors = self.errors(game)
        self.assertIn("cycle nope: the scene 'hall' has no colour cycle 'nope' (cycles: glow, flame)", errors)
        self.assertIn("start: cycle glow's delay 22 is one the engine can't start a cycle at again "
                      "(setRoomCycleDelay); nearest that it can: 21 or 23", errors)
        self.assertIn("its scene's colour cycle 'flame' has the name of something in the story", errors)
        with self.assertRaisesRegex(StoryError, "already declared"):
            hall.cycle("glow")
        with self.assertRaisesRegex(StoryError, "is not a colour cycle"):
            start(game.flag("lit"))  # type: ignore[arg-type]
        with self.assertRaisesRegex(StoryError, "is not a sound .* or a colour cycle"):
            stop("glow")  # type: ignore[arg-type]
        with self.assertRaisesRegex(StoryError, "is_running: .* is not a colour cycle"):
            is_running(glow.room)  # type: ignore[arg-type]

    def test_transitions(self):
        game, _, hall = small_game()
        game.transition = Transition("iris", "dissolve")
        other = game.room("Other", scene="hall")
        hall.exit("window", "the window", to=other, at="start", transition=Transition("none", "scroll_left"))
        door = hall.object("door", "the door", states=["closed", "open"])
        door.on(USE, go_to(other, "start"))
        compile_story(game, self.out)
        room = (self.out / "room_Hall.scc").read_text()
        # The engine keeps the effects until changed: every room change says its own.
        self.assertIn("screenEffect(0x0186);    // iris, then dissolve", (self.out / "story.scc").read_text())
        self.assertIn("screenEffect(0x0186);    // iris, then dissolve\n"
                      "            putActorAt(VAR_EGO, 40, 130, Other);\n"
                      "            startRoom(Other);", room)
        # Leaving by "none", the room stays on screen: drawn once more without
        # the player, input off until the next room is entered.
        self.assertIn("screenEffect(0x0083);    // none, then scroll_left\n"
                      "            putActorAt(VAR_EGO, 40, 130, Other);\n"
                      "            userPutOff();\n"
                      "            leavingRoom = 1;\n"
                      "            breakScript();\n"
                      "            startRoom(Other);", room)
        self.assertEqual(Transition().code, 0x8181)    # a cut both ways
        with self.assertRaisesRegex(StoryError, "leave='scroll_up' is not one of none, cut, iris"):
            Transition("scroll_up")     # only a room coming in scrolls
        with self.assertRaisesRegex(StoryError, "enter='spin' is not one of"):
            Transition(enter="spin")
        with self.assertRaisesRegex(StoryError, "is not a Transition"):
            go_to(other, "start", transition="iris")

    def test_fades_and_screen_effects(self):
        game, _, hall = small_game()
        win = hall.object("window", "the window")
        win.on(USE, fade(0, seconds=1), fade((255, 170, 120), seconds=0), screen_out("iris"), screen_in("scroll_up"))
        compile_story(game, self.out)
        room = (self.out / "room_Hall.scc").read_text()
        self.assertIn("Lib::fade(0, 0, 0, 30);\n"
                      "            while(isScriptRunning(Lib::fade)) breakScript();", room)
        self.assertIn("Lib::fade(255, 170, 120, 0);", room)
        self.assertIn("fadeOut(1);    // iris", room)
        self.assertIn("fadeIn(133);    // scroll_up", room)
        for bad, msg in [(256, "each value is a whole number from 0 to 255"), ((1, 2), "is not a brightness"),
                         (True, "is not a brightness")]:
            with self.assertRaisesRegex(StoryError, msg):
                fade(bad)
        with self.assertRaisesRegex(StoryError, "seconds=-1 is not a duration"):
            fade(0, seconds=-1)
        with self.assertRaisesRegex(StoryError, "screen_out: 'scroll_up' is not one of"):
            screen_out("scroll_up")
        with self.assertRaisesRegex(StoryError, "screen_in: 'none' is not one of"):
            screen_in("none")

    def test_a_screen_out_is_shown_again(self):
        game, _, hall = small_game()
        other = game.room("Other", scene="hall")
        win = hall.object("window", "the window", states=["closed", "open"])
        win.on(USE, screen_out(), set_state(win, "open"))                 # black for good
        # Fine: the next room shows.
        win.on(LOOK_AT, cutscene(say("Later."), screen_out("iris")), go_to(other, "start"))
        hall.on_enter(when(has(game.item("key", "the key")), screen_out()), screen_in())   # fine: after the condition
        msg = self.errors(game)
        self.assertEqual(msg.count("screen_out leaves the screen black"), 1, msg)

    def test_names_scummc_keeps_are_refused(self):
        game, _, hall = small_game()
        with self.assertRaisesRegex(StoryError, "object name 'switch' is a word ScummC keeps for itself"):
            hall.object("switch", "the switch")
        hall.object("window", "the window", states=["default", "open"])   # states are no ScummC names


if __name__ == "__main__":
    unittest.main()
