# SPDX-License-Identifier: GPL-3.0-or-later
"""The Studio's home: the one folder that holds every project
(maniac.projects), ~/Maniac Machines unless configured.

An agent works in the home. The Studio links into it what the agent needs,
so it is there whatever the agent:

    AGENTS.md          -> server/home/AGENTS.md, the guide to working in the Studio
    maniac             -> server/tools/maniac, the command line
    schemas            -> server/home/schemas, what each file of a project holds
    .agents/skills/S   -> server/home/skills/S, each skill, where agents look for
                          skills by the Agent Skills standard

Each skill is linked on its own, so the folder can hold the user's own too.
An agent that looks for skills elsewhere gets its folder linked to
.agents/skills when the user asks for it (`maniac skills AGENT`: AGENTS).

`maniac serve` makes the links, and mends them when the checkout has moved.
Run through the home's link, the command line acts on that home.
"""

from __future__ import annotations

import os
from pathlib import Path

from ..toolchain import ROOT

GUIDE = ROOT / "home" / "AGENTS.md"
SKILLS = ROOT / "home" / "skills"
SKILL_FOLDER = ".agents/skills"   # where agents look for a project's skills, by the Agent Skills standard
# Agents that look for skills elsewhere, and where.
AGENTS = {"claude": ".claude/skills"}
# Set by tools/maniac when run through a link: the folder the link is in.
LINKED_FROM = "MANIAC_LINKED_FROM"


def default_home() -> Path:
    """$MANIAC_HOME, or ~/Maniac Machines."""
    return Path(os.environ.get("MANIAC_HOME") or Path.home() / "Maniac Machines")


def is_home(folder: Path) -> bool:
    """Whether the Studio linked `folder` as a home."""
    guide = folder / "AGENTS.md"
    return guide.is_symlink() and guide.resolve() == GUIDE.resolve()


def command_home(given: Path | None = None) -> Path:
    """The home a command acts on: the one it names, else the one whose link
    ran it, else the default."""
    if given is not None:
        return given
    linked = os.environ.get(LINKED_FROM)
    if linked and is_home(Path(linked)):
        return Path(linked)
    return default_home()


def links() -> dict[str, Path]:
    """The home's links, by their path in the home, to what they link to."""
    found = {"AGENTS.md": GUIDE, "maniac": ROOT / "tools" / "maniac", "schemas": ROOT / "home" / "schemas"}
    for skill in sorted(p for p in SKILLS.iterdir() if (p / "SKILL.md").is_file()):
        found[f"{SKILL_FOLDER}/{skill.name}"] = skill
    return found


def link(home: Path) -> list[str]:
    """Make the home's links, or mend them, and drop links to skills the
    Studio no longer has. A file of the same name that is not a link is left
    alone: what is wrong is returned, for the user."""
    home.mkdir(parents=True, exist_ok=True)
    wanted = links()
    problems = []
    for name, target in wanted.items():
        path = home / name
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.is_symlink():
            if Path(os.readlink(path)) == target:
                continue
            path.unlink()
        elif path.exists():
            problems.append(f"{path} is not the Studio's link to {target}: move it away so the Studio can link it")
            continue
        path.symlink_to(target)
    for path in (home / SKILL_FOLDER).iterdir():
        retired = f"{SKILL_FOLDER}/{path.name}" not in wanted
        if path.is_symlink() and Path(os.readlink(path)).parent == SKILLS and retired:
            path.unlink()
    return problems


def link_skills_for(home: Path, agent: str) -> tuple[str, list[str]]:
    """Make the home's links, then link the folder where `agent` looks for
    skills to the home's .agents/skills, so it finds the Studio's skills (and
    the user's own there). The link, relative to the home, and what is wrong
    with the home's other links (see link)."""
    problems = link(home)
    folder = home / AGENTS[agent]
    target = Path(os.path.relpath(home / SKILL_FOLDER, folder.parent))
    if folder.is_symlink() and Path(os.readlink(folder)) == target:
        return AGENTS[agent], problems
    folder.parent.mkdir(parents=True, exist_ok=True)
    folder.symlink_to(target)
    return AGENTS[agent], problems
