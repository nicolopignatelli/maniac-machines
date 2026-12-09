# SPDX-License-Identifier: GPL-3.0-or-later
"""Build a game into SCUMM v6 data files with the vendored ScummC.

What the engine builds is a game directory of ScummC sources and resources:

  game.sch     the game's header: it configures the interface every game
               runs on and declares the game's verbs, actors, variables and
               rooms (maniac.engine.build.interface)
  *.scc        scripts and room definitions (one room object file each)
  *.sch        other headers shared between .scc files
  *.scost      costume definitions
  any images, box files, charsets or sounds the scripts refer to

plus sources and resources a caller made in the output directory (more
.scc files, generated images, costumes, sounds), and names it gives for the
symbol table (the states of objects) and the settings for running the game.

`prepare()` empties the output directory, keeping its saves, and copies the
game's resources into it; `build()` then compiles: char (for every
"NAME.char" the scripts mention that isn't there yet), cost (for every
.scost), soun (for every "NAME.soun" the scripts mention, from NAME.voc,
NAME.wav or NAME.mid), scc (every source, with the interface, lib/maniac.scc)
and sld, which also writes symbols.json (maniac.engine.build.symbols) and
scummc6.sou, the voices, when the scripts have some. The game's settings go
into game.json (maniac.engine.build.settings). Everything lands in the output
directory, which a session can then run (maniac.engine.runtime.session).
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from ...toolchain import BIN, SCUMMC_INCLUDE
from ..resources import music, sound
from ..resources.assets import check_costume
from . import interface
from .settings import save as save_settings
from .symbols import FILE as SYMBOLS_FILE

INCLUDE = SCUMMC_INCLUDE
LIB = Path(__file__).with_name("lib")       # the interface
LIB_SOURCE = LIB / "maniac.scc"
ASSET_SUFFIXES = {".bmp", ".gif", ".box", ".voc", ".wav", ".mid", ".char", ".cost"}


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
            f'assets.py with maniac.engine.resources.charset.make_charset(OUT / "{name}.char", ...), or add '
            f"{name}.bmp (a bitmap font) to the game."))
    return [str(BIN / "char"), "-ochar", str(dirs[0] / f"{name}.char"), "-ibmp", str(bmp)]


def sound_command(name: str, out_dir: Path) -> list[str]:
    """Pack out_dir/NAME.voc into out_dir/NAME.soun, a sound resource. A
    NAME.wav (shipped with the game) is converted to NAME.voc first. Music,
    NAME.mid, is packed as maniac.engine.resources.music.prepare makes it (NAME.imuse.mid)."""
    voc, wav, mid = out_dir / f"{name}.voc", out_dir / f"{name}.wav", out_dir / f"{name}.mid"
    if mid.is_file():
        if voc.is_file() or wav.is_file():
            raise BuildError("soun", [], f"{name}: both {mid.name} and a VOC or WAV; keep one")
        prepared = out_dir / f"{name}.imuse.mid"
        try:
            prepared.write_bytes(music.prepare(mid.read_bytes()).smf)
        except music.MusicError as e:
            raise BuildError("soun", [], f"{mid.name}: {e}") from None
        return [str(BIN / "soun"), "-midi", str(prepared), "-o", str(out_dir / f"{name}.soun")]
    if not voc.is_file():
        if not wav.is_file():
            raise BuildError("soun", [], (
                f'"{name}.soun" is used but nothing makes it. Write {name}.voc in assets.py with '
                f'maniac.engine.resources.sound (save_voc) or {name}.mid with maniac.engine.resources.music, or add '
                f'{name}.wav, {name}.voc or {name}.mid to the game.'))
        try:
            sound.save_voc(sound.read_wav(wav), voc)
        except sound.SoundError as e:
            raise BuildError("soun", [], f"{wav.name}: {e}") from None
    try:
        sound.check_voc(voc.read_bytes())
    except sound.SoundError as e:
        raise BuildError("soun", [], f"{voc.name}: {e}") from None
    return [str(BIN / "soun"), "-voc", str(voc), "-o", str(out_dir / f"{name}.soun")]


def clean_out_dir(out_dir: Path) -> None:
    """Remove a previous build, except its saves/: saves outlive rebuilds,
    and a rebuild that leaves the game data as it was can still load them
    (maniac.engine.runtime.saves)."""
    for f in out_dir.iterdir():
        if f.name == "saves":
            continue
        if f.is_dir() and not f.is_symlink():
            shutil.rmtree(f)
        else:
            f.unlink()


def prepare(game_dir: Path, out_dir: Path) -> None:
    """Empty `out_dir` (keeping its saves) and copy the game's resources into
    it, keeping subdirectories, so whatever writes more resources there and
    build() find them in one place."""
    game_dir, out_dir = game_dir.resolve(), out_dir.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    clean_out_dir(out_dir)
    for f in sorted(game_dir.rglob("*")):
        if f.is_file() and f.suffix.lower() in ASSET_SUFFIXES and "__pycache__" not in f.parts:
            dst = out_dir / f.relative_to(game_dir)
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, dst)


def build(game_dir: Path, out_dir: Path, sources: list[Path] | None = None,
          states: dict[tuple[str, str], dict[str, int]] | None = None,
          settings: dict | None = None) -> BuildResult:
    """Compile the game in `game_dir` into `out_dir` (prepared with prepare()):
    its .scc files and `sources` (ScummC a caller wrote, in out_dir), on the
    interface. `states` names the states of objects in the symbol table (see
    add_states); `settings` are how to run the game (maniac.engine.build.settings)."""
    game_dir, out_dir = game_dir.resolve(), out_dir.resolve()
    sources = list(sources or []) + sorted(game_dir.glob("*.scc"))
    if not sources:
        raise BuildError("scan", [], f"no .scc files in {game_dir}")
    if not any((d / interface.FILE).is_file() for d in (game_dir, out_dir)):
        raise BuildError("scan", [], f"no {interface.FILE} in {game_dir}: every game configures the interface "
                         "there (maniac.engine.build.interface.write_header writes one; see docs/engine.md)")
    sources = [LIB_SOURCE] + sources
    out_dir.mkdir(parents=True, exist_ok=True)
    res = BuildResult(game_dir, out_dir)

    # Charsets: every "NAME.char" the scripts refer to must exist by now
    # (made beforehand or shipped) or be compiled from NAME.bmp.
    wanted = set()
    for src in sources:
        wanted |= set(re.findall(r'"([\w.-]+)\.char"', src.read_text()))
    for name in sorted(wanted):
        if (out_dir / f"{name}.char").is_file():
            continue
        _run("char", charset_command(name, [out_dir, game_dir]), out_dir)
        res.steps.append(f"char {name}")

    # Costumes, written by hand in the game or generated into the output
    # dir: pictures are looked up in the output dir.
    written = sorted(game_dir.glob("*.scost"))
    generated = sorted(out_dir.glob("*.scost"))
    clash = sorted({p.name for p in written} & {p.name for p in generated})
    if clash:
        raise BuildError("cost", [], f"{', '.join(clash)}: in the game and also generated; keep one")
    for scost in written + generated:
        name = scost.stem
        res.warnings += check_costume(scost)
        _run("cost", [str(BIN / "cost"), "-o", str(out_dir / f"{name}.cost"),
                      "-I", str(out_dir), "-header", str(out_dir / f"{name}_anim.sch"),
                      "-prefix", f"{name}_anim_", str(scost)], out_dir)
        res.steps.append(f"cost {name}")

    # Sounds: every "NAME.soun" the scripts refer to is packed from its VOC
    # or MIDI file, or a WAV.
    wanted = set()
    for src in sources:
        wanted |= set(re.findall(r'"([\w.-]+)\.soun"', src.read_text()))
    for name in sorted(wanted):
        _run("soun", sound_command(name, out_dir), out_dir)
        res.steps.append(f"soun {name}")

    for src in sources:
        _scc(src, game_dir, out_dir)
        res.steps.append(f"scc {src.name}")

    # sld writes the voices only when there are some: no stale ones.
    (out_dir / "scummc6.sou").unlink(missing_ok=True)
    _run("sld", [str(BIN / "sld"), "-o", "scummc6", "-symbols", SYMBOLS_FILE]
         + [f"{s.stem}.roobj" for s in sources], out_dir)
    res.steps.append("sld")
    if states:
        add_states(out_dir / SYMBOLS_FILE, states)
    if settings is not None:
        save_settings(out_dir, settings)
    return res


def add_states(path: Path, states: dict[tuple[str, str], dict[str, int]]) -> None:
    """Add the story's state names to the symbol table: entries of type
    "state" whose `object` is the number of the object they belong to."""
    data = json.loads(path.read_text())
    objects = {(e.get("room"), e["name"]): e["id"] for e in data["symbols"] if e["type"] == "object"}
    for (room, name), numbers in states.items():
        obj = objects.get((room, name))
        if obj is None:
            continue
        data["symbols"] += [{"type": "state", "name": state, "id": n, "object": obj, "room": room}
                            for state, n in numbers.items()]
    path.write_text(json.dumps(data, indent=1) + "\n")


def _scc(src: Path, game_dir: Path, out_dir: Path) -> None:
    _run("scc", [str(BIN / "scc"), "-V", "6", "-I", str(INCLUDE), "-I", str(game_dir),
                 "-I", str(out_dir), "-I", str(LIB), "-R", str(out_dir), "-R", str(game_dir),
                 "-o", str(out_dir / f"{src.stem}.roobj"), str(src)], out_dir)
