# SPDX-License-Identifier: GPL-3.0-or-later
"""The Studio's home: the one folder that holds every project
(maniac.projects), ~/Maniac Machines unless configured.

An agent works in the home. The Studio links into it what the agent needs,
so it is there whatever the agent:

    AGENTS.md   -> server/home/AGENTS.md, the guide to working in the Studio
    maniac      -> server/tools/maniac, the command line

`maniac serve` makes the links, and mends them when the checkout has moved.
Run through the home's link, the command line acts on that home.
"""

from __future__ import annotations

import os
from pathlib import Path

from ..toolchain import ROOT

LINKS = {
    "AGENTS.md": ROOT / "home" / "AGENTS.md",
    "maniac": ROOT / "tools" / "maniac",
}
# Set by tools/maniac when run through a link: the folder the link is in.
LINKED_FROM = "MANIAC_LINKED_FROM"


def default_home() -> Path:
    """$MANIAC_HOME, or ~/Maniac Machines."""
    return Path(os.environ.get("MANIAC_HOME") or Path.home() / "Maniac Machines")


def is_home(folder: Path) -> bool:
    """Whether the Studio linked `folder` as a home."""
    guide = folder / "AGENTS.md"
    return guide.is_symlink() and guide.resolve() == LINKS["AGENTS.md"].resolve()


def command_home(given: Path | None = None) -> Path:
    """The home a command acts on: the one it names, else the one whose link
    ran it, else the default."""
    if given is not None:
        return given
    linked = os.environ.get(LINKED_FROM)
    if linked and is_home(Path(linked)):
        return Path(linked)
    return default_home()


def link(home: Path) -> list[str]:
    """Make the home's links, or mend them. A file of the same name that is
    not a link is left alone: what is wrong is returned, for the user."""
    home.mkdir(parents=True, exist_ok=True)
    problems = []
    for name, target in LINKS.items():
        path = home / name
        if path.is_symlink():
            if Path(os.readlink(path)) == target:
                continue
            path.unlink()
        elif path.exists():
            problems.append(f"{path} is not the Studio's link to {target}: move it away so the Studio can link it")
            continue
        path.symlink_to(target)
    return problems
