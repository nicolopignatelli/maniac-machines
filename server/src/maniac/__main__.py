# SPDX-License-Identifier: GPL-3.0-or-later
"""maniac: the server's command line, for agents building SCUMM games.

  maniac build GAME_DIR [-o OUT]                  compile a game's sources to SCUMM data
  maniac describe GAME_DIR                        the game's story.py at a glance
  maniac voices GAME_DIR                          the story's lines: names for recordings, how each is voiced
  maniac solve GAME_DIR [--playtest FILE] [--check]   can the game be finished? the walkthrough, dead ends;
                                                  --check plays the solver's moves in the session's game
  maniac start GAME_DIR [--window] [--realtime] [--music adlib|gm]   launch a game session (builds sources first)
  maniac do CMD [CMD ...]                         send bridge commands (one per arg)
  maniac look [--shot]                            compact summary of the state and what is drawn
  maniac play SCRIPT [--keep-going]               run a playtest script
  maniac saves [GAME_DIR]                         the saves of a built game (default: the session's)
  maniac log [-n N]                               tail the engine log
  maniac stop                                     end the session
  maniac check [--project DIR]                    what is wrong with a project's files (default: the current folder)
  maniac puzzles [--project DIR]                  a project's puzzles mapped over its story, as the check plays them
  maniac sdk [NAME]                               the reference of what a game's code may use, from that code
  maniac bench run [NAME] [--project DIR]         build and run a project's benches, capturing what they show
  maniac serve [--port N]                         run the Studio's server, for the app
  maniac skills AGENT                             link the Studio's skills where AGENT looks for them

The Studio's home holds the projects: the one given with --home, or the one
whose link runs the command (each home has a `maniac` link to this command),
or $MANIAC_HOME, or ~/Maniac Machines.

Bridge commands describe themselves: maniac do help (docs/bridge-protocol.md
explains the protocol).

The command line keeps one session at a time, the current one: `start` stops
it and starts the next in runs/, which runs/current points to, and the other
commands go to it. Games build into build/games/NAME unless -o says where.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .engine.build import lines, settings
from .engine.build.pipeline import BuildError
from .engine.runtime import saves
from .engine.runtime.bridge import BridgeError, EngineFatal
from .engine.runtime.driver import SHOT_SCALE, drive
from .engine.runtime.playtest import play
from .engine.runtime.session import Session, has_game_data, start, stop, tail_log
from .engine.runtime.summary import summarize
from .projects import services as project_services
from .projects.files import ProjectFiles
from .stash import replay, solve, story
from .stash.compile import compile_game
from .studio import home as studio_home
from .studio.home import command_home, is_home
from .toolchain import ROOT

RUNS = ROOT / "runs"                 # the command line's sessions
CURRENT = RUNS / "current"           # -> the run directory of the current one
GAMES = ROOT / "build" / "games"     # where games build by default


def build(game_dir: Path, out: Path | None = None):
    return compile_game(game_dir, out or GAMES / game_dir.resolve().name)


def current() -> Session:
    if not CURRENT.exists():
        raise SystemExit("no game session: start one with `maniac start <game_dir>`")
    return Session.load(CURRENT)


def stop_current() -> None:
    if CURRENT.exists():
        stop(Session.load(CURRENT))


def list_voices(game_dir: Path, voiced: list[dict]) -> str:
    """`maniac voices`: each line of the story, how it is voiced, and its id,
    the name of its recording (GAME/voices/ID.wav, see maniac.stash.voice)."""
    if not voiced:
        return "no lines (the game has no story.py, or its story says nothing)"
    out = [f"{len(voiced)} lines; a recording of one is {game_dir / 'voices'}/ID.wav, and is spoken instead",
           f"{'ID':<44} {'SPEAKER':<12} {'VOICED BY':<10} TEXT"]
    for ln in voiced:
        by = {"recording": "recording", "espeak": "eSpeak NG", None: "-"}[ln["source"]]
        secs = f" ({ln['seconds']:g}s)" if ln.get("seconds") else ""
        out.append(f"{ln['id']:<44} {ln['speaker']:<12} {by:<10} {json.dumps(ln['text'])}{secs}")
    return "\n".join(out)


# -- CLI --------------------------------------------------------------------------
def captures_doc() -> str:
    """The capture types by aspect, as maniac.benches.captures says them (its
    docstring after its first paragraph)."""
    import inspect

    from .benches import captures
    return (inspect.getdoc(captures) or "").split("\n\n", 1)[1]


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="maniac", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    sp = sub.add_parser("build", help="compile a game directory (.scc, .scost, assets.py)")
    sp.add_argument("game_dir", type=Path)
    sp.add_argument("-o", "--out", type=Path, help="output dir (default: build/games/NAME)")

    sp = sub.add_parser("describe", help="print a game's story (story.py) at a glance")
    sp.add_argument("game_dir", type=Path)

    sp = sub.add_parser("voices", help="list the story's lines: how each is voiced, the name of its recording")
    sp.add_argument("game_dir", type=Path, help="a game's sources (built first), or its compiled data")

    sp = sub.add_parser("solve", help="can the story be finished? its walkthrough, dead ends and what nothing reaches")
    sp.add_argument("game_dir", type=Path)
    sp.add_argument("--playtest", type=Path, help="write the walkthrough as a playtest script to this file")
    sp.add_argument("--check", action="store_true",
                    help="play the solver's moves in the session's game (just started) and compare with the model")

    sp = sub.add_parser("start", help="launch a game session")
    sp.add_argument("game_dir", type=Path, help="compiled game data, or a source dir to build first")
    sp.add_argument("--window", action="store_true", help="show a window instead of running headless")
    sp.add_argument("--realtime", action="store_true", help="run freely instead of waiting for `step` commands")
    sp.add_argument("--gameid", help="override game id detection")
    sp.add_argument("--music", choices=settings.MUSIC,
                    help="what plays the music, instead of the game's choice: an emulated AdLib or General MIDI")

    sp = sub.add_parser("do", help="send bridge commands")
    sp.add_argument("commands", nargs="+")
    sp.add_argument("--scale", type=int, default=SHOT_SCALE)

    sp = sub.add_parser("look", help="compact summary of the game state and of what is drawn")
    sp.add_argument("--shot", action="store_true", help="also save a screenshot (to judge the art)")

    sp = sub.add_parser("play", help="run a playtest script")
    sp.add_argument("script", type=Path)
    sp.add_argument("--keep-going", action="store_true")

    sp = sub.add_parser("saves", help="list a built game's saves, for its current build")
    sp.add_argument("game_dir", type=Path, nargs="?", help="compiled game data (default: the session's game)")

    sp = sub.add_parser("log", help="tail the engine log")
    sp.add_argument("-n", type=int, default=40)

    sub.add_parser("stop", help="end the session")

    home_help = "the Studio's home, where projects live (see above)"

    sp = sub.add_parser("check", help="what is wrong with a project's files",
                        description="Checks a project: its folder's name, which is its codename (lowercase "
                                    "letters, digits and hyphens: night-shift), and the files of its known parts "
                                    "against their schemas (the home's schemas/) and against each other (a "
                                    "chapter naming a character there isn't). Prints JSON with \"ok\" and the "
                                    "\"problems\", each naming its file, or an \"error\".")
    sp.add_argument("--project", type=Path, default=Path("."), metavar="DIR",
                    help="the project's folder (default: the current folder)")

    sp = sub.add_parser("sdk", help="the reference of what a game's code may use",
                        description="Prints the reference of what a game's code may use, made from that code: "
                                    "the SDK's building blocks, the engine's resource tools for assets.py, and "
                                    "the ScummC headers of the interface every game runs on (maniac.sdk.reference). "
                                    "Without NAME, every module with its blocks, one line each; with NAME (a "
                                    "module, a block, MODULE.BLOCK or a header such as maniac.sch), that in full.")
    sp.add_argument("name", nargs="?", metavar="NAME", help="a module, block or header to print in full")

    sp = sub.add_parser("bench", help="a project's benches: build and run them, capturing",
                        formatter_class=argparse.RawDescriptionHelpFormatter,
                        description="""A bench is a game focused on one aspect of the project's game (its
interface, a character, a room...), built with the engine and the SDK
(maniac sdk) and run to capture what the aspect looks like. Each is a
folder under the project's benches/: its path there is its name
(benches/interface, benches/characters/massimo), and the name's first part
its aspect. A bench is a game the engine builds directly:

  *.scc       its ScummC: its rooms, its main script, and what it shows of
              its aspect (an interface's room Ui, see maniac sdk maniac.sch)
  assets.py   writes its resources and game.sch into the output folder
              (python assets.py OUT_DIR), as an engine game's does
  script.txt  what to do once it runs, and what to capture: playtest
              commands (as maniac play runs them; see maniac do help) and
              capture commands
  ...         any other file it needs, such as the modules the game will
              source from it

`maniac bench run` builds a bench, starts it in a stepped session (the same
frames every run), plays its script and keeps what it captures in
build/benches/NAME/ in the project: captures.json (the record: when, from
which files, the problem if any, and each capture) and the files it names,
with run.log. A run replaces the last one's captures once it is over. It
prints the record without its captures, as JSON; it exits 1 when a bench
has a problem.

Capture commands, by aspect (a bench uses its own aspect's):

""" + "\n".join("  " + line if line else "" for line in captures_doc().splitlines()) + "\n")
    bsub = sp.add_subparsers(dest="bench_cmd", required=True)
    bp = bsub.add_parser("run", help="build and run benches, capturing")
    bp.add_argument("name", nargs="?", metavar="NAME", help="the bench to run (default: all of the project's)")
    bp.add_argument("--project", type=Path, default=Path("."), metavar="DIR",
                    help="the project's folder (default: the current folder)")

    sp = sub.add_parser("puzzles", help="a project's puzzles mapped over its story",
                        formatter_class=argparse.RawDescriptionHelpFormatter,
                        description="""Plays a project's puzzles as the check does, chapter by chapter, in every
order they can be solved, and prints their map as JSON:

  {"ok": true, "chapters": [{"chapter", "played", "room", "puzzles", "conditions", "rooms"}, ...]}

in the chapters' order. "played" says whether the chapter was played: the
chapters after one with a problem (see maniac check) aren't. "room" is the
room the chapter begins in, if its start names one. Each of its puzzles, and
of its events, is

  {"id", "after", "start", "goal", "event", "solved"}

the puzzles (and events) it comes after (those that give something it
needs), whether it needs something the chapter's start gives, whether it is
the chapter's goal, whether it is an event the game makes happen by itself
rather than a puzzle, and whether it is solved (or happens) on every way
through the chapter to its goal ("always"), on some ("some") or on none
("never"); null if not played. Each
condition is something the chapter refers to or begins with, an item held, a
place open, a character there, a fact true, a verb the player has (a
puzzle needs the verb it is solved with, whether it says so or not) or an
item lying at a spot, its id ROOM/SPOT, a protagonist the player can play,
where a character stands (kind "positions", its id CHARACTER@ROOM/POINT, or
CHARACTER@with/LEADER for one following another), who holds an item (kind
"holds", HOLDER:ITEM, the holder a protagonist, the protagonists who can meet
joined by +, or all of them, for what they hold in common) or who has a verb
(kind "has", PROTAGONIST:VERB); how many of a countable item there are isn't
told:

  {"kind", "id", "at_start", "at_end", "start_gives", "start_takes",
   "made_so_by", "needed_by", "taken_by"}

whether it is so once the chapter's start has changed what it changes, and
when the chapter ends, on every way ("always"), some ("some") or none
("never"), null when not known; whether the start gives or takes it; and the
puzzles that make it so, need it and take it. Each of its rooms is

  {"id", "at_start", "during", "at_end"}

whether the player can reach it when the chapter begins and when it ends,
the same way, and during it: "always" where every way through the chapter
reaches it at some point, "some" where only some do, "never" where none
does. Reached from the room the chapter begins in,
through exits into rooms whose place is open (without that room, any room
whose place is open).""")
    sp.add_argument("--project", type=Path, default=Path("."), metavar="DIR",
                    help="the project's folder (default: the current folder)")

    sp = sub.add_parser("layout", help="draw a room's layout as a picture",
                        description="Draws the layout of a project's room (rooms/ROOM.json) as a PNG: its "
                                    "floor, with how big characters are on each shape and those closed; the "
                                    "layers in front; its spots by kind (ways out, items, fixtures, scenery), "
                                    "each with the point the player stands at and the way they face; its named "
                                    "points; and where each screen ends. Everything is labelled with its id. "
                                    "Prints JSON with \"ok\" and the picture's \"file\", or an \"error\"; "
                                    "what is wrong with the layout is the check's (maniac check).")
    sp.add_argument("room", help="the room's id")
    sp.add_argument("--project", type=Path, default=Path("."), metavar="DIR",
                    help="the project's folder (default: the current folder)")
    sp.add_argument("--out", type=Path, metavar="FILE",
                    help="where to write the picture (default: a file in the system's temporary folder)")

    sp = sub.add_parser("skills", help="link the Studio's skills where an agent looks for them",
                        description="The Studio's skills are in the home's .agents/skills, where agents look "
                                    "by the Agent Skills standard. For an agent that looks elsewhere, this links "
                                    "its folder there. Prints JSON with \"ok\" and \"linked\".")
    sp.add_argument("agent", choices=sorted(studio_home.AGENTS), help="the agent")
    sp.add_argument("--home", type=Path, help=home_help)

    sp = sub.add_parser("serve", help="run the Studio's server, for the app (until interrupted)")
    sp.add_argument("--home", type=Path, help=home_help)
    sp.add_argument("--port", type=int, help="the port on 127.0.0.1 (default: 8641)")

    a = p.parse_args(argv)
    try:
        if a.cmd == "build":
            r = build(a.game_dir, a.out)
            print(json.dumps({"ok": True, "out_dir": str(r.out_dir), "steps": r.steps, "warnings": r.warnings}))
            return 0
        if a.cmd == "describe":
            print(story.describe(story.load(a.game_dir / "story.py")))
            return 0
        if a.cmd == "solve":
            game = story.load(a.game_dir / "story.py")
            model = solve.Model(game)
            if model.errors:
                for e in model.errors:
                    print(f"error: {e}")
                return 1
            sol = solve.solve(model)
            print(sol.report())
            if a.playtest:
                if sol.walkthrough is None:
                    print("no walkthrough to write", file=sys.stderr)
                    return 1
                a.playtest.write_text(sol.playtest())
                print(f"playtest: {a.playtest}")
            rc = 1 if sol.errors() else 0
            if a.check:
                with drive(current()) as d:
                    rc = replay.Replay(d, sol).run() or rc
            return rc
        if a.cmd == "voices":
            out = a.game_dir if has_game_data(a.game_dir) else build(a.game_dir).out_dir
            print(list_voices(a.game_dir, lines.load(out)))
            return 0
        if a.cmd == "start":
            game_dir = a.game_dir
            # Compiled game data runs as is; a directory of sources is built first.
            if not has_game_data(game_dir) and (any(game_dir.glob("*.scc")) or (game_dir / "story.py").is_file()):
                game_dir = build(game_dir).out_dir
            stop_current()
            s = start(game_dir, RUNS, headless=not a.window, realtime=a.realtime, gameid=a.gameid, music=a.music)
            if CURRENT.is_symlink() or CURRENT.exists():
                CURRENT.unlink()
            CURRENT.symlink_to(s.run.name)
            with s.bridge() as b:
                print(json.dumps({"ok": True, "run_dir": s.run_dir, "pid": s.pid, **(b.hello or {})}))
            return 0
        if a.cmd == "stop":
            stop_current()
            return 0
        if a.cmd == "check":
            folder = a.project.resolve()   # a project is a folder of a Studio home
            problems = (project_services.check_project(ProjectFiles(folder.parent), folder.name)
                        if is_home(folder.parent) else None)
            if problems is None:
                print(json.dumps({"ok": False, "error": f"{folder} is not a project's folder: run the check in "
                                                        "one, or give it with --project"}, ensure_ascii=False))
                return 1
            print(json.dumps({"ok": not problems, "problems": problems}, ensure_ascii=False))
            return 1 if problems else 0
        if a.cmd == "bench":
            from .benches import records
            from .benches.run import run as run_bench
            folder = a.project.resolve()
            if not is_home(folder.parent):
                print(json.dumps({"ok": False, "error": f"{folder} is not a project's folder: run it in one, "
                                                        "or give it with --project"}, ensure_ascii=False))
                return 1
            found = records.benches(folder)
            chosen = [b for b in found if a.name in (None, b.name)]
            if not chosen:
                error = (f"no bench {a.name!r}; the project's: {', '.join(b.name for b in found) or 'none'}"
                         if a.name else "the project has no benches (a bench is a folder under benches/ with a "
                                        "script.txt; see maniac bench --help)")
                print(json.dumps({"ok": False, "error": error}, ensure_ascii=False))
                return 1
            results = []
            for b in chosen:
                rec = run_bench(b)
                results.append({k: v for k, v in rec.items() if k not in ("inputs", "captures")}
                               | {"captured": [c["name"] for c in rec["captures"]]})
            print(json.dumps({"ok": all(r["problem"] is None for r in results), "benches": results},
                             ensure_ascii=False))
            return 0 if all(r["problem"] is None for r in results) else 1
        if a.cmd == "sdk":
            from .sdk import reference
            try:
                print(reference.describe(a.name) if a.name else reference.index(), end="")
            except reference.NotInReference as e:
                print(str(e), file=sys.stderr)
                return 1
            return 0
        if a.cmd == "puzzles":
            folder = a.project.resolve()
            details = ProjectFiles(folder.parent).details(folder.name) if is_home(folder.parent) else None
            if details is None:
                print(json.dumps({"ok": False, "error": f"{folder} is not a project's folder: run it in one, "
                                                        "or give it with --project"}, ensure_ascii=False))
                return 1
            print(json.dumps({"ok": True, **details.puzzles}, ensure_ascii=False))
            return 0
        if a.cmd == "layout":
            folder = a.project.resolve()
            if not is_home(folder.parent):
                print(json.dumps({"ok": False, "error": f"{folder} is not a project's folder: run it in one, "
                                                        "or give it with --project"}, ensure_ascii=False))
                return 1
            error, drawn = project_services.draw_layout(ProjectFiles(folder.parent), folder.name, a.room, a.out)
            print(json.dumps({"ok": False, "error": error} if error else {"ok": True, "file": str(drawn)},
                             ensure_ascii=False))
            return 1 if error else 0
        if a.cmd == "skills":
            linked, problems = studio_home.link_skills_for(command_home(a.home), a.agent)
            print(json.dumps({"ok": True, "linked": linked, "warnings": problems}, ensure_ascii=False))
            return 0
        if a.cmd == "serve":
            from .studio import app  # the server's dependencies, only when serving
            app.serve(command_home(a.home), a.port or app.PORT)
            return 0
        if a.cmd == "saves":
            game_dir = (a.game_dir or Path(current().game_dir)).resolve()
            if not has_game_data(game_dir):
                raise SystemExit(f"{game_dir}: no compiled game (build it, or give its build directory)")
            here = saves.saves_dir(game_dir)
            listed = saves.list_saves(here) if here.is_dir() else []
            others = [d for d in (game_dir / "saves").glob("*") if d.is_dir() and d != here]
            print(json.dumps({"ok": True, "build": here.name, "dir": str(here),
                              "saves": [{"slot": x.slot, "name": x.name} for x in listed],
                              "older_builds": len(others)}))
            return 0
        s = current()
        if a.cmd == "log":
            print(tail_log(s, a.n))
            return 0
        if a.cmd == "do":
            rc = 0
            with drive(s, a.scale) as d:
                for line in a.commands:
                    try:
                        print(json.dumps(d.run(line)))
                    except BridgeError as e:
                        print(json.dumps({"ok": False, "command": line, "error": str(e)}))
                        rc = 1
                        if isinstance(e, EngineFatal):
                            return 2
            return rc
        if a.cmd == "look":
            with drive(s) as d:
                shot = d.screenshot() if a.shot else None
                st = d.game.state()
                ev = d.game.label({"events": d.bridge.events()})["events"]
            print(summarize(st, ev))
            if shot:
                print(f"screenshot: {shot['path']}")
            return 0
        if a.cmd == "play":
            with drive(s) as d:
                return play(d, a.script, a.keep_going)
    except BuildError as e:
        print(f"build error: {e}", file=sys.stderr)
        return 1
    except story.StoryError as e:
        print(f"story error: {e}", file=sys.stderr)
        return 1
    except EngineFatal as e:
        print(f"engine crashed: {e}", file=sys.stderr)
        return 2
    except BridgeError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
