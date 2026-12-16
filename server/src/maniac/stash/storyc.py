# SPDX-License-Identifier: GPL-3.0-or-later
"""Compile a story (maniac.stash.story) into ScummC sources on the engine's interface.

`maniac build` runs it when a game has a story.py, after assets.py has
written the scenes. It checks the story against the scenes (every area and
point the story names must exist), then writes, into the output directory:

    game.sch         the game's verbs, actors, flags and layout, and the
                     declarations every file shares (includes lib/maniac.sch,
                     the interface's header)
    story.scc        the Story room: main, the interface's hooks (given to it
                     with Lib::hook), actor handlers and dialogues
    items.scc        the Items room: what the player can carry
    sounds.scc       the Sounds room: the sound effects and music
    room_NAME.scc    one per room: its picture, objects and entry actions
    voice_ID.voc     each voiced line (see maniac.stash.voice), declared in the
                     rooms whose scripts say it; lines.json lists the lines

The generated code is meant to be read: when the game misbehaves, it shows
what the story became. Comments name the story.py line each part comes from.
"""

from __future__ import annotations

import re
import struct
from dataclasses import dataclass, field
from pathlib import Path

from PIL import Image

from ..engine.build import interface
from ..engine.resources import charset as charsets
from ..engine.resources import music
from . import scene as scenes
from . import story as st
from . import voice as voices
from .story import StoryError

# The interface's hooks the Story room gives (lib/maniac.sch): script, hook, parameters.
HOOKS = [("setupInterface", "HOOK_SETUP_INTERFACE", ""),
         ("prepOf", "HOOK_PREP_OF", "int vrb"),
         ("needsTarget", "HOOK_NEEDS_TARGET", "int vrb, int obj"),
         ("actorHandles", "HOOK_ACTOR_HANDLES", "int vrb, int act"),
         ("actorVerb", "HOOK_ACTOR_VERB", "int vrb, int act, int objB"),
         ("defaultReply", "HOOK_DEFAULT_REPLY", "int vrb, int objA, int objB"),
         ("rightVerb", "HOOK_RIGHT_VERB", "int obj")]
FIRST_PREP_VERB = 72
MAX_ACTION_VERBS = 38          # 2..39: the library's verbs start at 40
# Actors are 1..12: the engine keeps 13 actor slots for a v6 game such as ours, slot 0 being no actor
# (ScummEngine::init in scumm.cpp, _numActors); a 13th aborts the game ("Invalid actor"). Objects start above
# LIB_ACTORS, whatever the number of actors.
MAX_ACTORS = 12
ANGLES = {"north": 0, "east": 90, "south": 180, "west": 270}
DIRS = {"north": "NORTH", "south": "SOUTH", "east": "EAST", "west": "WEST"}
# iMUSE's setLoop (a player command: 0x100 + 9) repeats a tune this many
# times (a 16-bit count): for a loop of a few seconds, days.
IMUSE_SET_LOOP = 0x109
LOOPS = 32767
MAX_ROOM_WIDTH = scenes.MAX_WIDTH
ENGINE_WALK_SPEED = 8          # pixels a frame across, for actors the story gives no walk_speed


class StoryErrors(StoryError):
    """Every mistake found in a story, one per line."""

    def __init__(self, errors: list[StoryError]):
        self.errors = errors
        Exception.__init__(self, "\n".join(str(e) for e in errors))


@dataclass
class Compiled:
    sources: list[Path]                       # .scc files to compile, the library first
    warnings: list[str] = field(default_factory=list)
    # The number of each named state: (room, object) -> {state: number}
    states: dict[tuple[str, str], dict[str, int]] = field(default_factory=dict)
    music: str = "adlib"                      # what plays the music (maniac.engine.build.settings)


# setRoomCycleDelay(cycle, speed) gives a cycle the delay 16384 / (speed * 76)
# (ScummEngine_v6::o6_roomOps), in whole numbers: speeds past 215 give 0, stopped.
CYCLE_SPEEDS = range(1, 16384 // 76 + 1)


def _restart_delay(speed: int) -> int:
    return 16384 // (speed * 76)


def _q(text: str) -> str:
    return f'"{text}"'


class Compiler:
    def __init__(self, game: st.Game, out: Path):
        self.game = game
        self.out = out
        self.errors: list[StoryError] = []
        self.warnings: list[str] = []
        self.scenes: dict[str, dict] = {}
        self.layout: st.Layout | None = None
        self.preps: dict[str, str] = {}       # preposition -> hidden verb name
        self.loops: dict[str, tuple[int, int]] = {}  # tune -> its loop point (beat, tick), as iMUSE counts
        self.voicing = voices.Voicing(out)
        self.room_voices: dict[str, voices.Line] = {}  # the voices the file being written says
        self.steps: dict[int, tuple[int, int]] | None = None  # the cutscene being written: its actions' numbers

    # -- checks ---------------------------------------------------------------

    def error(self, msg: str, where: str | None) -> None:
        self.errors.append(StoryError(msg, where))

    def load_scenes(self) -> None:
        for room in self.game.rooms:
            path = self.out / f"{room.scene}{scenes.SUFFIX}"
            if not path.is_file():
                self.error(f"room {room.name}: no scene {room.scene!r} ({path.name}); assets.py makes "
                           f"one with Scene({room.scene!r}, ...).save(OUT, palette)", room.where)
                continue
            try:
                self.scenes[room.name] = scenes.load(path)
            except scenes.SceneError as e:
                self.error(str(e), room.where)

    def point(self, ref, room: st.Room | None, where: str | None) -> tuple[st.Room, tuple[int, int]] | None:
        if isinstance(ref, st.Point):
            room, name = ref.room, ref.name
        elif isinstance(ref, str):
            name = ref
            if room is None:
                self.error(f"point {name!r}: say which room's, with room.at({name!r})", where)
                return None
        else:
            self.error(f"{ref!r} is not a point", where)
            return None
        scene = self.scenes.get(room.name)
        if scene is None:
            return None
        if name not in scene["points"]:
            known = ", ".join(scene["points"]) or "none"
            self.error(f"room {room.name}'s scene {room.scene!r} has no point {name!r} (it has: {known})", where)
            return None
        x, y = scene["points"][name]
        return room, (x, y)

    def check(self) -> None:
        g = self.game
        self.check_sounds()  # first: actions check the loop points it reads
        self.check_voices()
        if g.player is None:
            self.error("the game has no player: set game.player = game.actor(...)", g.where)
        if g.start_room is None:
            self.error("the game doesn't start anywhere: call game.start(room)", g.where)
        verbs = g.verbs
        if len(verbs) > MAX_ACTION_VERBS:
            self.error(f"{len(verbs)} verbs; the library has room for {MAX_ACTION_VERBS}", g.where)
        idents = [v.ident for v in verbs]
        for v in verbs:
            if idents.count(v.ident) > 1:
                self.error(f"two verbs are called {v.ident}", g.where)
        keys = [v.key for v in g.interface.verbs]
        for v in g.interface.verbs:
            if v.key and keys.count(v.key) > 1:
                self.error(f"verbs share the key {v.key!r}: give one Verb(..., key=...)", g.where)
        taken = {a.name for a in g.actors} | {r.name for r in g.rooms} | {f.name for f in g.flags}
        for room in g.rooms:
            for light in self.scenes.get(room.name, {}).get("lights", {}):
                if light in st.SCUMMC_KEYWORDS:
                    self.error(f"room {room.name}: its scene's light {light!r} has a name ScummC keeps "
                               "for itself; rename it", room.where)
                elif light in taken:
                    self.error(f"room {room.name}: its scene's light {light!r} has the name of something "
                               "in the story; rename one", room.where)
                taken.add(light)
        actors = len(g.actors) + sum(len(s["lights"]) for s in self.scenes.values())
        if actors > MAX_ACTORS:
            self.error(f"{actors} actors (with lights); the engine has {MAX_ACTORS}", g.where)
        try:
            self.layout = g.interface.layout(bool(g.items))
        except StoryError as e:
            self.error(str(e), g.where)
            return
        lay = self.layout
        w, h = st.SCREEN
        spots = [("the sentence line", lay.sentence)] + [(f"the verb {b.verb.label!r}", (b.x, b.y))
                                                         for b in lay.buttons]
        spots += [("an inventory slot", (x + lay.slot_size[0] - 1, y + lay.slot_size[1] - 1))
                  for x, y in lay.slots]
        spots += [("an inventory arrow", xy) for xy in (lay.arrows or ())] if lay.slots else []
        spots += [("a dialogue line", xy) for xy in lay.lines]
        spots += [("a dialogue arrow", xy) for xy in (lay.line_arrows or ())] if self.scrolls() else []
        for what, (x, y) in spots:
            if not (0 <= x < w and lay.view_height <= y < h):
                self.error(f"the interface puts {what} at ({x}, {y}), outside the panel under the room "
                           f"(rows {lay.view_height}-{h - 1})", g.where)
        if len(lay.slots) > 16:
            self.error(f"the interface has {len(lay.slots)} inventory slots; the library has 16", g.where)
        self.check_labels()
        for room in g.rooms:
            scene = self.scenes.get(room.name)
            if scene is None:
                continue
            w, h = scene["size"]
            if h != lay.view_height:
                self.error(f"room {room.name}: its scene is {h} rows high, but the interface leaves "
                           f"{lay.view_height} for the room view", room.where)
            if w < st.SCREEN[0]:
                self.error(f"room {room.name}: its scene is {w} wide, narrower than the screen", room.where)
            elif w > MAX_ROOM_WIDTH:
                self.error(f"room {room.name}: its scene is {w} wide; the engine draws rooms up to "
                           f"{MAX_ROOM_WIDTH}", room.where)
            for obj in room.objects:
                self.check_object(obj, scene)
            self.check_cycles(room, scene, taken)
            self.check_actions(room.entry, room, "entry")
        for item in g.items:
            icon = self.out / item.icon
            if not icon.is_file():
                self.error(f"item {item.name}: no icon {item.icon} (draw it in assets.py)", item.where)
            else:
                with Image.open(icon) as im:
                    iw, ih = im.size
                sw, sh = lay.slot_size
                if iw > sw or ih > sh or iw % 8 or ih % 8:
                    self.error(f"item {item.name}: its icon is {iw}x{ih}; it must fit the inventory slots "
                               f"({sw}x{sh}) and be a multiple of 8 each way", item.where)
            if item.lying is None and not item.carried and not self.gives(item):
                self.error(f"item {item.name}: nothing gives it to the player (place it with "
                           f"room.item, carry it from the start, or give(item) in an action)", item.where)
            if item.lying is not None and st.PICK_UP not in g.verbs:
                self.error(f"item {item.name} lies in {item.lying.room.name} and is taken with Pick up, "
                           f"which the interface doesn't have", item.where)
            room = item.lying.room if item.lying else None
            for h in self.handlers_of(item):
                self.check_actions(h.actions, room, "handler")
                self.check_own_take(item, h.actions)
        for actor in g.actors:
            for h in actor.handlers:
                self.check_actions(h.actions, None, "handler")
        if g.cursor and not (self.out / g.cursor.image).is_file():
            self.error(f"the cursor picture {g.cursor.image} doesn't exist (draw it in assets.py)", g.where)
        if g.start_room and g.start_at:
            self.point(g.start_at, g.start_room, g.where)
        for d in g.dialogues:
            self.check_dialogue(d)
        for thing in self.things():
            if thing.right is not None and thing.right not in verbs:
                self.error(f"{thing.name}.right_click: the verb {thing.right.label!r} is not in the interface",
                           thing.right_where)
            for h in thing.handlers:
                if h.verb not in verbs:
                    self.error(f"{thing.name}: the verb {h.verb.label!r} is not in the interface", h.where)
                if h.target is not None and not isinstance(h.target, st.Item) and not isinstance(thing, st.Item):
                    self.error(f"{h.verb.label} {thing.name} {h.verb.prep} {h.target.name}: a two-object "
                               "sentence starts with something the player carries (an item)", h.where)

    def check_labels(self) -> None:
        """The interface's text, measured with the game's charset as the
        engine measures it: nothing under the room overlaps anything else,
        and all of it fits on the screen (the engine leaves out a letter that
        would cross its right edge). The sentence line is checked at its
        longest, dialogue lines with the longest line of any dialogue."""
        g, lay = self.game, self.layout
        assert lay is not None
        path = self.out / f"{g.font}.char"
        if not path.is_file():
            self.error(f"the font {g.font}.char doesn't exist: make it in assets.py with "
                       f"maniac.engine.resources.assets.make_charset(OUT / \"{g.font}.char\", ...)", g.where)
            return
        try:
            cs = charsets.read_charset(path)
        except (ValueError, IndexError, struct.error) as e:
            self.error(f"the font {g.font}.char can't be read: {e}", g.where)
            return

        def longest(texts) -> str:
            return max(texts, key=cs.width, default="")

        def text(what: str, x: int, y: int, words: str) -> tuple[str, int, int, int, int]:
            return what, x, y, x + cs.width(words), y + cs.bottom(words)

        # What a sentence can name: what the pointer can be on, each with the
        # thing it is (an item lying in a room is the item). A sentence of
        # two names two different things.
        names = [(o.item or o, o.label) for r in g.rooms for o in r.objects] + [(i, i.label) for i in g.items]
        names += [(a, a.label) for a in g.actors if a is not g.player and a.costume]
        name = longest(label for _, label in names)
        sentence = longest([f"{v.label} {name}" for v in g.verbs]
                           + [f"{v.label} {i.label} {v.prep} {label}" for v in g.verbs if v.prep
                              for i in g.items for thing, label in names if thing is not i])
        W, H = st.SCREEN
        boxes = [text(f"the sentence line ({sentence!r} at its longest)", *lay.sentence, sentence)]
        boxes += [text(f"the verb {b.verb.label!r}", b.x, b.y, b.verb.label) for b in lay.buttons]
        sw, sh = lay.slot_size
        boxes += [(f"inventory slot {i + 1}", x, y, x + sw, y + sh) for i, (x, y) in enumerate(lay.slots)]
        if lay.slots and lay.arrows:
            boxes += [text(f"the inventory arrow {label!r}", x, y, label)
                      for (x, y), label in zip(lay.arrows, lay.arrow_labels, strict=True)]
        line = longest(o.text for d in g.dialogues for n in d.nodes for o in n.options)
        lines = [text(f"dialogue line {i + 1}", x, y, line) for i, (x, y) in enumerate(lay.lines[:8])] \
            if line else []
        if self.scrolls() and lay.line_arrows:
            lines += [text(f"the dialogue arrow {label!r}", x, y, label)
                      for (x, y), label in zip(lay.line_arrows, lay.line_arrow_labels, strict=True)]
        for what, x0, y0, x1, y1 in boxes + lines:
            if x1 > W:
                self.error(f"interface: {what} runs from x={x0} to {x1}, past the screen's right "
                           f"edge ({W}): the engine leaves out the letters beyond it", g.where)
            if y1 > H:
                self.error(f"interface: {what} runs from y={y0} to {y1}, past the screen's bottom "
                           f"({H})", g.where)
        # The verbs, the sentence line and the inventory show together; the
        # dialogue lines show instead of them.
        for group in (boxes, lines):
            for i, (a, ax0, ay0, ax1, ay1) in enumerate(group):
                for b, bx0, by0, bx1, by1 in group[i + 1:]:
                    if ax0 < bx1 and bx0 < ax1 and ay0 < by1 and by0 < ay1:
                        self.error(f"interface: {a} ({ax0},{ay0})-({ax1},{ay1}) overlaps {b} "
                                   f"({bx0},{by0})-({bx1},{by1})", g.where)

    def scrolls(self) -> bool:
        """Whether a dialogue node can offer more lines than the interface
        shows, so that its arrows scroll them."""
        lay = self.layout
        shown = min(len(lay.lines), 8) if lay else 0
        return any(len(n.options) > shown for d in self.game.dialogues for n in d.nodes)

    def check_sounds(self) -> None:
        """Every sound has its file, of its kind; every tune that loops, a loop point."""
        g = self.game
        for snd in g.sounds:
            found = [ext for ext in (".voc", ".wav", ".mid") if (self.out / f"{snd.name}{ext}").is_file()]
            other = [ext for ext in found if ext not in snd.files]
            if other:
                kind = "music (game.music)" if ".mid" in other else "a sound effect (game.sound)"
                self.error(f"{snd.name}{other[0]} is {kind}, but {snd.name} is declared as "
                           f"{'music' if isinstance(snd, st.Music) else 'a sound effect'}", snd.where)
            elif not found:
                how = ("write it in assets.py with maniac.engine.resources.music, or add it to the game"
                       if isinstance(snd, st.Music) else
                       "write it in assets.py with maniac.engine.resources.sound (save_voc), or add NAME.voc or "
                       "NAME.wav to the game")
                self.error(f"{snd.kind} {snd.name}: no {snd.name}{snd.files[0]}; {how}", snd.where)
            elif isinstance(snd, st.Music):
                try:
                    prepared = music.prepare((self.out / f"{snd.name}.mid").read_bytes())
                except music.MusicError as e:
                    self.error(f"{snd.name}.mid: {e}", snd.where)
                    continue
                # iMUSE loops only from a point more than one beat in.
                if prepared.loop_point[0] < 3:
                    self.loops[snd.name] = (0, 0)
                else:
                    self.loops[snd.name] = prepared.loop_point
        for room in g.rooms:
            if room.music is None:
                continue
            if not isinstance(room.music, st.Music) or room.music not in g.sounds:
                self.error(f"room {room.name}: music {room.music!r} is not a tune of this game (game.music(...))",
                           room.where)
            else:
                self.check_loop(room.music, room.where)

    def check_loop(self, tune: st.Music, where: str | None) -> None:
        if self.loops.get(tune.name) == (0, 0):
            self.error(f"{tune.name}.mid is too short to loop: iMUSE loops tunes of more than two beats", where)

    def play_lines(self, tune: st.Sound, loop: bool) -> list[str]:
        ref = self.ref(tune)
        lines = [f"startSound({ref});"]
        if loop:
            beat, tick = self.loops[tune.name]
            lines.append(f"soundKludge([ {IMUSE_SET_LOOP}, {ref}, {LOOPS}, 1, 0, {beat}, {tick} ]);"
                         "  // loop: back to the start at its end")
        return lines

    def things(self) -> list[st.Thing]:
        return self.game.things()

    def gives(self, item: st.Item) -> bool:
        def walk(actions):
            for a in actions:
                if isinstance(a, st.Give) and a.item is item:
                    return True
                if isinstance(a, st.Cutscene) and walk(a.actions):
                    return True
                if isinstance(a, st.When) and (walk(a.then) or walk(a.otherwise)):
                    return True
            return False
        lists = [r.entry for r in self.game.rooms]
        lists += [h.actions for t in self.things() for h in t.handlers]
        lists += [o.actions for d in self.game.dialogues for n in d.nodes for o in n.options]
        return any(walk(x) for x in lists)

    def check_object(self, obj: st.Object, scene: dict) -> None:
        area = scene["areas"].get(obj.area)
        if area is None:
            known = ", ".join(scene["areas"]) or "none"
            self.error(f"object {obj.name}: the scene {scene['name']!r} has no area {obj.area!r} "
                       f"(it has: {known})", obj.where)
            return
        pics = area["pictures"]
        for name in pics:
            if name not in obj.states:
                self.error(f"object {obj.name}: the scene has a picture {name!r} for it, but it has no "
                           f"such state (its states: {', '.join(obj.states)})", obj.where)
        if obj.item is not None and "here" not in pics:
            self.error(f"item {obj.name} lies at area {obj.area!r}, which needs a picture 'here' "
                       "(Scene.area(..., pictures={'here': ...}))", obj.where)
        for h in obj.handlers:
            self.check_actions(h.actions, obj.room, "handler")

    def check_actions(self, actions: list[st.Action], room: st.Room | None, context: str,
                      in_cutscene: bool = False, tail: bool = True, after: list[st.Action] | None = None) -> None:
        """`after`: what runs once these actions are done (those after the
        cutscene or condition they are in)."""
        for i, a in enumerate(actions):
            last = tail and i == len(actions) - 1
            later = actions[i + 1:] + (after or [])
            if isinstance(a, st.ScreenEffect) and not a.enter:
                if not any(isinstance(b, st.GoTo) or (isinstance(b, st.ScreenEffect) and b.enter) for b in later):
                    self.error("screen_out leaves the screen black: follow it with screen_in, or go_to another "
                               "room (in the same actions, or after the cutscene it is in)", a.where)
            elif isinstance(a, st.GoTo):
                if context == "dialogue":
                    self.error("go_to can't be in a dialogue line; end the dialogue, then go_to "
                               "after talk(...)", a.where)
                elif in_cutscene:
                    self.error("go_to can't be in a cutscene: leaving the room would end it halfway; "
                               "put go_to after the cutscene", a.where)
                elif not last:
                    self.error("nothing can follow go_to: leaving a room ends its scripts", a.where)
                if a.room not in self.game.rooms:
                    self.error(f"go_to: {a.room!r} is not a room of this game", a.where)
                else:
                    self.point(a.at, a.room, a.where)
            elif isinstance(a, st.Cutscene):
                if in_cutscene:
                    self.error("a cutscene can't be inside another: put its actions in the outer one", a.where)
                self.check_actions(a.actions, room, context, True, False, later)
            elif isinstance(a, st.PanTo):
                self.camera_target(a, room)
            elif isinstance(a, st.Follow):
                if a.actor is not None and a.actor not in self.game.actors:
                    self.error(f"follow: {a.actor!r} is not an actor of this game", a.where)
            elif isinstance(a, st.When):
                self.check_actions(a.then, room, context, in_cutscene, last, later)
                self.check_actions(a.otherwise, room, context, in_cutscene, last, later)
            elif isinstance(a, st.WalkTo):
                if isinstance(a.to, (str, st.Point)):
                    self.point(a.to, room, a.where)
                elif not isinstance(a.to, (st.Object, st.Actor)):
                    self.error(f"walk_to: {a.to!r} is not a point, an object or an actor", a.where)
            elif isinstance(a, st.Place) and a.at is not None:
                self.point(a.at, room, a.where)
            elif isinstance(a, st.Talk) and context == "dialogue":
                self.error("talk can't start a dialogue from inside one; use the node's lines", a.where)
            elif isinstance(a, st.Talk) and in_cutscene:
                self.error("talk can't be in a cutscene: the player can't pick a line while a cutscene "
                           "holds the input; talk after it", a.where)
            elif isinstance(a, st.Custom):
                self.check_custom(a)
            elif isinstance(a, (st.Play, st.Stop)) and a.sound not in self.game.sounds:
                self.error(f"{a.sound!r} is not a sound of this game (game.sound(...) or game.music(...))", a.where)
            elif isinstance(a, st.Play) and a.loop:
                self.check_loop(a.sound, a.where)  # type: ignore[arg-type]
            elif isinstance(a, st.SetCycle):
                c = a.cycle
                if c.room not in self.game.rooms or c not in c.room.cycles:
                    self.error(f"{a.cycle!r} is not a colour cycle of this game (room.cycle(...))", a.where)
                elif c.name in self.scenes.get(c.room.name, {}).get("cycles", {}) and a.running \
                        and self.cycle_speed(c) is None:
                    delay = self.scenes[c.room.name]["cycles"][c.name]["delay"]
                    can = {_restart_delay(b) for b in CYCLE_SPEEDS}
                    near = sorted(sorted(can, key=lambda d: abs(d - delay))[:2])
                    self.error(f"start: cycle {c.name}'s delay {delay} is one the engine can't start a cycle "
                               f"at again (setRoomCycleDelay); nearest that it can: {near[0]} or {near[1]}",
                               a.where)

    def check_own_take(self, item: st.Item, actions: list[st.Action]) -> None:
        """take(item) in the item's own handler stops that handler (the
        engine ends an object's scripts when it leaves the inventory), so it
        is moved to the end; inside a cutscene or a condition it can't be."""
        def nested(acts):
            for a in acts:
                if isinstance(a, st.Take) and a.item is item:
                    return a
                if isinstance(a, st.Cutscene):
                    found = nested(a.actions)
                elif isinstance(a, st.When):
                    found = nested(a.then) or nested(a.otherwise)
                else:
                    continue
                if found:
                    return found
            return None
        for a in actions:
            inner = nested(a.actions) if isinstance(a, st.Cutscene) else (
                nested(a.then) or nested(a.otherwise) if isinstance(a, st.When) else None)
            if inner:
                self.error(f"take({item.name}) in a cutscene or condition of {item.name}'s own handler "
                           f"would stop the handler there (the engine ends an item's scripts when it "
                           f"leaves the inventory); put take({item.name}) at the handler's top level", inner.where)

    @staticmethod
    def take_last(thing: st.Thing, actions: list[st.Action]) -> list[st.Action]:
        """An item's own handler takes the item last: see check_own_take."""
        if not isinstance(thing, st.Item):
            return actions
        own = [a for a in actions if isinstance(a, st.Take) and a.item is thing]
        return [a for a in actions if a not in own] + own

    def check_custom(self, a: st.Custom) -> None:
        declared = {id(x) for x in a.needs + a.changes}
        named = list(self.game.flags) + list(self.game.counters) + list(self.game.items)
        named += [o for r in self.game.rooms for o in r.objects]
        for thing in named:
            name = thing.name
            if id(thing) in declared:
                continue
            if re.search(rf"(?<![\w:]){re.escape(name)}(?!\w)", a.code):
                self.error(f"action {a.name} mentions {name} but doesn't list it in needs= or changes=", a.where)

    def check_dialogue(self, d: st.Dialogue) -> None:
        if not d.nodes:
            self.error(f"dialogue {d.name} has no nodes", d.where)
            return
        names = {n.name for n in d.nodes}
        reached = {d.nodes[0].name}
        todo = [d.nodes[0]]
        by_name = {n.name: n for n in d.nodes}
        while todo:
            n = todo.pop()
            for o in n.options:
                if o.to and o.to in by_name and o.to not in reached:
                    reached.add(o.to)
                    todo.append(by_name[o.to])
        if not any(o.to == "" for n in d.nodes for o in n.options):
            self.error(f"dialogue {d.name}: no line ends it (option(..., end=True))", d.where)
        for n in d.nodes:
            if n.name not in reached:
                self.error(f"dialogue {d.name}: no line leads to node {n.name}", n.where)
            if not n.options:
                self.error(f"dialogue {d.name}: node {n.name} has no lines", n.where)
            for o in n.options:
                if o.to and o.to not in names:
                    self.error(f"dialogue {d.name}: line {o.text!r} goes to {o.to!r}, which is not a node", o.where)
                self.check_actions(o.actions, None, "dialogue")

    # -- code ---------------------------------------------------------------------

    def ref(self, thing) -> str:
        return self.game.ref(thing)

    @staticmethod
    def transition_lines(t: st.Transition) -> list[str]:
        """Before a room change: the effects it goes by. The engine keeps
        them until changed, so every room change says its own."""
        return [f"screenEffect(0x{t.code:04X});    // {t.leave}, then {t.enter}"]

    # -- colour cycles ---------------------------------------------------------------------
    @staticmethod
    def cycle_flag(c: st.Cycle) -> str:
        """The bit that keeps whether a cycle the story controls runs."""
        return c.flag

    def cycle_number(self, c: st.Cycle) -> int:
        """Its number in the room: the scene's cycles from 1, in order."""
        return list(self.scenes[c.room.name]["cycles"]).index(c.name) + 1

    def cycle_speed(self, c: st.Cycle) -> int | None:
        """The setRoomCycleDelay speed that gives the cycle its scene's delay
        again; None if no speed does."""
        delay = self.scenes[c.room.name]["cycles"][c.name]["delay"]
        return next((b for b in CYCLE_SPEEDS if _restart_delay(b) == delay), None)

    def check_cycles(self, room: st.Room, scene: dict, taken: set[str]) -> None:
        objects = {o.name for o in room.objects}
        for name in scene["cycles"]:
            if name in st.SCUMMC_KEYWORDS:
                self.error(f"room {room.name}: its scene's colour cycle {name!r} has a name ScummC keeps "
                           "for itself; rename it", room.where)
            elif name in taken or name in objects:
                self.error(f"room {room.name}: its scene's colour cycle {name!r} has the name of something "
                           "in the story; rename one", room.where)
        for c in room.cycles:
            if c.name not in scene["cycles"]:
                known = ", ".join(scene["cycles"]) or "none"
                self.error(f"cycle {c.name}: the scene {scene['name']!r} has no colour cycle {c.name!r} "
                           f"(cycles: {known})", c.where)

    def cond(self, c: st.Condition) -> str:
        if isinstance(c, st.FlagIs):
            return c.flag.name
        if isinstance(c, st.Has):
            return f"getObjectOwner({self.ref(c.item)}) == VAR_EGO"
        if isinstance(c, st.InState):
            return f"getObjectState({self.ref(c.obj)}) == {self.state_number(c.obj, c.state)}"
        if isinstance(c, st.CounterIs):
            return f"{c.counter.name} {c.op} {c.value}"
        if isinstance(c, st.CycleRuns):
            return self.cycle_flag(c.cycle)
        if isinstance(c, st.Not):
            return f"!({self.cond(c.cond)})"
        if isinstance(c, st.All):
            return " && ".join(f"({self.cond(x)})" for x in c.conds) or "1"
        if isinstance(c, st.Any):
            return " || ".join(f"({self.cond(x)})" for x in c.conds) or "0"
        raise StoryError(f"unknown condition {c!r}")

    def pictures(self, obj: st.Object) -> list[str]:
        """The object's states that have pictures, in order: SCUMM shows
        picture n in state n."""
        area = self.scenes[obj.room.name]["areas"][obj.area]
        return [s for s in obj.states if s in area["pictures"]]

    def state_number(self, obj: st.Object, state: str) -> int:
        pics = self.pictures(obj)
        if state in pics:
            return pics.index(state) + 1
        bare = [s for s in obj.states if s not in pics]
        i = bare.index(state)
        return 0 if i == 0 else len(pics) + i

    def camera_target(self, a: st.PanTo, room: st.Room | None) -> str | None:
        """Where pan_to scrolls the camera's centre: a number (a point, an
        object's middle) or code (an actor's x); None after an error."""
        to = a.to
        if isinstance(to, (str, st.Point)):
            p = self.point(to, room, a.where)
            return str(p[1][0]) if p else None
        if isinstance(to, st.Actor):
            return f"getObjectX({self.actor_ref(to)})"
        if isinstance(to, st.Object):
            scene = self.scenes.get(to.room.name)
            area = scene["areas"].get(to.area) if scene else None
            if area is None:
                return None  # check_object reports it
            x, _, w, _ = area["rect"]
            return str(x + w // 2)
        if isinstance(to, st.Item):
            self.error(f"pan_to: {to.name} is an item; pan to where it lies (the object room.item(...) "
                       "returns) or to a point", a.where)
            return None
        self.error(f"pan_to: {to!r} is not a point, an object or an actor", a.where)
        return None

    def walk_speed(self, actor: st.Actor | None) -> int:
        """How many pixels a frame an actor (the player for None) walks
        across: what the story set, else the engine's default."""
        actor = actor or self.game.player
        speed = actor.walk_speed[0] if actor and actor.walk_speed else ENGINE_WALK_SPEED
        return min(max(speed, 1), 8)

    def actor_ref(self, actor: st.Actor | None) -> str:
        return "VAR_EGO" if actor is None or actor is self.game.player else actor.name

    def emit(self, actions: list[st.Action], room: st.Room | None, ind: str) -> list[str]:
        out: list[str] = []
        for a in actions:
            if self.steps is not None:   # in a cutscene: a skip takes over from here
                out.append(f"{ind}cutStep = {self.steps[id(a)][0]};")
            out += self.emit_one(a, room, ind)
        return out

    # -- cutscenes, and skipping them ------------------------------------------------------
    # Esc skips a cutscene (VAR_CUTSCENEEXIT_KEY): the engine jumps to the
    # cutscene's override block, which ScummC runs at the end of the
    # cutscene too, so it does its work when VAR_OVERRIDE says the cutscene
    # was skipped. The game must end up as the whole cutscene would have
    # left it: every action is numbered, the cutscene sets cutStep to an
    # action's number as it starts it, and the override does what the
    # actions from cutStep on would still have done, each at once (the
    # one under way included: a walk ends where it was going, a pan where
    # it was panning to). A condition the cutscene has passed keeps the
    # branch it took; one it hasn't is decided when skipping, after what
    # comes before it is done.

    def cutscene(self, a: st.Cutscene, room: st.Room | None, ind: str) -> list[str]:
        steps: dict[int, tuple[int, int]] = {}
        last = 0

        def number(actions: list[st.Action]) -> None:
            nonlocal last
            for x in actions:
                last += 1
                first = last
                if isinstance(x, st.When):
                    number(x.then)
                    number(x.otherwise)
                steps[id(x)] = (first, last)
        number(a.actions)
        self.steps = steps
        body = self.emit(a.actions, room, ind + "        ")
        self.steps = None
        skip = [f"{ind}            {ln}" for ln in self.skip_prologue(a.actions)]
        skip += self.skip_lines(a.actions, room, ind + "            ", steps)
        return ([f"{ind}cutscene() {{", f"{ind}    try {{"] + body
                + [f"{ind}    }} override {{",
                   f"{ind}        if(VAR_OVERRIDE) {{    // skipped: do at once what it still had to do"]
                + skip + [f"{ind}        }}", f"{ind}    }}", f"{ind}}}"])

    @staticmethod
    def flat(actions: list[st.Action]) -> list[st.Action]:
        out: list[st.Action] = []
        for a in actions:
            out.append(a)
            if isinstance(a, st.When):
                out += Compiler.flat(a.then) + Compiler.flat(a.otherwise)
        return out

    def skip_prologue(self, actions: list[st.Action]) -> list[str]:
        """What a skip stops first, wherever it comes: the line being said,
        the library's scripts the cutscene waits on, and the sounds it plays
        once (those it loops are put right by the actions)."""
        every = self.flat(actions)
        out = ["stopTalking();"]
        if any(isinstance(x, (st.PanTo, st.Follow)) for x in every):
            out += ["stopScript(Lib::follow);", "stopScript(Lib::panTo);"]
        if any(isinstance(x, st.Fade) for x in every):
            out.append("stopScript(Lib::fade);")
        once = {x.sound.name: x.sound for x in every if isinstance(x, st.Play) and not x.loop}
        out += [f"stopSound({self.ref(snd)});" for snd in once.values()]
        return out

    def skip_lines(self, actions: list[st.Action], room: st.Room | None, ind: str,
                   steps: dict[int, tuple[int, int]]) -> list[str]:
        """The override's work for `actions`: what each still had to do,
        for cutStep at it or before it."""
        out: list[str] = []

        def block(cond: str, lines: list[str]) -> None:
            if lines:
                out.extend([f"{ind}if({cond}) {{"] + lines + [f"{ind}}}"])

        for a in actions:
            first, last = steps[id(a)]
            if isinstance(a, st.When):
                # Not reached: decide it now. Inside a branch: go on in it.
                block(f"cutStep <= {first}", self.instant_all([a], room, ind + "    "))
                split = steps[id(a.then[-1])][1] if a.then else first
                block(f"cutStep > {first} && cutStep <= {split}",
                      self.skip_lines(a.then, room, ind + "    ", steps))
                block(f"cutStep > {split} && cutStep <= {last}",
                      self.skip_lines(a.otherwise, room, ind + "    ", steps))
            else:
                block(f"cutStep <= {first}", [f"{ind}    {ln}" for ln in self.instant(a, room)])
        return out

    def instant_all(self, actions: list[st.Action], room: st.Room | None, ind: str) -> list[str]:
        """What `actions` do, at once, from their start."""
        out: list[str] = []
        for a in actions:
            if isinstance(a, st.When):
                then = self.instant_all(a.then, room, ind + "    ")
                other = self.instant_all(a.otherwise, room, ind + "    ")
                cond = self.cond(a.cond)
                if then:
                    out += [f"{ind}if({cond}) {{"] + then
                    out += ([f"{ind}}} else {{"] + other if other else []) + [f"{ind}}}"]
                elif other:
                    out += [f"{ind}unless({cond}) {{"] + other + [f"{ind}}}"]
            else:
                out += [f"{ind}{ln}" for ln in self.instant(a, room)]
        return out

    def instant(self, a: st.Action, room: st.Room | None) -> list[str]:
        """What one action leaves behind, done at once: nothing for what
        passes (a line said, a pause, a sound played once); the end of a
        walk, a pan, a fade or a screen effect; the rest as it is."""
        if isinstance(a, (st.Say, st.Pause)):
            return []
        if isinstance(a, st.Play):
            if not a.loop:
                return []
            snd = self.ref(a.sound)
            return [f"unless(isSoundRunning({snd})) {{"] + [f"    {ln}" for ln in self.play_lines(a.sound, True)] \
                + ["}"]
        if isinstance(a, st.WalkTo):
            who = self.actor_ref(a.actor)
            if isinstance(a.to, st.Actor):
                return [f"Lib::besideActor({who}, {a.to.name});"]
            if isinstance(a.to, st.Object):
                # Where walkActorToObj goes: the object's hotspot, then
                # facing the way its scene area says.
                area = self.scenes[a.to.room.name]["areas"][a.to.area]
                x, y = area["hotspot"]
                return [f"putActorAt({who}, {x}, {y}, {a.to.room.name});", f"setCurrentActor({who});",
                        f"setActorDirection({ANGLES[area['facing']]});"]
            p = self.point(a.to, room, a.where)
            return [f"putActorAt({who}, {p[1][0]}, {p[1][1]}, {p[0].name});"] if p else []
        if isinstance(a, st.Face):
            return [f"setCurrentActor({self.actor_ref(a.actor)});", f"setActorDirection({ANGLES[a.direction]});"]
        if isinstance(a, st.Fade):
            r, g, b = a.level
            return [f"Lib::fade({r}, {g}, {b}, 0);"]
        if isinstance(a, st.ScreenEffect):
            return [f"{'fadeIn' if a.enter else 'fadeOut'}({st.ENTER_EFFECTS['cut']});    // {a.effect}, at once"]
        if isinstance(a, st.PanTo):
            x = self.camera_target(a, room)
            return [f"Lib::cameraAt({x});"] if x is not None else []
        if isinstance(a, st.Follow):
            return [f"Lib::cameraOn({self.actor_ref(a.actor)});"]
        return [ln.strip() for ln in self.emit_one(a, room, "")]

    def check_voices(self) -> None:
        for a in self.game.actors:
            if a.voice is not None:
                try:
                    voices.check(a.voice)
                except voices.VoiceError as e:
                    self.error(f"actor {a.name}: {e}", a.where)

    def said(self, speaker: st.Actor | None, text: str, where: str | None) -> str:
        """The string of a line `speaker` (None: the player) says: with the
        code that plays its voice, when it has one."""
        who = speaker or self.game.player
        assert who is not None
        try:
            line = self.voicing.line(who.name, who.voice, text)
        except voices.VoiceError as e:
            self.error(f"{who.name}'s line {text!r}: {e}", where)
            return _q(text)
        if line is None:
            return _q(text)
        self.room_voices[line.symbol] = line
        return _q(f"%V{{{line.symbol}}}{text}")

    def voice_decls(self) -> list[str]:
        """The voices the file being written says, declared in its room (a
        string finds its voice among its room's), then forgotten."""
        out = []
        for sym, line in self.room_voices.items():
            data = ", ".join([_q(line.file)] + [str(t) for t in line.times])
            out.append(f"    voice {sym} = {{ {data} }};  // {line.source}, {line.seconds:g}s")
        self.room_voices = {}
        return out

    def emit_one(self, a: st.Action, room: st.Room | None, ind: str) -> list[str]:
        if isinstance(a, st.Say):
            if a.by is None or a.by is self.game.player:
                lines = [f"egoSay({self.said(None, a.text, a.where)});"]
            else:
                lines = [f"actorSay({a.by.name}, {self.said(a.by, a.text, a.where)});"]
            if a.wait:
                lines.append("waitForMessage();")
        elif isinstance(a, st.WalkTo):
            who = self.actor_ref(a.actor)
            if isinstance(a.to, (st.Object, st.Actor)):
                lines = [f"walkActorToObj({who}, {self.ref(a.to)}, 0);"]
            else:
                p = self.point(a.to, room, a.where)
                lines = [f"walkActorTo({who}, {p[1][0]}, {p[1][1]});"] if p else []
            lines.append(f"waitForActor({who});")
        elif isinstance(a, st.Place):
            who = self.actor_ref(a.actor)
            if a.at is None:
                lines = [f"putActorAt({who}, 0, 0, 0);"]
            else:
                p = self.point(a.at, room, a.where)
                lines = [f"putActorAt({who}, {p[1][0]}, {p[1][1]}, {p[0].name});"] if p else []
        elif isinstance(a, st.Face):
            lines = [f"setCurrentActor({self.actor_ref(a.actor)});",
                     f"actorTurnToDirection({ANGLES[a.direction]});"]
        elif isinstance(a, st.SetState):
            lines = [f"setObjectState({self.ref(a.obj)}, {self.state_number(a.obj, a.state)});"]
        elif isinstance(a, st.SetFlag):
            lines = [f"{a.flag.name} = {int(a.value)};"]
        elif isinstance(a, st.SetCounter):
            lines = [f"{a.counter.name} += {a.value};" if a.relative else f"{a.counter.name} = {a.value};"]
        elif isinstance(a, st.Give):
            lines = [f"pickupObject({self.ref(a.item)}, Items);"]
            if a.item.lying is not None:
                floor = f"{a.item.lying.room.name}::{a.item.name}"
                lines += [f"setObjectState({floor}, 0);",
                          f"setObjectClass({floor}, [ 0x80 + ClassUntouchable ]);"]
        elif isinstance(a, st.Take):
            lines = [f"setObjectOwner({self.ref(a.item)}, 0);"]
        elif isinstance(a, st.GoTo):
            p = self.point(a.at, a.room, a.where)
            t = a.transition or self.game.transition
            lines = self.transition_lines(t)
            if p:
                lines.append(f"putActorAt(VAR_EGO, {p[1][0]}, {p[1][1]}, {a.room.name});")
                if t.leave == "none":
                    # The room left stays on screen for the next to come over
                    # it: draw it once without the player, who is on their way
                    # (no input until the next room is entered: Lib::enterRoom).
                    lines += ["userPutOff();", "leavingRoom = 1;", "breakScript();"]
                lines.append(f"startRoom({a.room.name});")
        elif isinstance(a, st.Fade):
            r, g, b = a.level
            # A fade already done (at once, or nothing to change) costs no frame.
            lines = [f"Lib::fade({r}, {g}, {b}, {a.frames});", "while(isScriptRunning(Lib::fade)) breakScript();"]
        elif isinstance(a, st.ScreenEffect):
            effects = st.ENTER_EFFECTS if a.enter else st.LEAVE_EFFECTS
            lines = [f"{'fadeIn' if a.enter else 'fadeOut'}({effects[a.effect]});    // {a.effect}"]
        elif isinstance(a, st.Cutscene):
            return self.cutscene(a, room, ind)
        elif isinstance(a, st.When):
            then = self.emit(a.then, room, ind + "    ")
            out = [f"{ind}if({self.cond(a.cond)}) {{"] + then
            if a.otherwise:
                out += [f"{ind}}} else {{"] + self.emit(a.otherwise, room, ind + "    ")
            return out + [f"{ind}}}"]
        elif isinstance(a, st.Talk):
            s = f"Story::dlg_{a.dialogue.name}"
            # The dialogue ends with input off (Lib::endDialogue): on again here.
            lines = [f"{s}();", f"do breakScript() while(isScriptRunning({s}));", "userPutOn();"]
        elif isinstance(a, st.EndGame):
            x, y = a.at or (st.SCREEN[0] // 2, (self.layout.view_height if self.layout else 144) // 4)
            lines = ["Lib::endGame();", "cursorPrintBegin();", f"cursorPrintAt({x}, {y});",
                     f"cursorPrintColor({a.color});", "cursorPrintCenter();", "cursorPrintEnd();",
                     f"cursorPrint({_q(a.text)});"]
        elif isinstance(a, st.Play):
            lines = self.play_lines(a.sound, a.loop)
            if a.wait:
                lines.append(f"do breakScript() while(isSoundRunning({self.ref(a.sound)}));")
        elif isinstance(a, st.Stop):
            lines = [f"stopSound({self.ref(a.sound)});"]
        elif isinstance(a, st.SetCycle):
            c = a.cycle
            speed = self.cycle_speed(c) if a.running else 0
            lines = [f"{self.cycle_flag(c)} = {int(a.running)};",
                     f"// The cycle {c.name} runs in {c.room.name}: when there, now; else on entering.",
                     f"if(VAR_ROOM == {c.room.name}) setRoomCycleDelay({self.cycle_number(c)}, {speed});"]
        elif isinstance(a, st.PanTo):
            x = self.camera_target(a, room)
            speed = a.speed or self.walk_speed(None)
            lines = [f"Lib::panTo({x}, {speed});", "do breakScript() while(isScriptRunning(Lib::panTo));"] \
                if x is not None else []
        elif isinstance(a, st.Follow):
            speed = a.speed or self.walk_speed(a.actor)
            lines = [f"Lib::follow({self.actor_ref(a.actor)}, {speed});",
                     "do breakScript() while(isScriptRunning(Lib::follow));"]
        elif isinstance(a, st.Pause):
            lines = [f"delay({a.frames * 2});"]
        elif isinstance(a, st.Custom):
            lines = [f"// {a.name}  ({a.where})" if a.where else f"// {a.name}"]
            lines += [ln.rstrip() for ln in a.code.strip().splitlines()]
        else:
            raise StoryError(f"unknown action {a!r}", a.where)
        return [f"{ind}{ln}" for ln in lines]

    def handler_cases(self, thing: st.Thing, room: st.Room | None, ind: str,
                      extra: dict | None = None) -> list[str]:
        """The cases of an object's verb block (or an actor's switch): one
        per verb, the single-object handler under objB == 0 and the
        two-object ones under their target."""
        by_verb: dict[st.Verb, list[st.Handler]] = {}
        for h in self.handlers_of(thing):
            by_verb.setdefault(h.verb, []).append(h)
        for verb, actions in (extra or {}).items():
            pairs = [h for h in by_verb.get(verb, []) if h.target is not None]
            by_verb[verb] = [st.Handler(verb, None, actions, None)] + pairs
        out = []
        for verb, hs in by_verb.items():
            out.append(f"{ind}case {verb.ident}:")
            single = [h for h in hs if h.target is None]
            pairs = [h for h in hs if h.target is not None]
            for h in pairs:
                out.append(f"{ind}    if(objB == {self.ref(h.target)}) {{" + (f"  // {h.where}" if h.where else ""))
                out += self.emit(self.take_last(thing, h.actions), room, ind + "        ")
                out += [f"{ind}        return;", f"{ind}    }}"]
            if single:
                actions = self.take_last(thing, [a for h in single for a in h.actions])
                where = next((h.where for h in single if h.where), None)
                if pairs:
                    out.append(f"{ind}    unless(objB) {{" + (f"  // {where}" if where else ""))
                    out += self.emit(actions, room, ind + "        ")
                    out += [f"{ind}        return;", f"{ind}    }}"]
                else:
                    if where:
                        out.append(f"{ind}    // {where}")
                    out += self.emit(actions, room, ind + "    ")
                    out.append(f"{ind}    return;")
                    continue
            out += [f"{ind}    Story::defaultReply(vrb, objA, objB);", f"{ind}    return;"]
        return out

    def right_verb(self, thing: st.Thing) -> st.Verb:
        """What a right click on `thing` does: its own right_click verb, else
        Talk to for an actor, Walk to for an exit (going through it), Pick
        up for an item lying in a room, Open for an object that opens,
        else Look at; each only when the interface has it. Walk to when
        nothing else fits."""
        if thing.right is not None:
            return thing.right
        verbs = self.game.verbs
        handled = {h.verb for h in self.handlers_of(thing) if h.target is None}
        if isinstance(thing, st.Actor):
            picks = [st.TALK_TO]
        elif isinstance(thing, st.Object) and thing.exit_to is not None:
            picks = [st.WALK_TO]
        elif isinstance(thing, st.Object) and thing.item is not None:
            picks = [st.PICK_UP]
        elif st.OPEN in handled:
            picks = [st.OPEN]
        else:
            picks = []
        return next((v for v in [*picks, st.LOOK_AT] if v in verbs), st.WALK_TO)

    def handlers_of(self, thing: st.Thing) -> list[st.Handler]:
        return self.game.handlers_of(thing)

    # -- files ---------------------------------------------------------------------

    def header(self) -> str:
        g, lay = self.game, self.layout
        assert lay is not None
        verbs = g.verbs
        lines = []
        action = [f"{v.ident} @ {i}" for i, v in enumerate(verbs[1:], 2)]
        if action:
            lines.append(f"verb {', '.join(action)};")
        preps = sorted({v.prep for v in verbs if v.prep})
        for i, p in enumerate(preps):
            self.preps[p] = f"Prep{i}"
        if preps:
            lines.append(f"verb {', '.join(f'Prep{i} @ {FIRST_PREP_VERB + i}' for i in range(len(preps)))};")
        lines.append("")
        actors = [a.name for a in g.actors] + [n for s in self.scenes.values() for n in s["lights"]]
        lines.append(f"actor {', '.join(actors)};")
        bits = [f.name for f in g.flags] + [d.once_flag(o) for d in g.dialogues for n in d.nodes
                                            for o in n.options if o.once]
        bits += [self.cycle_flag(c) for r in g.rooms for c in r.cycles]
        if bits:
            lines.append(f"bit {', '.join(bits)};")
        if g.counters:
            lines.append(f"int {', '.join(c.name for c in g.counters)};")
        lines.append("")
        lines.append("room Story {")
        lines.append("    script main(int bootParam);")
        lines += [f"    script {name}({args});" for name, _, args in HOOKS]
        for d in g.dialogues:
            lines.append(f"    script dlg_{d.name}();")
        lines.append("}")
        for room in g.rooms:
            objs = "".join(f" object {o.name};" for o in room.objects)
            lines.append(f"room {room.name} {{{objs} }}")
        if g.items:
            lines.append(f"room Items {{{''.join(f' object {i.name};' for i in g.items)} }}")
        if g.sounds:
            lines.append(f"room Sounds {{{''.join(f' sound {snd.name};' for snd in g.sounds)} }}")
        source = g.where.split(":")[0] if g.where else "story.py"
        return interface.header(
            lines, f"Generated by maniac build from {source}. Do not edit.",
            LAST_ACTION=len(verbs), FIRST_BUTTON=1 if st.WALK_TO in g.interface.verbs else 2,
            INV_SLOTS=len(lay.slots), INV_COLUMNS=max(lay.inv_columns, 1), CHOICE_LINES=min(len(lay.lines), 8),
            INV_VERB=st.USE.ident if st.USE in verbs else 0, VIEW_HEIGHT=lay.view_height,
            VERB_COLOR=lay.colors.verb, RIGHT_COLOR=lay.colors.right, ITEMS_ROOM="Items" if g.items else 0)

    def story_room(self) -> str:
        g, lay = self.game, self.layout
        assert lay is not None and g.player is not None and g.start_room is not None
        c = lay.colors
        out = ["// SPDX-License-Identifier: GPL-3.0-or-later",
               "// Generated by maniac build. Do not edit.", "",
               "#include <scummVars6.s>", '#include "game.sch"', "", "room Story {",
               f'    chset font @ 1 = "{g.font}.char";']
        for a in g.actors:
            if a.costume:
                out.append(f'    cost {a.name}Costume = "{a.costume}.cost";')
        if g.cursor:
            hx, hy = g.cursor.hotspot
            out += ["", "    // Only its picture is used: the mouse pointer.",
                    "    object cursor {", "        x = 0; y = 0;", '        name = "cursor";',
                    "        class = { ClassUntouchable };",
                    f'        states = {{ {{ {hx}, {hy}, "{g.cursor.image}" }} }};', "    }"]

        # The interface.
        out += ["", "    script setupInterface() {"]
        verb_names = {v: v.label for v in g.verbs}
        buttons = {b.verb: b for b in lay.buttons}
        for v in g.verbs:
            out += [f"        setCurrentVerb({v.ident});", "        initVerb();",
                    f"        setVerbName({_q(verb_names[v])});"]
            b = buttons.get(v)
            if b is not None:
                out += [f"        setVerbXY({b.x}, {b.y});", f"        setVerbColor({c.verb});",
                        f"        setVerbHiColor({c.highlight});", f"        setVerbDimColor({c.dim});",
                        f"        setVerbKey('{v.key}');"]
        for prep, verb in self.preps.items():
            out += [f"        setCurrentVerb({verb});", "        initVerb();", f"        setVerbName({_q(prep)});"]
        out += ["        setCurrentVerb(SentenceLine);", "        initVerb();",
                f"        setVerbXY({lay.sentence[0]}, {lay.sentence[1]});",
                f"        setVerbColor({c.sentence});", f"        setVerbHiColor({c.sentence});"]
        for i, (x, y) in enumerate(lay.slots):
            out += [f"        setCurrentVerb(InvSlot0 + {i});", "        initVerb();", f"        setVerbXY({x}, {y});"]
        if lay.arrows and lay.slots:
            for verb, (x, y), label in zip(("InvUp", "InvDown"), lay.arrows, lay.arrow_labels, strict=True):
                out += [f"        setCurrentVerb({verb});", "        initVerb();", f"        setVerbName({_q(label)});",
                        f"        setVerbXY({x}, {y});", f"        setVerbColor({c.arrows});",
                        f"        setVerbHiColor({c.highlight});"]
        for i, (x, y) in enumerate(lay.lines[:8]):
            out += [f"        setCurrentVerb(Choice0 + {i});", "        initVerb();", f"        setVerbXY({x}, {y});",
                    f"        setVerbColor({c.line});", f"        setVerbHiColor({c.highlight});"]
        arrows = lay.line_arrows or ((0, 0), (0, 0))
        for verb, (x, y), label in zip(("ChoiceUp", "ChoiceDown"), arrows, lay.line_arrow_labels, strict=True):
            out += [f"        setCurrentVerb({verb});", "        initVerb();", f"        setVerbName({_q(label)});",
                    f"        setVerbXY({x}, {y});", f"        setVerbColor({c.arrows});",
                    f"        setVerbHiColor({c.highlight});"]
        out += ["        setCurrentVerb(ChoiceAway);", "        initVerb();"]
        out.append("    }")

        # The library's hooks.
        out += ["", "    script prepOf(int vrb) {", "        libResult = 0;"]
        for v in g.verbs:
            if v.prep:
                out.append(f"        if(vrb == {v.ident}) libResult = {self.preps[v.prep]};")
        out += ["    }", "", "    script needsTarget(int vrb, int obj) {", "        libResult = 1;"]
        for item in g.items:
            for h in self.handlers_of(item):
                if h.target is None and h.verb.prep:
                    out.append(f"        if(obj == {self.ref(item)} && vrb == {h.verb.ident}) libResult = 0;")
        out += ["    }", "", "    script actorHandles(int vrb, int act) {", "        libResult = 0;"]
        for a in g.actors:
            vs = sorted({h.verb.ident for h in self.handlers_of(a)})
            for v in vs:
                out.append(f"        if(act == {a.name} && vrb == {v}) libResult = 1;")
        out += ["    }", "", "    script actorVerb(int vrb, int act, int objB) {", "        int objA;",
                "        objA = act;"]
        for a in g.actors:
            if self.handlers_of(a):
                out += [f"        if(act == {a.name}) {{", "            switch(vrb) {"]
                out += self.handler_cases(a, None, "            ")
                out += ["            }", "        }"]
        out += ["    }", "", "    script defaultReply(int vrb, int objA, int objB) {", "        switch(vrb) {"]
        for v in g.verbs:
            if v is not st.WALK_TO and v.reply != st.USE.reply:
                out += [f"        case {v.ident}:", f"            egoSay({self.said(None, v.reply, None)});",
                        "            return;"]
        out += ["        }", f"        egoSay({self.said(None, st.USE.reply, None)});", "    }"]
        player = g.player
        default = next((v for v in (st.LOOK_AT,) if v in g.verbs), st.WALK_TO)
        out += ["", "    script rightVerb(int obj) {", f"        libResult = {default.ident};"]
        for thing in self.things():
            if thing is player or (isinstance(thing, st.Actor) and not thing.costume):
                continue
            v = self.right_verb(thing)
            if v is not default:
                out.append(f"        if(obj == {self.ref(thing)}) libResult = {v.ident};")
        out.append("    }")

        # Dialogues.
        for d in g.dialogues:
            out += self.dialogue(d)

        # main.
        p = g.player
        out += ["", "    // The engine starts here.", "    script main(int bootParam) {",
                "        VAR_TALKSTOP_KEY = '.';", "        VAR_CUTSCENEEXIT_KEY = 27;",
                "        VAR_TIMER_NEXT = 2;    // 30 frames a second", "",
                "        setScreen(0, VIEW_HEIGHT);", "        initCharset(font);"]
        for a in g.actors:
            out += ["", f"        setCurrentActor({a.name});", "        initActor();"]
            if a.costume:
                out.append(f"        setActorCostume({a.name}Costume);")
            out += [f"        setActorName({_q(a.label)});", f"        setActorTalkColor({a.talk_color});"]
            if a.walk_speed:
                out.append(f"        setActorWalkSpeed({a.walk_speed[0]}, {a.walk_speed[1]});")
            if a.anim_speed is not None:
                out.append(f"        setActorAnimSpeed({a.anim_speed});")
            if a.ignore_boxes:
                out.append("        setActorIgnoreBoxes();")
        out += ["", f"        VAR_EGO = {p.name};"]
        for f in g.flags:
            if f.initial:
                out.append(f"        {f.name} = 1;")
        for cnt in g.counters:
            if cnt.initial:
                out.append(f"        {cnt.name} = {cnt.initial};")
        for r in g.rooms:
            out += [f"        {self.cycle_flag(c)} = 1;" for c in r.cycles if c.running]
        if g.cursor:
            out += ["        setCursorImage(cursor, Story);",
                    f"        setCursorHotspot({g.cursor.hotspot[0]}, {g.cursor.hotspot[1]});",
                    f"        setCursorTransparency({g.cursor.transparent});"]
        out += [f"        Lib::hook({hook}, Story::{name});" for name, hook, _ in HOOKS]
        out.append("        Lib::start();")
        for item in g.items:
            if item.carried:
                out.append(f"        pickupObject({self.ref(item)}, Items);")
        if g.start_at:
            pt = self.point(g.start_at, g.start_room, g.where)
            if pt:
                out.append(f"        putActorAt(VAR_EGO, {pt[1][0]}, {pt[1][1]}, {g.start_room.name});")
        out += [f"        {ln}" for ln in self.transition_lines(g.transition)]
        out += [f"        startRoom({g.start_room.name});", "    }", "}"]
        head = out.index("room Story {") + 1
        out[head:head] = self.voice_decls()
        return "\n".join(out) + "\n"

    def dialogue(self, d: st.Dialogue) -> list[str]:
        nodes = {n.name: i for i, n in enumerate(d.nodes, 1)}
        out = ["", f"    // The dialogue {d.name} ({d.where}).", f"    script dlg_{d.name}() {{",
               "        int node;", "        Lib::beginDialogue();", "        node = 1;", "        while(node) {"]
        for i, n in enumerate(d.nodes, 1):
            out.append(f"            {'if' if i == 1 else '} else if'}(node == {i}) {{")
            for o in n.options:
                conds = []
                if o.once:
                    conds.append(f"!{d.once_flag(o)}")
                if o.when is not None:
                    conds.append(f"({self.cond(o.when)})")
                test = " && ".join(conds)
                body = [f"Lib::offer({o.number});", f"setVerbName({_q(o.text)});"]
                if test:
                    out.append(f"                if({test}) {{")
                    out += [f"                    {b}" for b in body] + ["                }"]
                else:
                    out += [f"                {b}" for b in body]
        out += ["            }",
                "            if(numChoices) {",
                "                Lib::showChoices();",
                "                do breakScript() while(chosenLine == 0);",
                "                Lib::hideChoices();",
                "                switch(chosenLine) {"]
        for n in d.nodes:
            for o in n.options:
                out.append(f"                case {o.number}:  // {o.where}")
                ind = "                    "
                if o.once:
                    out.append(f"{ind}{d.once_flag(o)} = 1;")
                if o.say:
                    out += [f"{ind}egoSay({self.said(None, o.text, o.where)});", f"{ind}waitForMessage();"]
                out += self.emit(o.actions, None, ind)
                if o.to == "":
                    out.append(f"{ind}node = 0;")
                elif o.to:
                    out.append(f"{ind}node = {nodes[o.to]};")
                out.append(f"{ind}break;")
        out += ["                }", "            } else", "                node = 0;", "        }",
                "        Lib::endDialogue();", "    }"]
        return out

    def items_room(self) -> str:
        out = ["// SPDX-License-Identifier: GPL-3.0-or-later", "// Generated by maniac build. Do not edit.", "",
               "#include <scummVars6.s>", '#include "game.sch"', "",
               "// What the player can carry: the inventory shows each one's picture.", "room Items {"]
        for item in self.game.items:
            out += [f"    object {item.name} {{  // {item.where}", "        x = 0; y = 0;",
                    f"        name = {_q(item.label)};", f'        states = {{ {{ 0, 0, "{item.icon}" }} }};',
                    "        state = 1;"]
            cases = self.handler_cases(item, item.lying.room if item.lying else None, "        ")
            if cases:
                out += ["        verb(int vrb, int objA, int objB) {"] + cases + ["        }"]
            out.append("    }")
        out.append("}")
        head = out.index("room Items {") + 1
        out[head:head] = self.voice_decls()
        return "\n".join(out) + "\n"

    def sounds_room(self) -> str:
        out = ["// SPDX-License-Identifier: GPL-3.0-or-later", "// Generated by maniac build. Do not edit.", "",
               '#include "game.sch"', "",
               "// The sounds: a room only holds them; any room's scripts play them.", "room Sounds {"]
        for snd in self.game.sounds:
            out.append(f'    sound {snd.name} = "{snd.name}.soun";  // {snd.where}')
        out.append("}")
        return "\n".join(out) + "\n"

    def room_file(self, room: st.Room) -> str:
        scene = self.scenes[room.name]
        out = ["// SPDX-License-Identifier: GPL-3.0-or-later", "// Generated by maniac build. Do not edit.", "",
               "#include <scummVars6.s>", '#include "game.sch"', "",
               f"// {room.where}: the scene {room.scene!r}.", f"room {room.name} {{",
               f'    image = "{scene["image"]}";']
        if scene["zplanes"]:
            out.append(f"    zplane = {{ {', '.join(_q(z) for z in scene['zplanes'])} }};")
        if scene["boxes"]:
            out.append(f'    boxd = "{scene["boxes"]}";')
        out.append("    trans = 0;")
        head = len(out)
        for n, (name, cyc) in enumerate(scene["cycles"].items(), 1):
            first, last = cyc["colors"]
            way = "backward" if cyc["backward"] else "forward"
            out.append(f"    cycle {name} @ {n} = {{ {cyc['delay']}, {2 if cyc['backward'] else 0}, {first}, {last} }};"
                       f"  // colours {first}-{last} move {way} every {cyc['delay']} ticks")
        for name, light in scene["lights"].items():
            out.append(f'    cost {name}Costume = "{light["costume"]}.cost";')
        for obj in room.objects:
            area = scene["areas"][obj.area]
            x, y, w, h = area["rect"]
            hx, hy = area["hotspot"][0] - x, area["hotspot"][1] - y
            initial = "here" if obj.item is not None else obj.states[0]
            out += ["", f"    object {obj.name} {{  // {obj.where}", f"        x = {x}; y = {y}; w = {w}; h = {h};",
                    f"        hs_x = {hx}; hs_y = {hy};", f"        dir = {DIRS[area['facing']]};",
                    f"        name = {_q(obj.label)};"]
            pics = self.pictures(obj)
            if pics:
                states = ", ".join(f'{{ {hx}, {hy}, "{area["pictures"][s]}" }}' for s in pics)
                out.append(f"        states = {{ {states} }};")
            out.append(f"        state = {self.state_number(obj, initial)};")
            extra = None
            thing: st.Thing = obj
            if obj.item is not None:
                thing = obj.item
                pick = [st.Give(obj.item)]
                own = [h for h in obj.item.handlers if h.verb is st.PICK_UP and h.target is None]
                extra = {st.PICK_UP: pick + (own[0].actions if own else [])}
            cases = self.handler_cases(thing, room, "        ", extra)
            if cases:
                out += ["        verb(int vrb, int objA, int objB) {"] + cases + ["        }"]
            out.append("    }")
        out += ["", "    local script entry() {"]
        if scene["size"][0] > st.SCREEN[0]:
            out += [f"        // The scene is {scene['size'][0]} wide, wider than the screen: the camera "
                    "follows the player.",
                    "        Lib::cameraOn(VAR_EGO);"]
        if room.music is not None:
            tune = self.ref(room.music)
            others = [m for m in self.game.sounds if isinstance(m, st.Music) and m is not room.music]
            out += [f"        // The room's music, looping, unless it plays already ({room.where}).",
                    f"        unless(isSoundRunning({tune})) {{"]
            out += [f"            stopSound({self.ref(m)});" for m in others]
            out += [f"            {ln}" for ln in self.play_lines(room.music, True)]
            out.append("        }")
        for name, light in scene["lights"].items():
            r, g, b = light["scale"]
            first, last = light["colors"]
            fx, fy = light["feet"]
            out += [f"        // The light {name!r}: an actor in shadow mode recolours what is under it.",
                    f"        setRoomShadow({r}, {g}, {b}, {first}, {last});",
                    f"        setCurrentActor({name});", "        initActor();",
                    f"        setActorCostume({name}Costume);", "        setActorShadowMode(32);",
                    "        setActorIgnoreBoxes();",
                    f"        setObjectClass({name}, [ 0x80 + ClassUntouchable ]);",
                    f"        putActorAt({name}, {fx}, {fy}, {room.name});"]
        for c in room.cycles:
            out += [f"        // The cycle {c.name} ({c.where}) as the story left it: stopped or running.",
                    f"        unless({self.cycle_flag(c)}) setRoomCycleDelay({self.cycle_number(c)}, 0);"]
        out += self.emit(room.entry, room, "        ")
        out += ["    }", "}"]
        out[head:head] = self.voice_decls()
        return "\n".join(out) + "\n"

    def write(self) -> list[Path]:
        self.out.mkdir(parents=True, exist_ok=True)
        files = {"game.sch": self.header(), "story.scc": self.story_room()}
        if self.game.items:
            files["items.scc"] = self.items_room()
        if self.game.sounds:
            files["sounds.scc"] = self.sounds_room()
        for room in self.game.rooms:
            files[f"room_{room.name}.scc"] = self.room_file(room)
        paths = []
        for name, text in files.items():
            path = self.out / name
            path.write_text(text)
            if name.endswith(".scc"):
                paths.append(path)
        return paths


def story_line(source: Path, line: int) -> str | None:
    """The story.py line a line of generated code comes from: the nearest
    `// story.py:N` comment at or above it."""
    try:
        lines = Path(source).read_text().splitlines()[:line]
    except OSError:
        return None
    for text in reversed(lines):
        m = re.search(r"//.*?\b([\w.-]+\.py:\d+)", text)
        if m:
            return m.group(1)
    return None


def compile_story(game: st.Game, out: Path) -> Compiled:
    """Check `game` against the scenes in `out` and write its ScummC sources
    there. Raises StoryErrors listing every mistake found."""
    c = Compiler(game, Path(out))
    c.load_scenes()
    c.check()
    if c.errors:
        raise StoryErrors(c.errors)
    sources = c.write()
    if c.errors:
        raise StoryErrors(c.errors)
    c.voicing.save()
    c.warnings += [f"{f}: no line of the story has this name (tools/maniac voices lists them)"
                   for f in c.voicing.unused_recordings()]
    states = {(r.name, o.name): {s: c.state_number(o, s) for s in o.states}
              for r in game.rooms for o in r.objects}
    return Compiled(sources, c.warnings, states, game.music_driver)
