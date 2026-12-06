# SPDX-License-Identifier: GPL-3.0-or-later
"""The bridge's command table (engine/agent_bridge/agent_bridge_commands.h),
read the way the bridge's `help` reports it, for tests that don't run the
engine."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TABLE = ROOT / "engine" / "agent_bridge" / "agent_bridge_commands.h"
_ENTRY = re.compile(r'^BRIDGE_COMMAND\((\w+),\s*(\w+),\s*"([^"]*)",\s*"([^"]*)",\s*"((?:[^"\\]|\\.)*)"\)\s*$', re.M)


def _arg(word: str) -> dict:
    optional = word.startswith("[") and word.endswith("]")
    word = word.strip("[]")
    if ":" not in word:
        return {"name": word, "kind": "flag", "optional": True}
    name, kind = word.split(":", 1)
    arg = {"name": name, "kind": "choice" if "|" in kind else kind, "optional": optional}
    if "|" in kind:
        arg["values"] = kind.split("|")
    return arg


def commands() -> list[dict]:
    """Every command as `help` describes it: name, args, reply, about."""
    return [{"name": m[0], "args": [_arg(w) for w in m[2].split()], "reply": m[3].split(), "about": m[4]}
            for m in _ENTRY.findall(TABLE.read_text())]


def usage(cmd: dict) -> str:
    """How the documentation writes a command: `click_object ID [right]`."""
    parts = [cmd["name"]]
    for a in cmd["args"]:
        word = "|".join(a["values"]) if a["kind"] == "choice" else a["name"]
        parts.append(f"[{word}]" if a["optional"] else word)
    return " ".join(parts)
