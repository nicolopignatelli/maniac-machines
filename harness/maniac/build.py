# SPDX-License-Identifier: GPL-3.0-or-later
"""Build a game directory into SCUMM v6 data files with the vendored ScummC.

A game directory holds:
  *.scc        scripts and room definitions (one room object file each)
  *.sch        headers shared between .scc files (optional)
  *.scost      costume definitions (optional)
  assets.py    draws generated images/boxes into the output dir (optional)
  any hand-made images, box files or sounds the scripts refer to
  (copied into the output dir, keeping subdirectories)

`build()` runs, in order: assets.py, char (for every "NAME.char" the scripts
mention that assets.py did not make), cost (for every .scost), scc (for every
.scc) and sld, which also writes symbols.json: the number of every name in
the scripts (see maniac.symbols). Everything lands in the output directory, which `maniac start` can
then run.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

from .session import ROOT, TOOLCHAIN
from .symbols import FILE as SYMBOLS_FILE

BIN = TOOLCHAIN / "bin"
INCLUDE = TOOLCHAIN / "share" / "scummc" / "include"
ASSET_SUFFIXES = {".bmp", ".gif", ".box", ".voc", ".mid", ".char", ".cost"}


class BuildError(Exception):
    def __init__(self, step: str, cmd: list[str], output: str):
        super().__init__(f"{step} failed")
        self.step, self.cmd, self.output = step, cmd, output

    def __str__(self) -> str:
        return f"{self.step} failed:\n  $ {' '.join(self.cmd)}\n{self.output.rstrip()}"


@dataclass
class BuildResult:
    game_dir: Path
    out_dir: Path
    steps: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def data_file(self) -> Path:
        return self.out_dir / "scummc6.000"


def default_out_dir(game_dir: Path) -> Path:
    return ROOT / "build" / "games" / game_dir.resolve().name


def _run(step: str, cmd: list[str], cwd: Path, env: dict | None = None) -> str:
    proc = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True)
    out = proc.stdout + proc.stderr
    if proc.returncode != 0:
        raise BuildError(step, cmd, out)
    return out


def _find(name: str, dirs: list[Path]) -> Path | None:
    for d in dirs:
        if (d / name).is_file():
            return d / name
    return None


def charset_command(name: str, dirs: list[Path]) -> list[str]:
    """Compile NAME.bmp, a bitmap font in ScummC's layout, into dirs[0]/NAME.char."""
    bmp = _find(f"{name}.bmp", dirs)
    if bmp is None:
        raise BuildError("char", [], (
            f'"{name}.char" is used but nothing makes it. Render it from a TrueType font in '
            f'assets.py with maniac.assets.make_charset(OUT / "{name}.char", ...), or add '
            f"{name}.bmp (a bitmap font) to the game."))
    return [str(BIN / "char"), "-ochar", str(dirs[0] / f"{name}.char"), "-ibmp", str(bmp)]


# Room colour 13: the classic costume renderer draws costume pixels of that
# colour through the shadow table (see docs/making-games.md, Pitfalls).
SHADOW_COLOR = 13


def costume_warnings(scost: Path) -> list[str]:
    """Things in a .scost that compile but rarely do what was meant."""
    out = []
    text = re.sub(r"/\*.*?\*/|//[^\n]*", "", scost.read_text(), flags=re.S)
    for m in re.finditer(r"palette\(\s*\[([^\]]*)\]\s*\)", text):
        for part in m.group(1).split(","):
            lo, _, hi = part.strip().partition("-")
            if lo.strip().isdigit() and int(lo) <= SHADOW_COLOR <= int(hi or lo):
                out.append(f"{scost.name}: its palette includes room colour {SHADOW_COLOR}, which the engine "
                           "draws through the shadow table: those pixels show what is behind the actor "
                           "(or its tint). Use other palette entries unless that is the intent.")
    return out


def build(game_dir: Path, out_dir: Path | None = None, clean: bool = True) -> BuildResult:
    game_dir = game_dir.resolve()
    sources = sorted(game_dir.glob("*.scc"))
    if not sources:
        raise BuildError("scan", [], f"no .scc files in {game_dir}")
    out_dir = (out_dir or default_out_dir(game_dir)).resolve()
    if clean and out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    res = BuildResult(game_dir, out_dir)
    env = dict(os.environ, PYTHONPATH=str(ROOT / "harness"))

    # Hand-made assets go next to the generated ones, keeping subdirectories.
    for f in sorted(game_dir.rglob("*")):
        if f.is_file() and f.suffix.lower() in ASSET_SUFFIXES and "__pycache__" not in f.parts:
            dst = out_dir / f.relative_to(game_dir)
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, dst)

    assets = game_dir / "assets.py"
    if assets.is_file():
        _run("assets.py", [sys.executable, "-s", str(assets), str(out_dir)], game_dir, env)
        res.steps.append("assets.py")

    # Charsets: every "NAME.char" the scripts refer to must exist by now
    # (made by assets.py or shipped) or be compiled from NAME.bmp.
    wanted = set()
    for src in sources:
        wanted |= set(re.findall(r'"([\w.-]+)\.char"', src.read_text()))
    for name in sorted(wanted):
        if (out_dir / f"{name}.char").is_file():  # shipped ready-made by the game
            continue
        _run("char", charset_command(name, [out_dir, game_dir]), out_dir)
        res.steps.append(f"char {name}")

    # Costumes: pictures are looked up in the output dir.
    for scost in sorted(game_dir.glob("*.scost")):
        name = scost.stem
        res.warnings += costume_warnings(scost)
        _run("cost", [str(BIN / "cost"), "-o", str(out_dir / f"{name}.cost"),
                      "-I", str(out_dir), "-header", str(out_dir / f"{name}_anim.sch"),
                      "-prefix", f"{name}_anim_", str(scost)], out_dir)
        res.steps.append(f"cost {name}")

    for src in sources:
        _run("scc", [str(BIN / "scc"), "-V", "6", "-I", str(INCLUDE), "-I", str(game_dir),
                     "-I", str(out_dir), "-R", str(out_dir), "-R", str(game_dir),
                     "-o", str(out_dir / f"{src.stem}.roobj"), str(src)], out_dir)
        res.steps.append(f"scc {src.name}")

    _run("sld", [str(BIN / "sld"), "-o", "scummc6", "-symbols", SYMBOLS_FILE]
         + [f"{s.stem}.roobj" for s in sources], out_dir)
    res.steps.append("sld")
    return res
