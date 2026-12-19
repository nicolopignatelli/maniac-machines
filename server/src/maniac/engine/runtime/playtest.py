# SPDX-License-Identifier: GPL-3.0-or-later
"""Playtest scripts: walkthroughs with expectations, replayed by `maniac play`.

One command per line, `#` comments (see strip_comment), and `expect` lines
that check the game's state; see docs/bridge-protocol.md#playtest-scripts.
A command is a bridge command or one the server adds (`choose`, `approach`,
`save NAME`, `load NAME`: see maniac.engine.runtime.driver, Driver.run).
Things are named by number, by their symbol in the sources or by the name the
player sees (see maniac.engine.runtime.game).

The plain checks: `expect room ROOM`, `expect var N V` and `expect bitvar N
V` (equality), `expect has ITEM` / `lacks ITEM` (the player's inventory),
`expect state OBJECT STATE` (a number, or a story's state name), `expect
offered TEXT` / `not_offered TEXT` (a visible verb shows TEXT, as `choose`
compares it) and `expect idle` (the game waits for the player).

Field checks (`expect actor|verb|object REF ...`, `expect pixel X Y ...`,
`expect region X Y W H ...`, `expect text ...`, `expect game ...` for the
whole state) take any field of the bridge's state for that thing; a dotted
path reaches inside (`drawn.hidden`, `rect.0`, `layers.actor`). The value is
compared as text, ignoring case, unless an operator comes first:
`expect actor hero drawn.hidden > 0`. Operators: == != < <= > >=, and `has`
and `lacks` for lists (`expect object can class_names has ClassUntouchable`).

`mark NAME X Y W H` remembers what a screen rectangle shows; `expect changed
NAME` (or `unchanged`) later compares it with what it shows then: the
colours shown, so a palette change counts. Pixels, regions and marks take
room coordinates after a `room` word (`expect region 580 88 120 28 room
layers.object > 0`): the same spot of a scrolling room wherever the camera
is, as long as it is all on screen.

`expect said TEXT` holds once a line containing TEXT was said since the
playtest began (`not_said`: none was); `printed` likewise for text printed
on screen. These and `played`, `ended`, `stopped` and `voiced` below look at
everything since the playtest began, so an earlier line can satisfy a later
expectation: check soon after the step that causes it.

`approach THING` walks the player toward an object or actor off screen in a
room wider than the screen, until it is on screen (maniac.engine.runtime.driver).

Sound: `expect played NAME` (a script started it at some point), `ended
NAME` (it ran to its end), `stopped NAME` (a script stopped it), `playing
NAME` / `not_playing NAME` (now), `expect sound NAME FIELD [OP] VALUE` (a
playing sound's fields: frames, plays, kind) and `expect audio [FRAMES]
FIELD [OP] VALUE` (what was heard over the last FRAMES frames, default 1:
peak, rms, silent; stepped sessions only).

Voices: `expect voiced TEXT` (a line containing TEXT was spoken aloud: its
voice started), `expect voice none` (no voice plays now) and `expect voice
FIELD [OP] VALUE` (the voice playing: line, text, source, actor_symbol,
frames). The speaker's mouth is its animation: `expect actor gardener anim
talkStart` (open) or `talkStop` (closed).

Colour cycles: `expect cycle NAME FIELD [OP] VALUE`, a cycle of the
current room by its name in the scene: running, delay, backward, colors and
steps (taken since the room was entered).

Screen effects (room transitions, screen_out and screen_in) run within one
frame. `expect transition leave|enter FIELD [OP] VALUE` checks the last of
each phase: name, effect, frame, steps. The screen as shown at each of its
steps is kept: `expect pixel X Y during leave 4 rgb "[0, 0, 0]"`, `expect
region 0 0 320 144 during enter 13 brightness.max > 0`.

`wait_until MAX_FRAMES EXPECTATION` runs the game a frame at a time until the
expectation holds (`wait_until 600 object door state 1`), and fails if it
still doesn't after MAX_FRAMES.

Engine warnings (a script did something the engine let pass) fail the
playtest unless an `expect warned TEXT` line accounts for them.
"""

from __future__ import annotations

import json
import operator
import shlex
from collections.abc import Callable
from pathlib import Path

from .bridge import BridgeError, EngineFatal
from .driver import Driver
from .game import Game

OPS = {"==": operator.eq, "!=": operator.ne, "<": operator.lt, "<=": operator.le,
       ">": operator.gt, ">=": operator.ge, "has": None, "lacks": None}


class ExpectationFailed(Exception):
    pass


def _condition(args: list[str], usage: str, ref_needed: bool) -> tuple[str, str, str, str]:
    """Split `[REF...] FIELD [OP] VALUE` into its parts."""
    if len(args) >= 3 and args[-2] in OPS:
        head, op, want = args[:-2], args[-2], args[-1]
    else:
        head, op, want = args[:-1], "==", (args[-1] if args else "")
    if not head or (ref_needed and len(head) < 2):
        raise ExpectationFailed(f"usage: expect {usage}")
    return " ".join(head[:-1]), head[-1], op, want


def field_value(item: dict, path: str):
    """item["a"]["b"][0] for path "a.b.0"."""
    value = item
    for part in path.split("."):
        if isinstance(value, dict) and part in value:
            value = value[part]
        elif isinstance(value, list) and part.lstrip("-").isdigit() and -len(value) <= int(part) < len(value):
            value = value[int(part)]
        else:
            fields = ", ".join(value) if isinstance(value, dict) else f"{type(value).__name__} {json.dumps(value)}"
            raise ExpectationFailed(f"no field {path!r} (at {part!r}: {fields})")
    return value


def _number(text: str) -> float | None:
    try:
        return float(text)
    except ValueError:
        return None


def _same(got: str, want: str) -> bool:
    a, b = _number(got), _number(want)
    return (a == b) if a is not None and b is not None else got.strip().lower() == want.strip().lower()


def _check_field(what: str, item: dict, path: str, op: str, want: str) -> str:
    value = field_value(item, path)
    got = value if isinstance(value, str) else json.dumps(value)  # true/false/null as in the protocol
    a, b = _number(got), _number(want)
    if op in ("has", "lacks"):
        if not isinstance(value, list):
            raise ExpectationFailed(f"{what} {path} is {got}: {op} needs a list")
        found = any(_same(v if isinstance(v, str) else json.dumps(v), want) for v in value)
        ok = found == (op == "has")
    elif op == "==" or op == "!=":
        same = (a == b) if a is not None and b is not None else got.strip().lower() == want.strip().lower()
        ok = same if op == "==" else not same
    elif a is None or b is None:
        raise ExpectationFailed(f"{what} {path} is {got}: {op} needs numbers")
    else:
        ok = OPS[op](a, b)
    if not ok:
        raise ExpectationFailed(f"expected {what} {path} {op} {want}, got {got}")
    return f"{what} {path} {op} {want} ({got.strip()})"


def _sound(g: Game, ref: str) -> int:
    try:
        return g.sound_id(ref)
    except BridgeError as e:
        raise ExpectationFailed(str(e)) from None


def check_expect(g: Game, args: list[str], said: list[str], printed: list[str]) -> str:
    """Check one `expect` line. Things are named by number, by their symbol in
    the sources or by the name the player sees (see maniac.engine.runtime.game)."""
    kind = args[0] if args else ""
    if kind == "room":
        st = g.state()
        want = g.number("room", args[1])
        if st["room"] != want:
            raise ExpectationFailed(f"expected room {args[1]}, in room {st.get('room_name') or st['room']}")
        return f"room {args[1]}"
    if kind in ("var", "bitvar"):
        num = g.number(("var", "array") if kind == "var" else "bitvar", args[1])
        got = g.command(f"{kind} {num}")["value"]
        if got != int(args[2]):
            raise ExpectationFailed(f"expected {kind} {args[1]} == {args[2]}, got {got}")
        return f"{kind} {args[1]} == {got}"
    if kind in ("has", "lacks"):
        inv = [i for i in g.state()["inventory"] if i["ego"]]
        want = " ".join(args[1:])
        found = any(want.lower() in (str(i["id"]), i["name"].lower(), i.get("symbol", "").lower())
                    for i in inv)
        if found != (kind == "has"):
            names = ", ".join(i["name"] for i in inv) or "(empty)"
            verb = "contain" if kind == "has" else "not contain"
            raise ExpectationFailed(f"expected inventory to {verb} {want!r}; inventory: {names}")
        return f"{kind} {want}"
    if kind in ("said", "not_said"):
        want = " ".join(args[1:]).lower()
        hit = any(want in t.lower() for t in said)
        if hit != (kind == "said"):
            raise ExpectationFailed(f"{'nobody' if kind == 'said' else 'somebody'} said {want!r}; "
                                    f"dialogue so far: {said[-5:]}")
        return f"{kind} {want!r}"
    if kind == "printed":
        want = " ".join(args[1:]).lower()
        if not any(want in t.lower() for t in printed):
            raise ExpectationFailed(f"{want!r} was not printed; printed so far: {printed[-5:]}")
        return f"printed {want!r}"
    if kind == "state":
        # expect state OBJ STATE: a number, or the state's name in a story
        ref, want = " ".join(args[1:-1]), args[-1]
        obj = g.object_id(ref)
        number = int(want) if want.lstrip("-").isdigit() else g.symbols.state(obj, want)
        if number is None:
            raise ExpectationFailed(f"object {ref} has no state called {want!r}")
        got = next((o for o in g.state()["objects"] if o["id"] == obj), None)
        if got is None or got["state"] != number:
            shown = f"{got['state']}" + (f" ({got['state_name']})" if got and got.get("state_name") else "") \
                if got else "not in the room"
            raise ExpectationFailed(f"expected object {ref} in state {want}, got {shown}")
        return f"state {ref} == {want}"
    if kind in ("offered", "not_offered"):
        # expect offered TEXT: a visible verb shows TEXT (a dialogue line)
        want = " ".join(args[1:])
        if bool(g.shown_verbs(want)) != (kind == "offered"):
            shown = [v["name"] for v in g.state()["verbs"] if v["mode"] == "visible" and v["name"]]
            raise ExpectationFailed(f"expected {want!r} {'' if kind == 'offered' else 'not '}to be offered; "
                                    f"on screen: {shown}")
        return f"{kind} {want!r}"
    if kind == "idle":
        if not g.state()["flags"]["idle"]:
            raise ExpectationFailed("expected the game to be idle (player in control)")
        return "idle"
    if kind in ("actor", "verb", "object"):
        # expect actor|verb|object REF FIELD [OP] VALUE
        ref, field, op, want = _condition(args[1:], f"{kind} REF FIELD [OP] VALUE", ref_needed=True)
        try:
            item = g.find(kind, ref)
        except BridgeError as e:
            raise ExpectationFailed(str(e)) from None
        return _check_field(f"{kind} {ref}", item, field, op, want)
    if kind == "cycle":
        # expect cycle REF FIELD [OP] VALUE   (a colour cycle of the current room)
        ref, field, op, want = _condition(args[1:], "cycle REF FIELD [OP] VALUE", ref_needed=True)
        try:
            item = g.cycle(ref)
        except BridgeError as e:
            raise ExpectationFailed(str(e)) from None
        return _check_field(f"cycle {ref}", item, field, op, want)
    if kind in ("pixel", "region"):
        # expect pixel X Y [room | during PHASE STEP] FIELD [OP] VALUE
        # expect region X Y W H [room | during PHASE STEP] FIELD [OP] VALUE
        # (screen coordinates, or room ones; during: as shown at a step of
        # the last screen effect of a phase, leave or enter)
        k = 3 if kind == "pixel" else 5
        usage = f"{kind} {'X Y' if kind == 'pixel' else 'X Y W H'} [room | during PHASE STEP] FIELD [OP] VALUE"
        word = args[k] if len(args) > k else None
        n = k + {"room": 1, "during": 3}.get(word, 0)
        if len(args) < n + 2 or not all(a.lstrip("-").isdigit() for a in args[1:k]) \
                or (word == "during" and not (args[k + 1] in ("leave", "enter") and args[k + 2].isdigit())):
            raise ExpectationFailed(f"usage: expect {usage}")
        _, field, op, want = _condition(args[n:], usage, ref_needed=False)
        what = f"{kind} " + " ".join(args[1:n])
        try:
            got = g.command(what)
        except BridgeError as e:
            raise ExpectationFailed(str(e)) from None
        return _check_field(what, got, field, op, want)
    if kind == "transition":
        # expect transition PHASE FIELD [OP] VALUE   (the last screen effect of a phase, leave or enter)
        phase, field, op, want = _condition(args[1:], "transition leave|enter FIELD [OP] VALUE", ref_needed=True)
        if phase not in ("leave", "enter"):
            raise ExpectationFailed(f"transition {phase}: the phase is leave or enter")
        item = g.state()["transitions"][phase]
        if item is None:
            raise ExpectationFailed(f"no screen effect has {'shown' if phase == 'enter' else 'taken away'} "
                                    "a room yet")
        return _check_field(f"transition {phase}", item, field, op, want)
    if kind in ("playing", "not_playing"):
        # expect playing|not_playing SOUND
        if len(args) != 2:
            raise ExpectationFailed(f"usage: expect {kind} SOUND")
        num = _sound(g, args[1])
        sounds = g.state()["sounds"]
        if any(x["id"] == num for x in sounds) != (kind == "playing"):
            now = ", ".join(x.get("symbol") or str(x["id"]) for x in sounds) or "nothing"
            raise ExpectationFailed(f"expected {args[1]} {'' if kind == 'playing' else 'not '}to be playing; "
                                    f"playing: {now}")
        return f"{kind} {args[1]}"
    if kind == "sound":
        # expect sound SOUND FIELD [OP] VALUE   (a sound that is playing)
        ref, field, op, want = _condition(args[1:], "sound SOUND FIELD [OP] VALUE", ref_needed=True)
        num = _sound(g, ref)
        item = next((x for x in g.state()["sounds"] if x["id"] == num), None)
        if item is None:
            raise ExpectationFailed(f"sound {ref} is not playing")
        return _check_field(f"sound {ref}", item, field, op, want)
    if kind == "audio":
        # expect audio [FRAMES] FIELD [OP] VALUE   (the sound mixed over the last FRAMES frames)
        rest = args[1:]
        frames = rest.pop(0) if rest and rest[0].isdigit() else "1"
        _, field, op, want = _condition(rest, "audio [FRAMES] FIELD [OP] VALUE", ref_needed=False)
        try:
            item = g.command(f"audio {frames}")
        except BridgeError as e:
            raise ExpectationFailed(str(e)) from None
        return _check_field(f"audio {frames}", item, field, op, want)
    if kind == "voice":
        # expect voice none | expect voice FIELD [OP] VALUE   (the voice playing now)
        now = g.state().get("voice")
        if args[1:] == ["none"]:
            if now:
                raise ExpectationFailed(f"expected no voice, but {now.get('line') or now['voice']} plays")
            return "voice none"
        _, field, op, want = _condition(args[1:], "voice none | voice FIELD [OP] VALUE", ref_needed=False)
        if not now:
            raise ExpectationFailed("no voice is playing")
        return _check_field("voice", now, field, op, want)
    if kind == "game":
        # expect game FIELD [OP] VALUE   (any field of the whole state: flags.idle, room_name, ...)
        _, field, op, want = _condition(args[1:], "game FIELD [OP] VALUE", ref_needed=False)
        return _check_field("game", g.state(), field, op, want)
    if kind == "text":
        # expect text FIELD [OP] VALUE   (text drawn in the room view)
        _, field, op, want = _condition(args[1:], "text FIELD [OP] VALUE", ref_needed=False)
        return _check_field("text", g.state()["text"], field, op, want)
    raise ExpectationFailed(f"unknown expectation {' '.join(args)!r} (room, var, bitvar, has, lacks, said, "
                            "not_said, printed, state, offered, not_offered, actor, verb, object, pixel, region, "
                            "text, game, idle, warned, changed, unchanged, played, ended, stopped, playing, "
                            "not_playing, sound, audio, voiced, voice, cycle, transition)")


class Transcript:
    """What has been said, printed, played and warned so far, from the bridge's event log."""

    def __init__(self, g: Game):
        self.g = g
        self.said: list[str] = []
        self.printed: list[str] = []
        # Sound events: (sound number, action: start, stop or end, frame)
        self.sounds: list[tuple[int, str, int]] = []
        # Voices that started: (line, text, frame)
        self.voices: list[tuple[str, str, int]] = []
        # Engine warnings: [text, script line, expected by an `expect warned`]
        self.warnings: list[list] = []
        self.line = 0
        # `mark NAME X Y W H [room]`: the rectangle and the digest of what it showed
        self.marks: dict[str, tuple[str, str]] = {}

    def mark(self, args: list[str]) -> str:
        room = len(args) == 6 and args[5] == "room"
        if len(args) != 5 + room or not all(a.lstrip("-").isdigit() for a in args[1:5]):
            raise ExpectationFailed("usage: mark NAME X Y W H [room]")
        rect = " ".join(args[1:])
        self.marks[args[0]] = (rect, self.g.command(f"region {rect}")["digest"])
        return f"mark {args[0]} (region {rect})"

    def update(self) -> None:
        for e in self.g.command("events")["events"]:
            if e["type"] == "talk":
                self.said.append(e["text"])
            elif e["type"] == "print":
                self.printed.append(e["text"])
            elif e["type"] == "warning":
                self.warnings.append([e["text"], self.line, False])
            elif e["type"] == "sound":
                self.sounds.append((e["sound"], e["action"], e["frame"]))
            elif e["type"] == "voice" and e["action"] == "start":
                self.voices.append((e.get("line") or str(e["voice"]), e.get("text") or "", e["frame"]))

    def expect(self, args: list[str]) -> str:
        self.update()
        if args[:1] == ["warned"]:
            want = " ".join(args[1:]).lower()
            hits = [w for w in self.warnings if want in w[0].lower()]
            if not hits:
                raise ExpectationFailed(f"the engine didn't warn {want!r}; warnings: "
                                        f"{[w[0] for w in self.warnings] or 'none'}")
            for w in hits:
                w[2] = True
            return f"warned {want!r}"
        if args[:1] in (["played"], ["ended"], ["stopped"]):
            if len(args) != 2:
                raise ExpectationFailed(f"usage: expect {args[0]} SOUND")
            action = {"played": "start", "ended": "end", "stopped": "stop"}[args[0]]
            num = _sound(self.g, args[1])
            frames = [f for n, a, f in self.sounds if n == num and a == action]
            if not frames:
                heard = ", ".join(f"{self.g.sound_name(n)} {a} (frame {f})" for n, a, f in self.sounds[-6:])
                raise ExpectationFailed(f"{args[1]} was not {args[0]}; sound so far: {heard or 'none'}")
            return f"{args[0]} {args[1]} (frame {frames[-1]})"
        if args[:1] == ["voiced"]:
            want = " ".join(args[1:]).lower()
            hits = [f for _, text, f in self.voices if want in text.lower()]
            if not hits:
                heard = [f"{line} (frame {f})" for line, _, f in self.voices[-5:]]
                raise ExpectationFailed(f"no voice said {want!r}; voices so far: {heard or 'none'}")
            return f"voiced {want!r} (frame {hits[-1]})"
        if args[:1] in (["changed"], ["unchanged"]):
            if len(args) != 2 or args[1] not in self.marks:
                raise ExpectationFailed(f"usage: expect {args[0]} NAME, after `mark NAME X Y W H`; marks: "
                                        f"{', '.join(self.marks) or 'none'}")
            rect, before = self.marks[args[1]]
            changed = self.g.command(f"region {rect}")["digest"] != before
            if changed != (args[0] == "changed"):
                raise ExpectationFailed(f"expected {args[1]} (region {rect}) "
                                        f"{'to change' if args[0] == 'changed' else 'not to change'}")
            return f"{args[0]} {args[1]}"
        return check_expect(self.g, args, self.said, self.printed)

    def unexpected_warnings(self) -> list[str]:
        return [f"line {line}: {text}" for text, line, expected in self.warnings if not expected]


def wait_until(t: Transcript, max_frames: int, args: list[str]) -> str:
    """Run frames until an expectation holds; fail after max_frames."""
    for frames in range(max_frames + 1):
        try:
            return f"{t.expect(args)} after {frames} frame(s)"
        except ExpectationFailed as e:
            last = e
            if frames < max_frames:
                t.g.command("step")
    raise ExpectationFailed(f"still not true after {max_frames} frames: {last}")


def strip_comment(raw: str) -> str:
    """A playtest line without its comment: `#` starts one at the beginning of
    a word, outside quotes (`expect said "Item #3"  # a comment`)."""
    try:
        return shlex.join(shlex.split(raw, comments=True))
    except ValueError as e:  # an unclosed quote: keep the line, so it fails visibly
        raise ExpectationFailed(f"cannot read the line: {e}") from None


def play(d: Driver, script: Path, keep_going: bool = False,
         commands: dict[str, Callable[[list[str]], str]] | None = None) -> int:
    """Replay a playtest script on a running game. `commands` adds commands
    of the caller's: a line starting with one of their words runs it with the
    line's other words, and prints what it returns (it raises
    ExpectationFailed when it fails). Returns 0 if every expectation holds, 1
    on failures, 2 if the engine crashed."""
    failures = 0
    t = Transcript(d.game)
    for n, raw in enumerate(script.read_text().splitlines(), 1):
        try:
            line = strip_comment(raw)
        except ExpectationFailed as e:
            failures += 1
            print(f"{script.name}:{n}: FAIL {raw.strip()}\n    {e}")
            if not keep_going:
                break
            continue
        if not line:
            continue
        t.line = n
        try:
            word = line.split()[0]
            if commands and word in commands:
                print(f"{script.name}:{n}: ok   {word} {commands[word](shlex.split(line)[1:])}")
            elif line.startswith("expect "):
                msg = t.expect(shlex.split(line)[1:])
                print(f"{script.name}:{n}: ok   expect {msg}")
            elif line.startswith("mark "):
                print(f"{script.name}:{n}: ok   {t.mark(shlex.split(line)[1:])}")
            elif line.startswith("wait_until "):
                args = shlex.split(line)[1:]
                if len(args) < 2 or not args[0].isdigit():
                    raise ExpectationFailed("usage: wait_until MAX_FRAMES EXPECTATION")
                msg = wait_until(t, int(args[0]), args[1:])
                print(f"{script.name}:{n}: ok   wait_until {msg}")
            else:
                reply = d.run(line)
                t.update()  # so warnings are tied to the line that caused them
                extra = f" -> {reply['path']}" if "path" in reply else ""
                if line.startswith("wait_idle") and not reply.get("idle"):
                    extra = " (gave up: game never became idle)"
                print(f"{script.name}:{n}: ok   {line}{extra}")
        except ExpectationFailed as e:
            failures += 1
            print(f"{script.name}:{n}: FAIL {line}\n    {e}")
            if not keep_going:
                break
        except EngineFatal as e:
            print(f"{script.name}:{n}: ENGINE CRASH during {line!r}: {e}")
            return 2
        except BridgeError as e:
            failures += 1
            print(f"{script.name}:{n}: ERROR {line}\n    {e}")
            if not keep_going:
                break
    try:
        t.update()
    except BridgeError:
        pass
    unexpected = t.unexpected_warnings()
    if unexpected:
        failures += 1
        print(f"{script.name}: FAIL the engine warned, and no `expect warned` accounts for it:")
        for w in unexpected:
            print(f"    {w}")
    print(f"{'PASS' if not failures else 'FAIL'}: {script} ({failures} failure(s))")
    return 0 if not failures else 1
