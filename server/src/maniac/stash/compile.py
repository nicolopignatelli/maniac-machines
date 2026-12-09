# SPDX-License-Identifier: GPL-3.0-or-later
"""Compile a game directory written the stash's way into the engine's build
input, and build it: the seed of the Studio's compilation layer, which turns
project data into what the engine builds.

A game directory holds, besides what the engine builds directly (ScummC,
resources, see maniac.engine.build.pipeline):

  story.py     the game described with maniac.stash.story (optional),
               compiled to ScummC on the interface by maniac.stash.storyc
  assets.py    writes generated resources into the output directory
               (optional): run as `python assets.py OUT_DIR`
  voices/      recordings of the story's lines, ID.wav (maniac.stash.voice)

`compile_game()` prepares the output directory, runs assets.py, compiles the
story (its .scc files, the voices and their names) and checks that it can be
finished from wherever the player gets to (maniac.stash.solve: a dead end
fails it), then has the engine build the lot, with the story's state names
and settings.
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

from ..engine.build import pipeline
from ..engine.build.pipeline import BuildError, BuildResult, charset_command, prepare
from ..toolchain import SRC
from . import solve
from . import story as story_model
from .story import StoryError
from .storyc import compile_story, story_line


def run_assets(game_dir: Path, out_dir: Path) -> bool:
    """Run the game's assets.py, if it has one, writing into out_dir."""
    assets = game_dir / "assets.py"
    if not assets.is_file():
        return False
    env = dict(os.environ, PYTHONPATH=str(SRC))
    pipeline._run("assets.py", [sys.executable, "-s", str(assets), str(out_dir)], game_dir, env)
    return True


def compile_game(game_dir: Path, out_dir: Path) -> BuildResult:
    game_dir, out_dir = game_dir.resolve(), out_dir.resolve()
    story = game_dir / "story.py"
    if not story.is_file() and not any(game_dir.glob("*.scc")):
        raise BuildError("scan", [], f"no story.py and no .scc files in {game_dir}")
    prepare(game_dir, out_dir)
    steps, warnings = [], []
    if run_assets(game_dir, out_dir):
        steps.append("assets.py")
    if not story.is_file():
        res = pipeline.build(game_dir, out_dir)
        res.steps[:0] = steps
        return res

    try:
        game = story_model.load(story)
    except StoryError as e:
        raise BuildError("story", [], str(e)) from None
    # The story's checks measure the interface's text with its font.
    if not (out_dir / f"{game.font}.char").is_file():
        pipeline._run("char", charset_command(game.font, [out_dir, game_dir]), out_dir)
        steps.append(f"char {game.font}")
    try:
        compiled = compile_story(game, out_dir)
    except StoryError as e:
        raise BuildError("story", [], str(e)) from None
    warnings += compiled.warnings
    steps.append("story")
    # Can the game be finished, from wherever the player gets to?
    try:
        errors, solve_warnings = solve.check(game)
    except StoryError as e:
        raise BuildError("solve", [], str(e)) from None
    if errors:
        raise BuildError("solve", [], "\n".join(errors) + "\n(tools/maniac solve GAME shows the walkthrough "
                         "and the states it explored)")
    warnings += solve_warnings
    steps.append("solve")
    try:
        res = pipeline.build(game_dir, out_dir, compiled.sources, compiled.states, {"music": compiled.music})
    except BuildError as e:
        # In generated code, say which story line it comes from.
        m = re.search(r"([\w.-]+\.scc):(\d+):", e.output)
        src = out_dir / m.group(1) if m else None
        where = story_line(src, int(m.group(2))) if src and src.is_file() else None
        if where:
            e.output += f"\n(generated from {where}; see {src})"
        raise
    res.steps[:0] = steps
    res.warnings[:0] = warnings
    return res
