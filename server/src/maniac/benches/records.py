# SPDX-License-Identifier: GPL-3.0-or-later
"""Where a project's benches are, where their captures go, and what a capture
record holds. Nothing here runs the engine: the Studio's files read records
with it.

A bench is a folder under the project's benches/ holding a SCRIPT: its path
there is its name (`interface`, `characters/massimo`), and its first part
its aspect. Its captures go to build/benches/NAME/ in the project:
captures.json (RECORD) and the files it names.
"""

from __future__ import annotations

import functools
import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

from ..toolchain import SRC

__all__ = ["BENCHES", "BUILD", "SCRIPT", "RECORD", "Bench", "benches", "inputs", "sdk_digest", "read_record",
           "outdated"]

BENCHES = "benches"             # a project's benches, in this folder
BUILD = Path("build") / "benches"   # their builds and captures, in the project
SCRIPT = "script.txt"           # a bench's script: what to do, and what to capture
RECORD = "captures.json"        # what a bench's last run captured
# What makes the SDK a bench is built with: a bench built on another is outdated.
SDK_PARTS = [SRC / "maniac" / "sdk", SRC / "maniac" / "engine" / "build" / "lib",
             SRC / "maniac" / "engine" / "resources"]


@dataclass(frozen=True)
class Bench:
    """A bench of `project`: its `name` (its path under benches/), its `aspect`
    (the name's first part) and its `subject` (the rest, if any)."""
    project: Path
    name: str

    @property
    def aspect(self) -> str:
        """The aspect it shows: its name's first part."""
        return self.name.split("/")[0]

    @property
    def subject(self) -> str | None:
        """What of the aspect it shows, after the aspect in its name, if anything."""
        return self.name.partition("/")[2] or None

    @property
    def folder(self) -> Path:
        """Its sources."""
        return self.project / BENCHES / self.name

    @property
    def out(self) -> Path:
        """Where it is built and its captures go."""
        return self.project / BUILD / self.name


def benches(project: Path) -> list[Bench]:
    """The benches of the project in `project`: the folders under benches/
    holding a script.txt, by name."""
    root = Path(project) / BENCHES
    if not root.is_dir():
        return []
    return sorted((Bench(Path(project), str(p.parent.relative_to(root)))
                   for p in root.rglob(SCRIPT) if "__pycache__" not in p.parts), key=lambda b: b.name)


def _digest(paths: list[Path], root: Path) -> dict[str, str]:
    return {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}


def inputs(bench: Bench) -> dict[str, str]:
    """The files a bench is made of, by their path in its folder, each with
    its content's SHA-256."""
    files = sorted(p for p in bench.folder.rglob("*") if p.is_file() and "__pycache__" not in p.parts
                   and p.suffix != ".pyc")
    return _digest(files, bench.folder)


@functools.cache
def sdk_digest() -> str:
    """One SHA-256 over the SDK a bench is built with: the SDK's blocks, the
    interface's ScummC and the engine's resource tools (worked out once per
    process: the code a process runs doesn't change under it)."""
    h = hashlib.sha256()
    for part in SDK_PARTS:
        for p in sorted(p for p in part.rglob("*") if p.is_file() and "__pycache__" not in p.parts
                        and p.suffix != ".pyc"):
            h.update(str(p.relative_to(SRC)).encode() + b"\0" + p.read_bytes())
    return h.hexdigest()


def read_record(bench: Bench) -> dict | None:
    """A bench's captures record (RECORD), or None before its first run."""
    path = bench.out / RECORD
    return json.loads(path.read_text()) if path.is_file() else None


def outdated(bench: Bench, record: dict) -> bool:
    """Whether the bench's files, or the SDK, changed since `record` was taken."""
    return record.get("inputs") != inputs(bench) or record.get("sdk") != sdk_digest()
