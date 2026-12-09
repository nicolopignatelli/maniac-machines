# SPDX-License-Identifier: GPL-3.0-or-later
"""Launch and track ScummVM processes running games under the agent bridge.

A session is one engine running one built game. Each has its own run
directory, named by its id, in a runs directory the caller chooses: its
configuration, the engine's log, screenshots, recordings and session.json,
from which Session.load() finds it again. Several sessions may run at once.
"""

from __future__ import annotations

import json
import os
import secrets
import signal
import subprocess
import threading
import time
from dataclasses import asdict, dataclass
from pathlib import Path

from ...toolchain import SOUNDFONT, ToolchainMissing, tool
from ..build import settings
from . import saves
from .bridge import Bridge, BridgeError


@dataclass
class Session:
    pid: int
    socket: str
    game_dir: str
    gameid: str
    run_dir: str
    headless: bool
    started: float
    saves_dir: str = ""  # where the engine saves (maniac.engine.runtime.saves)
    music: str = "adlib"  # what plays the music (maniac.engine.build.settings)

    @property
    def run(self) -> Path:
        return Path(self.run_dir)

    @property
    def id(self) -> str:
        """The session's id: its run directory's name, unique in its runs directory."""
        return self.run.name

    def save(self) -> None:
        (self.run / "session.json").write_text(json.dumps(asdict(self), indent=2))

    @classmethod
    def load(cls, run_dir: Path) -> Session:
        """The session whose run directory is `run_dir`."""
        f = Path(run_dir) / "session.json"
        if not f.exists():
            raise SystemExit(f"no game session in {run_dir}")
        return cls(**json.loads(f.read_text()))

    def alive(self) -> bool:
        try:
            os.kill(self.pid, 0)
        except ProcessLookupError:
            return False
        # Reap if it is our zombie child.
        try:
            pid, _ = os.waitpid(self.pid, os.WNOHANG)
            return pid == 0
        except ChildProcessError:
            return True

    def bridge(self, timeout: float = 120.0) -> Bridge:
        if not self.alive():
            raise SystemExit(f"engine (pid {self.pid}) is not running; see {self.run / 'engine.log'}")
        return Bridge(self.socket, timeout=timeout).connect()

    def next_shot(self) -> Path:
        shots = self.run / "shots"
        shots.mkdir(exist_ok=True)
        n = len(list(shots.glob("*@1x.png"))) + 1
        return shots / f"{n:04d}"

    def next_recording(self) -> Path:
        sounds = self.run / "sounds"
        sounds.mkdir(exist_ok=True)
        return sounds / f"{len(list(sounds.glob('*.wav'))) + 1:04d}.wav"


GAME_FILES = {"scummc6.000": "scummc6", "tentacle.000": "tentacle"}


def engine() -> str:
    """The engine program to run: scummvm, or another build of it named by
    MANIAC_ENGINE (tools/test --asan uses scummvm-asan)."""
    return os.environ.get("MANIAC_ENGINE", "scummvm")


def has_game_data(game_dir: Path) -> bool:
    return any((game_dir / f).exists() for f in GAME_FILES)


def detect_game(game_dir: Path) -> str:
    """Return the ScummVM game id for the compiled game files in game_dir."""
    for f, gameid in GAME_FILES.items():
        if (game_dir / f).exists():
            return gameid
    raise SystemExit(f"{game_dir}: no compiled game found (expected scummc6.000)")


# What each choice of `music` (maniac.engine.build.settings) writes into the session's configuration.
def music_config(music: str) -> dict[str, str]:
    if music == "gm":
        # General MIDI on FluidLite (ScummVM's "fluidsynth" driver), with the
        # toolchain's SoundFont.
        if not SOUNDFONT.is_file():
            raise ToolchainMissing(f"{SOUNDFONT} is missing: run tools/bootstrap first")
        return {"music_driver": "fluidsynth", "soundfont": str(SOUNDFONT)}
    # The emulated AdLib (FM synthesis of the General MIDI instruments), by
    # the Nuked OPL emulator: integer arithmetic, so the same samples on
    # every platform we have compared.
    return {"music_driver": "adlib", "opl_driver": "nuked"}


def start(game_dir: Path, runs: Path, headless: bool = True, realtime: bool = False, gameid: str | None = None,
          music: str | None = None) -> Session:
    """Start the engine on a built game, in a new run directory in `runs`.
    `music` overrides the game's own choice of what plays its music
    (maniac.engine.build.settings)."""
    game_dir = game_dir.resolve()
    gameid = gameid or detect_game(game_dir)
    try:
        music = music or settings.load(game_dir)["music"]
        settings.check({"music": music})
    except settings.SettingsError as e:
        raise SystemExit(f"{game_dir}: {e}") from None
    runs.mkdir(parents=True, exist_ok=True)
    run = runs / f"{time.strftime('%Y%m%d-%H%M%S')}-{secrets.token_hex(3)}"
    run.mkdir()
    saves_dir = saves.saves_dir(game_dir)
    saves_dir.mkdir(parents=True, exist_ok=True)

    ini = run / "scummvm.ini"
    general = {
        "confirm_exit": "false",
        "autosave_period": "0",
        "fullscreen": "false",
        "aspect_ratio": "false",
        "savepath": str(saves_dir),
    }
    if headless:
        # Software surfaces work with SDL's dummy video driver; without vsync
        # stepped frames run as fast as the CPU allows.
        general.update(gfx_mode="surfacesdl", vsync="false")
    target = {  # the target's name, saves.TARGET, names the save files
        "engineid": "scumm",
        **music_config(music),
        # Voiced lines are shown as text too: the server reads what is said.
        "subtitles": "true",
        "gameid": gameid,
        "path": str(game_dir),
        "description": "Maniac Machines session",
    }
    ini.write_text(
        "[scummvm]\n" + "".join(f"{k}={v}\n" for k, v in general.items())
        + f"\n[{saves.TARGET}]\n" + "".join(f"{k}={v}\n" for k, v in target.items())
    )

    # Unix socket paths are capped (104 bytes on macOS, 108 on Linux), so
    # keep it short and in /tmp.
    sock = f"/tmp/maniac-{os.getuid()}-{secrets.token_hex(4)}.sock"
    env = dict(os.environ)
    env["SCUMM_AGENT_SOCKET"] = sock
    env["SCUMM_AGENT_START"] = "realtime" if realtime else "stepped"
    if not realtime:
        # No audio device: the bridge mixes each frame's sound itself, so it
        # keeps pace with the stepped game and can be measured (`audio`).
        # Realtime sessions play through the audio device instead.
        env["SCUMM_AGENT_MIXER"] = "manual"
    else:
        env.pop("SCUMM_AGENT_MIXER", None)
    if headless:
        for k in ("SDL_VIDEO_DRIVER", "SDL_VIDEODRIVER"):
            env[k] = "dummy"
        for k in ("SDL_AUDIO_DRIVER", "SDL_AUDIODRIVER"):
            env[k] = "dummy"
        # The surface backend asks for the OpenGL render driver; env hints win.
        env["SDL_RENDER_DRIVER"] = "software"

    log = open(run / "engine.log", "wb")
    proc = subprocess.Popen(
        [str(tool(engine())), f"--config={ini}", saves.TARGET],
        env=env, stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
        start_new_session=True,
    )
    # Whoever starts the engine reaps it once it exits, so a process that
    # lives on (the test runner, a server) leaves no zombie behind for
    # another process to take for a running engine.
    threading.Thread(target=proc.wait, name=f"reap engine {proc.pid}", daemon=True).start()
    s = Session(pid=proc.pid, socket=sock, game_dir=str(game_dir), gameid=gameid,
                run_dir=str(run), headless=headless, started=time.time(), saves_dir=str(saves_dir),
                music=music)
    s.save()

    deadline = time.time() + 20
    while time.time() < deadline:
        if proc.poll() is not None:
            raise SystemExit(f"engine exited during startup (code {proc.returncode}):\n" + tail_log(s, 30))
        if os.path.exists(sock):
            break
        time.sleep(0.05)
    else:
        raise SystemExit("engine did not open the bridge socket within 20s:\n" + tail_log(s, 30))
    return s


def tail_log(s: Session, n: int = 40) -> str:
    f = s.run / "engine.log"
    if not f.exists():
        return ""
    return "\n".join(f.read_text(errors="replace").splitlines()[-n:])


def stop(s: Session, quiet: bool = False) -> None:
    """End a session: ask its engine to quit, kill it if it doesn't."""
    if not s.alive():
        return
    try:
        with Bridge(s.socket, timeout=5).connect(wait=2) as b:
            b.raw("quit")
    except (BridgeError, OSError):
        pass
    for _ in range(50):
        if not s.alive():
            break
        time.sleep(0.1)
    else:
        os.killpg(s.pid, signal.SIGKILL)
    if os.path.exists(s.socket):
        os.unlink(s.socket)
    if not quiet:
        print(f"stopped engine pid {s.pid}")
