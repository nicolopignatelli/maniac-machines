# SPDX-License-Identifier: GPL-3.0-or-later
"""Build a game directory into SCUMM v6 data files with the vendored ScummC.

A game directory holds:
  story.py     the game described with maniac.sdk.story (optional), compiled
               to ScummC by maniac.build.storyc on the standard library
  *.scc        scripts and room definitions (one room object file each);
               optional with a story.py
  *.sch        headers shared between .scc files (optional)
  *.scost      costume definitions (optional)
  assets.py    draws generated images/boxes into the output dir (optional)
  any hand-made images, box files or sounds the scripts refer to
  (copied into the output dir, keeping subdirectories)
  voices/      recordings of the story's lines, ID.wav (maniac.sdk.voice)

`build()` runs, in order: assets.py, the story compiler (when there is a
story.py; it writes its .scc files into the output directory), char (for
every "NAME.char" the scripts mention that assets.py did not make), cost (for
every .scost, in the game or written by assets.py), soun (for every
"NAME.soun" the scripts mention, from NAME.voc, NAME.wav or NAME.mid), scc (for every .scc,
with the standard library when the story or a script includes maniac.sch)
and sld, which also writes symbols.json: the number of every name in the
scripts (see maniac.base.symbols), and scummc6.sou, the voices, when the story
voices lines (the compiler writes each as a VOC file); a story's settings for running the game go
into game.json (maniac.base.settings). After compiling a story, the build
checks that the game can be finished from wherever the player gets to
(maniac.build.solve): a dead end fails it. Everything lands in the output directory,
which `maniac start` can then run.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

from ..base.settings import save as save_settings
from ..base.symbols import FILE as SYMBOLS_FILE
from ..base.toolchain import BIN, ROOT, SCUMMC_INCLUDE, SRC
from ..sdk import music, sound
from ..sdk import story as story_model
from ..sdk.assets import check_costume
from . import solve
from .storyc import LIB, LIB_SOURCE, StoryError, compile_story, story_line

INCLUDE = SCUMMC_INCLUDE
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
            f'assets.py with maniac.sdk.assets.make_charset(OUT / "{name}.char", ...), or add '
            f"{name}.bmp (a bitmap font) to the game."))
    return [str(BIN / "char"), "-ochar", str(dirs[0] / f"{name}.char"), "-ibmp", str(bmp)]


def sound_command(name: str, out_dir: Path) -> list[str]:
    """Pack out_dir/NAME.voc into out_dir/NAME.soun, a sound resource. A
    NAME.wav (shipped with the game) is converted to NAME.voc first. Music,
    NAME.mid, is packed as maniac.sdk.music.prepare makes it (NAME.imuse.mid)."""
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
                f'maniac.sdk.assets.sound (save_voc) or {name}.mid with maniac.sdk.assets.music, or add '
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
    (maniac.runtime.saves)."""
    for f in out_dir.iterdir():
        if f.name == "saves":
            continue
        if f.is_dir() and not f.is_symlink():
            shutil.rmtree(f)
        else:
            f.unlink()


def build(game_dir: Path, out_dir: Path | None = None, clean: bool = True) -> BuildResult:
    game_dir = game_dir.resolve()
    sources = sorted(game_dir.glob("*.scc"))
    story = game_dir / "story.py"
    if not sources and not story.is_file():
        raise BuildError("scan", [], f"no story.py and no .scc files in {game_dir}")
    out_dir = (out_dir or default_out_dir(game_dir)).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    if clean:
        clean_out_dir(out_dir)
    res = BuildResult(game_dir, out_dir)
    env = dict(os.environ, PYTHONPATH=str(SRC))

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

    compiled = None
    if story.is_file():
        try:
            game = story_model.load(story)
        except StoryError as e:
            raise BuildError("story", [], str(e)) from None
        # The story's checks measure the interface's text with its font.
        if not (out_dir / f"{game.font}.char").is_file():
            _run("char", charset_command(game.font, [out_dir, game_dir]), out_dir)
            res.steps.append(f"char {game.font}")
        try:
            compiled = compile_story(game, out_dir)
        except StoryError as e:
            raise BuildError("story", [], str(e)) from None
        sources = compiled.sources + sources
        res.warnings += compiled.warnings
        res.steps.append("story")
        # Can the game be finished, from wherever the player gets to?
        try:
            errors, warnings = solve.check(game)
        except StoryError as e:
            raise BuildError("solve", [], str(e)) from None
        if errors:
            raise BuildError("solve", [], "\n".join(errors) + "\n(tools/maniac solve GAME shows the walkthrough "
                             "and the states it explored)")
        res.warnings += warnings
        res.steps.append("solve")
    elif any('"maniac.sch"' in f.read_text() for f in sources + sorted(game_dir.glob("*.sch"))):
        sources = [LIB_SOURCE] + sources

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

    # Costumes, written by hand or by assets.py: pictures are looked up in the
    # output dir.
    # (Hand-written ones are not copied to the output dir, so any there are
    # generated.)
    written = sorted(game_dir.glob("*.scost"))
    generated = sorted(out_dir.glob("*.scost"))
    clash = sorted({p.name for p in written} & {p.name for p in generated})
    if clash:
        raise BuildError("cost", [], f"{', '.join(clash)}: in the game and also written by assets.py; keep one")
    for scost in written + generated:
        name = scost.stem
        res.warnings += check_costume(scost)
        _run("cost", [str(BIN / "cost"), "-o", str(out_dir / f"{name}.cost"),
                      "-I", str(out_dir), "-header", str(out_dir / f"{name}_anim.sch"),
                      "-prefix", f"{name}_anim_", str(scost)], out_dir)
        res.steps.append(f"cost {name}")

    # Sounds: every "NAME.soun" the scripts refer to is packed from its VOC
    # or MIDI file (made by assets.py or shipped), or a shipped WAV.
    wanted = set()
    for src in sources:
        wanted |= set(re.findall(r'"([\w.-]+)\.soun"', src.read_text()))
    for name in sorted(wanted):
        _run("soun", sound_command(name, out_dir), out_dir)
        res.steps.append(f"soun {name}")

    for src in sources:
        try:
            _scc(src, game_dir, out_dir)
        except BuildError as e:
            # In generated code, say which story line it comes from.
            m = re.search(rf"{re.escape(src.name)}:(\d+):", e.output)
            where = story_line(src, int(m.group(1))) if m and src.parent == out_dir else None
            if where:
                e.output += f"\n(generated from {where}; see {src})"
            raise
        res.steps.append(f"scc {src.name}")

    # sld writes the voices only when there are some: no stale ones.
    (out_dir / "scummc6.sou").unlink(missing_ok=True)
    _run("sld", [str(BIN / "sld"), "-o", "scummc6", "-symbols", SYMBOLS_FILE]
         + [f"{s.stem}.roobj" for s in sources], out_dir)
    res.steps.append("sld")
    if compiled is not None:
        add_states(out_dir / SYMBOLS_FILE, compiled.states)
        save_settings(out_dir, {"music": compiled.music})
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
