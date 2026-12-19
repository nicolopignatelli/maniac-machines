# SPDX-License-Identifier: GPL-3.0-or-later
"""`maniac look`: a compact, agent-readable view of a game's state and of what
is drawn, from the bridge's (labelled) state and event log."""

from __future__ import annotations

import json


def _ref(item: dict) -> str:
    """`18 door "the door"`: number, symbol in the sources, name on screen."""
    out = f"{item['id']:>4}"
    if item.get("symbol"):
        out += f" {item['symbol']}"
    if item.get("name") and item["name"] != item.get("symbol"):
        out += f" \"{item['name']}\""
    return out


def _event(e: dict) -> str:
    if e["type"] == "talk":
        who = e["actor_name"] or f"actor {e['actor']}"
        voice = f"  (voice {e.get('line') or e['voice']})" if "voice" in e else ""
        return f"  [{e['frame']}] {who}: {e['text']}{voice}"
    if e["type"] == "voice":
        return f"  [{e['frame']}] voice {e.get('line') or e['voice']} {e['action']}"
    if e["type"] == "print":
        return f"  [{e['frame']}] (printed on screen) {e['text']}"
    if e["type"] == "room":
        return f"  [{e['frame']}] entered room {e['room']}"
    if e["type"] == "warning":
        return f"  [{e['frame']}] ENGINE WARNING: {e['text']}"
    if e["type"] == "transition":
        return f"  [{e['frame']}] screen effect ({e['phase']}): {e['name']}, {e['steps']} steps"
    return f"  {json.dumps(e)}"


def summarize(state: dict, events: list[dict]) -> str:
    lines = []
    room = f"{state['room']} {state['room_name']}" if state.get("room_name") else state["room"]
    f = state["flags"]
    ego = state.get("ego") or {}
    lines.append(
        f"frame {state['frame']}  room {room}  ego #{ego.get('id')} at ({ego.get('x')},{ego.get('y')})"
        f"  idle={f['idle']} userput={f['userput']} "
        f"cutscene={f['cutscene']} talking={f['talking']}"
    )
    scr = state["screen"]
    lines.append(f"screen {scr['w']}x{scr['h']}, room view starts at y={scr['main_top']} "
                 f"height {scr['main_h']}, scroll_x={scr['scroll_x']}")
    if scr["room_w"] > scr["w"]:
        cam = state["camera"]
        follows = f" actor #{cam['follows']}" if cam["mode"] == "follow" else ""
        lines.append(f"room {scr['room_w']} wide, scrolls: camera at x={cam['x']} ({cam['min_x']}-{cam['max_x']}), "
                     f"{cam['mode']}{follows}{', moving' if cam['moving'] else ''}")
    lines.append("objects in room (id symbol \"name\" state screen[x,y,w,h]):")
    for o in state["objects"]:
        flag = (" untouchable" if o["untouchable"] else "") + (" drawn" if o.get("drawn") else "") \
            + ("" if o["on_screen"] else " OFF SCREEN")
        lines.append(f"  {_ref(o):<30} st={o['state']} {o['screen']}{flag}")
    actors = [a for a in state["actors"] if a["in_room"]]
    if actors:
        lines.append("actors in room:")
        for a in actors:
            lines.append(f"  {_ref(a):<30} at ({a['x']},{a['y']}) "
                         f"screen ({a['screen_x']},{a['screen_y']}) moving={a['moving']} anim={a['anim']}"
                         + (f" scale={a['scale'][0]}" if a["scale"][0] != 255 else "")
                         + ("" if a["on_screen"] else " OFF SCREEN"))
            d = a.get("drawn")
            if d:
                pose = " ".join(f"{limb}:{img}" for limb, img in d["limbs"])
                lines.append(f"       drawn {d['rect']}: {d['visible']}/{d['written']} px visible, "
                             f"{d['hidden']} behind scenery, {d['outside']} off screen; pose {pose}"
                             f"{' (translucent)' if d['translucent'] else ''}")
            else:
                lines.append("       not drawn")
    verbs = [v for v in state["verbs"] if v["mode"] != "hidden"]
    if verbs:
        lines.append("verbs (id symbol \"text\" screen[x,y,w,h]):")
        for v in verbs:
            text = f"\"{v['name']}\"" if v["name"] else "(image)"
            flags = (" dimmed" if v["mode"] == "dimmed" else "") + (" pointed" if v.get("pointed") else "") \
                + (" highlighted" if v.get("highlighted") else "")
            lines.append(f"  {v['id']:>4} {v.get('symbol') or '-'} {text} {v['rect']}{flags}")
    text = state.get("text")
    if text and text["pixels"]:
        lines.append(f"text on screen: {text['rect']} in colours {text['colors']}")
    voice = state.get("voice")
    if voice:
        who = voice.get("actor_symbol") or f"actor {voice['actor']}"
        lines.append(f"voice: {voice.get('line') or voice['voice']} ({voice.get('source') or 'unknown'}) "
                     f"said by {who}, frame {voice['frames']} of it")
    cycles = state.get("cycles") or []
    if cycles:
        lines.append("colour cycles: " + ", ".join(
            f"{c.get('symbol') or c['number']} {c['colors'][0]}-{c['colors'][1]} "
            + (f"every {c['delay']} ticks{' backward' if c['backward'] else ''}" if c["running"] else "stopped")
            + f", {c['steps']} steps" for c in cycles))
    inv = [i for i in state["inventory"] if i["ego"]]
    lines.append("inventory: " + (", ".join(f"{i['id']}:{i['name']}" for i in inv) or "(empty)"))
    if events:
        lines.append("events since last check:")
        lines.extend(_event(e) for e in events)
    return "\n".join(lines)
