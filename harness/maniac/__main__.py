# SPDX-License-Identifier: GPL-3.0-or-later
"""maniac: command-line harness for agents building SCUMM games.

  maniac build GAME_DIR [-o OUT]                  compile a game's sources to SCUMM data
  maniac start GAME_DIR [--window] [--realtime]   launch a game session (builds sources first)
  maniac do CMD [CMD ...]                         send bridge commands (one per arg)
  maniac look                                     screenshot + compact state summary
  maniac play SCRIPT [--keep-going]               run a playtest script
  maniac log [-n N]                               tail the engine log
  maniac stop                                     end the session

Bridge commands are documented in docs/bridge-protocol.md (or: maniac do help).
"""

from __future__ import annotations

import argparse
import json
import shlex
import sys
from pathlib import Path

from .bridge import BridgeError, EngineFatal
from .build import BuildError, build
from .session import Session, has_game_data, start, stop_current, tail_log

SHOT_SCALE = 3


def _upscale(raw: Path, out: Path, scale: int) -> None:
    from PIL import Image

    img = Image.open(raw)
    img.resize((img.width * scale, img.height * scale), Image.Resampling.NEAREST).save(out)


def resolve_object(b, ref: str) -> int:
    """Map an object id or name ("door", "the door") to an id in the current room."""
    if ref.lstrip("-").isdigit():
        return int(ref)
    objs = b.state()["objects"]

    def norm(n: str) -> str:
        n = n.lower().strip()
        return n[4:] if n.startswith("the ") else n

    want = norm(ref)
    for test in (lambda n: n == want, lambda n: want in n):
        hits = [o for o in objs if o["name"] and test(norm(o["name"]))]
        if len(hits) == 1:
            return hits[0]["id"]
        if len(hits) > 1:
            names = ", ".join(f"{o['id']}:{o['name']}" for o in hits)
            raise BridgeError(f"object name {ref!r} is ambiguous: {names}")
    names = ", ".join(f"{o['id']}:{o['name']}" for o in objs) or "(none)"
    raise BridgeError(f"no object named {ref!r} in this room; objects: {names}")


def run_command(s: Session, b, line: str, scale: int = SHOT_SCALE) -> dict:
    """Execute one command, adding harness-side conveniences."""
    toks = shlex.split(line)
    if len(toks) >= 2 and toks[0] == "click_object":
        # Accept names: click_object "the door"
        toks = [toks[0], str(resolve_object(b, " ".join(toks[1:])))]
        return b.command(" ".join(toks))
    if toks and toks[0] == "screenshot":
        base = Path(toks[1]).with_suffix("") if len(toks) > 1 else s.next_shot()
        raw = base.parent / f"{base.name}@1x.png"
        reply = b.command(f'screenshot "{raw}"')
        out = base.with_suffix(".png")
        _upscale(raw, out, scale)
        reply["path"] = str(out)
        reply["raw_path"] = str(raw)
        return reply
    return b.command(line)


def summarize(state: dict, events: list[dict]) -> str:
    """Compact, agent-friendly text view of the game state."""
    lines = []
    f = state["flags"]
    ego = state.get("ego") or {}
    lines.append(
        f"frame {state['frame']}  room {state['room']}  ego #{ego.get('id')} at ({ego.get('x')},{ego.get('y')})"
        f"  idle={f['idle']} userput={f['userput']} cutscene={f['cutscene']} talking={f['talking']}"
    )
    scr = state["screen"]
    lines.append(f"screen {scr['w']}x{scr['h']}, room view starts at y={scr['main_top']} height {scr['main_h']}, scroll_x={scr['scroll_x']}")
    lines.append("objects in room (id name state screen[x,y,w,h]):")
    for o in state["objects"]:
        flag = " untouchable" if o["untouchable"] else ""
        lines.append(f"  {o['id']:>4} {o['name'] or '-':<24} st={o['state']} {o['screen']}{flag}")
    actors = [a for a in state["actors"] if a["in_room"]]
    if actors:
        lines.append("actors in room:")
        for a in actors:
            lines.append(f"  {a['id']:>4} {a['name'] or '-':<24} at ({a['x']},{a['y']}) screen ({a['screen_x']},{a['screen_y']}) moving={a['moving']}")
    verbs = [v for v in state["verbs"] if v["mode"] != "hidden"]
    if verbs:
        lines.append("verbs: " + ", ".join(f"{v['id']}:{v['name'] or '(img)'}{'' if v['mode'] == 'visible' else '[dim]'}" for v in verbs))
    inv = [i for i in state["inventory"] if i["ego"]]
    lines.append("inventory: " + (", ".join(f"{i['id']}:{i['name']}" for i in inv) or "(empty)"))
    if events:
        lines.append("events since last check:")
        for e in events:
            if e["type"] == "talk":
                who = e["actor_name"] or f"actor {e['actor']}"
                lines.append(f"  [{e['frame']}] {who}: {e['text']}")
            elif e["type"] == "print":
                lines.append(f"  [{e['frame']}] (printed on screen) {e['text']}")
            elif e["type"] == "room":
                lines.append(f"  [{e['frame']}] entered room {e['room']}")
            else:
                lines.append(f"  {json.dumps(e)}")
    return "\n".join(lines)


# -- playtest scripts -----------------------------------------------------------
class ExpectationFailed(Exception):
    pass


def check_expect(b, args: list[str], said: list[str], printed: list[str]) -> str:
    kind = args[0] if args else ""
    if kind == "room":
        got = b.state()["room"]
        if got != int(args[1]):
            raise ExpectationFailed(f"expected room {args[1]}, in room {got}")
        return f"room {got}"
    if kind in ("var", "bitvar"):
        got = b.command(f"{kind} {args[1]}")["value"]
        if got != int(args[2]):
            raise ExpectationFailed(f"expected {kind} {args[1]} == {args[2]}, got {got}")
        return f"{kind} {args[1]} == {got}"
    if kind in ("has", "lacks"):
        inv = [i for i in b.state()["inventory"] if i["ego"]]
        want = " ".join(args[1:])
        found = any(str(i["id"]) == want or i["name"].lower() == want.lower() for i in inv)
        if found != (kind == "has"):
            names = ", ".join(i["name"] for i in inv) or "(empty)"
            raise ExpectationFailed(f"expected inventory to {'contain' if kind == 'has' else 'not contain'} {want!r}; inventory: {names}")
        return f"{kind} {want}"
    if kind == "said":
        want = " ".join(args[1:]).lower()
        if not any(want in t.lower() for t in said):
            raise ExpectationFailed(f"nobody said {want!r}; dialogue so far: {said[-5:]}")
        return f"said {want!r}"
    if kind == "printed":
        want = " ".join(args[1:]).lower()
        if not any(want in t.lower() for t in printed):
            raise ExpectationFailed(f"{want!r} was not printed; printed so far: {printed[-5:]}")
        return f"printed {want!r}"
    if kind == "state":
        obj = resolve_object(b, " ".join(args[1:-1]))
        got = next((o["state"] for o in b.state()["objects"] if o["id"] == obj), None)
        if got != int(args[-1]):
            raise ExpectationFailed(f"expected object {obj} in state {args[-1]}, got {got}")
        return f"state {obj} == {got}"
    if kind == "idle":
        if not b.state()["flags"]["idle"]:
            raise ExpectationFailed("expected the game to be idle (player in control)")
        return "idle"
    if kind == "actor":
        # expect actor NAME|ID FIELD VALUE   (FIELD is any key of the bridge's actor state)
        if len(args) < 4:
            raise ExpectationFailed("usage: expect actor NAME|ID FIELD VALUE")
        who, field, want = " ".join(args[1:-2]), args[-2], args[-1]
        actors = b.state()["actors"]
        actor = next((a for a in actors
                      if str(a["id"]) == who or (a["name"] or "").lower() == who.lower()), None)
        if actor is None:
            names = ", ".join(f"{a['id']}:{a['name']}" for a in actors) or "(none)"
            raise ExpectationFailed(f"no actor {who!r}; actors: {names}")
        if field not in actor:
            raise ExpectationFailed(f"actors have no field {field!r}; fields: {', '.join(actor)}")
        got = json.dumps(actor[field]).strip('"')  # true/false like the protocol, not True/False
        if got.lower() != want.lower():
            raise ExpectationFailed(f"expected actor {who} {field} == {want}, got {got}")
        return f"actor {who} {field} == {got}"
    raise ExpectationFailed(f"unknown expectation {' '.join(args)!r} (room, var, bitvar, has, lacks, said, printed, state, actor, idle)")


def play(s: Session, script: Path, keep_going: bool) -> int:
    failures = 0
    said: list[str] = []
    printed: list[str] = []
    with s.bridge() as b:
        for n, raw in enumerate(script.read_text().splitlines(), 1):
            line = raw.split(" #", 1)[0].strip()
            if not line or line.startswith("#"):
                continue
            try:
                if line.startswith("expect "):
                    for e in b.command("events")["events"]:
                        if e["type"] == "talk":
                            said.append(e["text"])
                        elif e["type"] == "print":
                            printed.append(e["text"])
                    msg = check_expect(b, shlex.split(line)[1:], said, printed)
                    print(f"{script.name}:{n}: ok   expect {msg}")
                else:
                    reply = run_command(s, b, line)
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
    print(f"{'PASS' if not failures else 'FAIL'}: {script} ({failures} failure(s))")
    return 0 if not failures else 1


# -- CLI --------------------------------------------------------------------------
def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="maniac", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    sp = sub.add_parser("build", help="compile a game directory (.scc, .scost, assets.py)")
    sp.add_argument("game_dir", type=Path)
    sp.add_argument("-o", "--out", type=Path, help="output dir (default: build/games/NAME)")

    sp = sub.add_parser("start", help="launch a game session")
    sp.add_argument("game_dir", type=Path, help="compiled game data, or a source dir to build first")
    sp.add_argument("--window", action="store_true", help="show a window instead of running headless")
    sp.add_argument("--realtime", action="store_true", help="run freely instead of waiting for `step` commands")
    sp.add_argument("--gameid", help="override game id detection")

    sp = sub.add_parser("do", help="send bridge commands")
    sp.add_argument("commands", nargs="+")
    sp.add_argument("--scale", type=int, default=SHOT_SCALE)

    sub.add_parser("look", help="screenshot plus a compact state summary")

    sp = sub.add_parser("play", help="run a playtest script")
    sp.add_argument("script", type=Path)
    sp.add_argument("--keep-going", action="store_true")

    sp = sub.add_parser("log", help="tail the engine log")
    sp.add_argument("-n", type=int, default=40)

    sub.add_parser("stop", help="end the session")

    a = p.parse_args(argv)
    try:
        if a.cmd == "build":
            r = build(a.game_dir, a.out)
            print(json.dumps({"ok": True, "out_dir": str(r.out_dir), "steps": r.steps}))
            return 0
        if a.cmd == "start":
            game_dir = a.game_dir
            # Compiled game data runs as is; a directory of sources is built first.
            if not has_game_data(game_dir) and any(game_dir.glob("*.scc")):
                game_dir = build(game_dir).out_dir
            s = start(game_dir, headless=not a.window, realtime=a.realtime, gameid=a.gameid)
            with s.bridge() as b:
                print(json.dumps({"ok": True, "run_dir": s.run_dir, "pid": s.pid, **(b.hello or {})}))
            return 0
        if a.cmd == "stop":
            stop_current()
            return 0
        s = Session.load()
        if a.cmd == "log":
            print(tail_log(s, a.n))
            return 0
        if a.cmd == "do":
            rc = 0
            with s.bridge() as b:
                for line in a.commands:
                    try:
                        print(json.dumps(run_command(s, b, line, a.scale)))
                    except BridgeError as e:
                        print(json.dumps({"ok": False, "command": line, "error": str(e)}))
                        rc = 1
                        if isinstance(e, EngineFatal):
                            return 2
            return rc
        if a.cmd == "look":
            with s.bridge() as b:
                shot = run_command(s, b, "screenshot")
                st = b.state()
                ev = b.events()
            print(summarize(st, ev))
            print(f"screenshot: {shot['path']}")
            return 0
        if a.cmd == "play":
            return play(s, a.script, a.keep_going)
    except BuildError as e:
        print(f"build error: {e}", file=sys.stderr)
        return 1
    except EngineFatal as e:
        print(f"engine crashed: {e}", file=sys.stderr)
        return 2
    except BridgeError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
