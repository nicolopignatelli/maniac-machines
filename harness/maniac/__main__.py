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
from .game import Game, translate
from .playtest import play
from .session import Session, has_game_data, start, stop_current, tail_log
from .symbols import Symbols

SHOT_SCALE = 3


def _upscale(raw: Path, out: Path, scale: int) -> None:
    from PIL import Image

    img = Image.open(raw)
    img.resize((img.width * scale, img.height * scale), Image.Resampling.NEAREST).save(out)


def game(s: Session, b) -> Game:
    return Game(b, Symbols.load(s.game_dir))


def run_command(s: Session, g: Game, line: str, scale: int = SHOT_SCALE) -> dict:
    """Execute one command, adding harness-side conveniences: names instead of
    numbers (see maniac.game) and upscaled screenshots."""
    toks = translate(g, shlex.split(line))
    if toks and toks[0] == "screenshot":
        base = Path(toks[1]).with_suffix("") if len(toks) > 1 else s.next_shot()
        raw = base.parent / f"{base.name}@1x.png"
        reply = g.command(f'screenshot "{raw}"')
        out = base.with_suffix(".png")
        _upscale(raw, out, scale)
        reply["path"] = str(out)
        reply["raw_path"] = str(raw)
        return reply
    return g.command(shlex.join(toks))


def _ref(item: dict) -> str:
    """`18 door "the door"`: number, symbol in the sources, name on screen."""
    out = f"{item['id']:>4}"
    if item.get("symbol"):
        out += f" {item['symbol']}"
    if item.get("name") and item["name"] != item.get("symbol"):
        out += f" \"{item['name']}\""
    return out


def summarize(state: dict, events: list[dict]) -> str:
    """Compact, agent-friendly text view of the game state."""
    lines = []
    room = f"{state['room']} {state['room_name']}" if state.get("room_name") else state["room"]
    f = state["flags"]
    ego = state.get("ego") or {}
    lines.append(
        f"frame {state['frame']}  room {room}  ego #{ego.get('id')} at ({ego.get('x')},{ego.get('y')})"
        f"  idle={f['idle']} userput={f['userput']} cutscene={f['cutscene']} talking={f['talking']}"
    )
    scr = state["screen"]
    lines.append(f"screen {scr['w']}x{scr['h']}, room view starts at y={scr['main_top']} "
                 f"height {scr['main_h']}, scroll_x={scr['scroll_x']}")
    lines.append("objects in room (id symbol \"name\" state screen[x,y,w,h]):")
    for o in state["objects"]:
        flag = (" untouchable" if o["untouchable"] else "") + (" drawn" if o.get("drawn") else "")
        lines.append(f"  {_ref(o):<30} st={o['state']} {o['screen']}{flag}")
    actors = [a for a in state["actors"] if a["in_room"]]
    if actors:
        lines.append("actors in room:")
        for a in actors:
            lines.append(f"  {_ref(a):<30} at ({a['x']},{a['y']}) "
                         f"screen ({a['screen_x']},{a['screen_y']}) moving={a['moving']}")
            d = a.get("drawn")
            if d:
                pose = " ".join(f"{limb}:{img}" for limb, img in d["limbs"])
                lines.append(f"       drawn {d['rect']}: {d['visible']}/{d['written']} px visible, "
                             f"{d['hidden']} behind scenery, {d['outside']} off screen; pose {pose}"
                             f"{' (translucent)' if d['translucent'] else ''}")
            elif a["in_room"]:
                lines.append("       not drawn")
    verbs = [v for v in state["verbs"] if v["mode"] != "hidden"]
    if verbs:
        lines.append("verbs (id symbol \"text\" screen[x,y,w,h]):")
        for v in verbs:
            text = f"\"{v['name']}\"" if v["name"] else "(image)"
            flags = (" dimmed" if v["mode"] == "dimmed" else "") + (" highlighted" if v.get("highlighted") else "")
            lines.append(f"  {v['id']:>4} {v.get('symbol') or '-'} {text} {v['rect']}{flags}")
    text = state.get("text")
    if text and text["pixels"]:
        lines.append(f"text on screen: {text['rect']} in colours {text['colors']}")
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
            elif e["type"] == "warning":
                lines.append(f"  [{e['frame']}] ENGINE WARNING: {e['text']}")
            else:
                lines.append(f"  {json.dumps(e)}")
    return "\n".join(lines)


# -- CLI --------------------------------------------------------------------------
def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="maniac", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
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
            print(json.dumps({"ok": True, "out_dir": str(r.out_dir), "steps": r.steps, "warnings": r.warnings}))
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
                g = game(s, b)
                for line in a.commands:
                    try:
                        print(json.dumps(run_command(s, g, line, a.scale)))
                    except BridgeError as e:
                        print(json.dumps({"ok": False, "command": line, "error": str(e)}))
                        rc = 1
                        if isinstance(e, EngineFatal):
                            return 2
            return rc
        if a.cmd == "look":
            with s.bridge() as b:
                g = game(s, b)
                shot = run_command(s, g, "screenshot")
                st = g.state()
                ev = b.events()
            print(summarize(st, ev))
            print(f"screenshot: {shot['path']}")
            return 0
        if a.cmd == "play":
            with s.bridge() as b:
                g = game(s, b)
                return play(g, a.script, lambda line: run_command(s, g, line), a.keep_going)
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
