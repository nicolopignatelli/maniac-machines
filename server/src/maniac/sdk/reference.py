# SPDX-License-Identifier: GPL-3.0-or-later
"""The reference of what a game's code may use, made from that code itself:
`maniac sdk` prints it. It is the Python a game's assets and blocks import
(MODULES: their docstrings and signatures) and the ScummC headers its
scripts include (HEADERS: the interface every game runs on). Nothing here is
written twice: change a docstring or a header, and the reference follows.
"""

from __future__ import annotations

import difflib
import importlib
import inspect
import textwrap
from types import ModuleType

from ..engine.build.pipeline import LIB

__all__ = ["MODULES", "HEADERS", "blocks", "index", "describe", "NotInReference"]

# The Python a game's code may import, by short name, in the order printed.
MODULES = {
    "names": "maniac.sdk.names",
    "verbs": "maniac.sdk.verbs",
    "default": "maniac.sdk.default",
    "cursor": "maniac.sdk.cursor",
    "interface": "maniac.engine.build.interface",
    "settings": "maniac.engine.build.settings",
    "lines": "maniac.engine.build.lines",
    "assets": "maniac.engine.resources.assets",
    "charset": "maniac.engine.resources.charset",
    "text": "maniac.engine.resources.text",
    "sound": "maniac.engine.resources.sound",
    "music": "maniac.engine.resources.music",
    "lipsync": "maniac.engine.resources.lipsync",
}

# The ScummC headers a game's scripts include: the interface's machinery
# (room Lib, the presentation's room Ui, the hooks) and the default
# presentation.
HEADERS = {
    "maniac.sch": LIB / "maniac.sch",
    "default.sch": LIB / "default.sch",
}


class NotInReference(LookupError):
    """No block, module or header is called what was asked for (`message`
    names the closest)."""


def _module(short: str) -> ModuleType:
    return importlib.import_module(MODULES[short])


def blocks(module: ModuleType) -> dict[str, object]:
    """The public blocks of `module`, by name: those in its __all__, or else
    the functions and classes it defines whose names don't start with _."""
    names = getattr(module, "__all__", None)
    if names is None:
        names = [n for n, o in vars(module).items() if not n.startswith("_")
                 and (inspect.isfunction(o) or inspect.isclass(o))
                 and getattr(o, "__module__", None) == module.__name__]
    return {n: getattr(module, n) for n in names if inspect.isfunction(getattr(module, n, None))
            or inspect.isclass(getattr(module, n, None))}


def _first(doc: str | None) -> str:
    """A docstring's first sentence, on one line: up to the first full stop
    (or ! ? or a colon) outside parentheses that ends a word."""
    para = (doc or "").strip().split("\n\n")[0].replace("\n", " ")
    depth = 0
    for i, c in enumerate(para):
        depth += (c == "(") - (c == ")")
        if c in ".!?:" and depth <= 0 and (i + 1 == len(para) or para[i + 1] == " "):
            return para[:i] + "."
    return para


def _signature(name: str, obj: object) -> str:
    try:
        return f"{name}{inspect.signature(obj)}"   # type: ignore[arg-type]
    except (TypeError, ValueError):
        return name


def _wrap(text: str, indent: str = "", more: str | None = None) -> str:
    return textwrap.fill(text, 100, initial_indent=indent, subsequent_indent=indent if more is None else more)


def index() -> str:
    """What the reference holds: each module with its public blocks, one line
    each, then the ScummC headers."""
    out = ["What a game's code may use. `maniac sdk NAME` prints one module, block or header in full.", ""]
    for short, full in MODULES.items():
        m = _module(short)
        out += [f"{short}  ({full})", _wrap(_first(m.__doc__), "    ")]
        for name, obj in blocks(m).items():
            out.append(_wrap(f"{name}: {_first(inspect.getdoc(obj))}", "    - ", "      "))
        out.append("")
    out.append("ScummC headers (#include them in game.sch, or see what they declare):")
    for name, path in HEADERS.items():
        comment = []
        for ln in path.read_text().splitlines()[1:]:
            if not ln.startswith("//") or ln.strip() == "//":
                break
            comment.append(ln[2:].strip())
        out.append(_wrap(f"{name}: {_first(' '.join(comment))}", "    - ", "      "))
    return "\n".join(out) + "\n"


def _describe_block(name: str, obj: object) -> str:
    out = [_signature(name, obj), "", textwrap.indent(inspect.getdoc(obj) or "(no docstring)", "    ")]
    if inspect.isclass(obj):
        for mname, member in vars(obj).items():
            if mname.startswith("_") or not (inspect.isfunction(member) or isinstance(member, property)):
                continue
            target = member.fget if isinstance(member, property) else member
            out += ["", f"  .{_signature(mname, target)}",
                    textwrap.indent(inspect.getdoc(target) or "(no docstring)", "      ")]
    return "\n".join(out) + "\n"


def describe(name: str) -> str:
    """One module (by short or full name), block (`module.Block` or a block
    name found in only one module) or header, in full. Raises NotInReference
    for an unknown `name`."""
    if name in HEADERS:
        return HEADERS[name].read_text()
    short = next((s for s, full in MODULES.items() if name in (s, full)), None)
    if short is not None:
        m = _module(short)
        out = [f"{short}  ({MODULES[short]})", "", inspect.getdoc(m) or ""]
        for bname, obj in blocks(m).items():
            out += ["", _describe_block(bname, obj).rstrip()]
        return "\n".join(out) + "\n"
    if "." in name:
        mod, _, bname = name.rpartition(".")
        short = next((s for s, full in MODULES.items() if mod in (s, full)), None)
        if short is not None and bname in blocks(_module(short)):
            return _describe_block(bname, blocks(_module(short))[bname])
    found = [(s, blocks(_module(s))[name]) for s in MODULES if name in blocks(_module(s))]
    if len(found) == 1:
        return _describe_block(name, found[0][1])
    if len(found) > 1:
        raise NotInReference(f"{name} is in {', '.join(s for s, _ in found)}: say which, as MODULE.{name}")
    known = sorted({*MODULES, *HEADERS, *(b for s in MODULES for b in blocks(_module(s)))})
    lower = {k.lower(): k for k in known}
    close = [lower[k] for k in difflib.get_close_matches(name.lower(), lower, n=4, cutoff=0.6)]
    close += [k for k in known if name.lower() in k.lower() and k not in close][:4 - len(close)]
    raise NotInReference(f"nothing called {name!r} in the reference" + (f"; did you mean {', '.join(close)}?"
                                                                          if close else ""))
