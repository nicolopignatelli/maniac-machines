# Developing the server

How to work on the server: its rules, and how the toolchain is built and
tested. Run every command from `server/`. The rules for the whole repository
are in the [root AGENTS.md](../../AGENTS.md); making games is
[stash/making-games.md](stash/making-games.md).

The tools say how to use them at their top (`tools/bootstrap`, `tools/test`,
`tools/linux`, `tools/export-patches`); the command line, with
`tools/maniac --help`.

## Rules

* **Vendor everything**, for every platform (macOS arm64, Linux x86_64 and
  aarch64): nothing comes from the host but its compiler and SDK.
  Bundled third-party material (fonts, ...) is pinned together with its
  license.
* **Fix problems with tooling, not workarounds.** If an upstream tool gets in
  the way, patch it (see below); if the agent can't observe or do something,
  extend the bridge or the server.
* **Upstream changes live in `patches/`, our own engine code in `engine/`.**
  Keep patches small and focused; put logic in `engine/agent_bridge/`.
* **Input goes through the bridge's queue.** Input injected through the
  bridge is queued one action per frame; clicks hover for a frame first.
  Don't bypass the queue.
* **Check what is seen and heard through the bridge**
  ([bridge-protocol.md](bridge-protocol.md)), pinned down in playtests. If
  something can only be checked by looking at a screenshot or listening to a
  recording, that is a gap: extend the bridge. Screenshots and recordings
  remain for judging the art.
* **Game assets are generated from code** (`assets.py` using
  `maniac.engine.resources.assets`) or shipped as files in the game
  directory; nothing is borrowed from example or test fixtures.
* **Changes come with tests** ([tests/README.md](../tests/README.md#what-goes-where)),
  in a small fixture of the feature's own rather than in Knock Knock or
  Greenhouse.

## The package's parts

`src/maniac/__init__.py` lists the parts and what each may import
(`tests/repository/test_repository.py` checks it, and that games import only
their API); a new module goes into one of the parts.

The interface's machinery is the engine's: what every game shares belongs
there, in ScummC (`engine/build/lib/maniac.scc`), configured per game through
`game.sch` and the hooks a game gives it. What the player sees of it is a
presentation (`room Ui`): the engine's default one (`engine/build/lib/default.scc`)
or a game's own. The stash's story compiler (`stash/storyc.py`) writes a
game's ScummC on it from the story model (`stash/story.py`, plain data).
Behaviour belongs in the machinery when every game shares it, in a
presentation when it is how a game shows it, in the compiler when it follows
from a story.

What a game's implementation may use is the SDK (`maniac.sdk`), the
engine's resource tools and the interface's headers: `maniac sdk` prints
their reference from their docstrings, and `tests/sdk/unit/test_reference.py`
fails while a public block or method leaves a parameter unsaid. A new block
comes with its docstring and a bench in `tests/benches/fixtures/` that shows
it in the engine. A new capture type is an aspect's: it goes into
`benches/captures.py` (its docstring is what `maniac bench --help` prints),
with a bench fixture whose `check.py` checks its record, and a screen in the
app.

Checks follow the same split: checks on compiled data belong in ScummC (a
patch, like the z-plane size check), checks on resource conventions in the
engine (`maniac.engine.resources.assets.check_costume`), which a build
reports as warnings.

## Host requirements

From the host the toolkit takes only the compiler and the operating system's
own SDK, which on Linux includes the development files of the display and
audio systems. `tools/bootstrap` checks for them before building and names
what is missing, with the Debian/Ubuntu package that has each;
`tools/linux.Dockerfile` installs the whole Linux list.

SDL loads the display and audio libraries at run time, so the engine also
runs where they are missing, headless (the tests and agents' sessions need
no display). SDL is configured with exactly these and nothing else of the
host's, and the bootstrap fails if it left any of them out.

## Linux

`tools/linux` runs a command on Linux from any machine with Docker. The
container runs with an init process as PID 1, as a Linux host has: engines
outlive `maniac start`, and an orphan nobody reaps would stay a zombie,
which the server takes for a running engine. It has no display; `xvfb-run`
gives it a virtual one to try a windowed session.

What differs between the platforms is the bootstrap (other binaries, other
host requirements), the compiler (gcc on Linux, clang on macOS; the bridge
is built with `-Werror`, and each warns about different things) and SDL's
drivers. The server and the games behave the same. So run the tests on
Linux after changing `tools/bootstrap`, `deps.lock`, a patch or the bridge,
not after every change. aarch64 is enough for that: x86_64 runs the same
code with its own binaries in `deps.lock`, and emulating it takes about an
hour, so it is tested only now and then.

A new or changed patch reaches a tree only when it is unpacked again
(`tools/bootstrap --reset NAME`), on Linux as on any machine whose tree
predates the patch.

## Bootstrap and dependencies

`tools/bootstrap` builds each input of `deps.lock` once, in an environment
reset so a build can't pick up host libraries; its steps say what each input
is for. How to bump a dependency is at the top of `deps.lock`; after a bump,
`tools/bootstrap --reset NAME`, fix any patch that no longer applies, and
run the tests here and on Linux.

## Changing ScummVM, ScummC or eSpeak NG

Their source trees under `build/src/` are git repositories: the pristine
upstream code is tagged `upstream`, and each file in `patches/` is one commit
on top. To change a patch or add one, amend or add a commit in the tree,
then `tools/export-patches NAME` and `tools/bootstrap --rebuild NAME`.
Commit messages become the patch descriptions, so explain *why*.

## Working on the agent bridge

The engine knows the bridge only as an *observer*: a ScummVM patch adds
`engines/scumm/observer.h`, an interface the engine calls at a few points,
and `tools/bootstrap` links `engine/agent_bridge/` into the tree. After
editing it, `tools/bootstrap --rebuild scummvm` (seconds) and `tools/test`.
Each of the bridge's files says its job at its top.

Sound is mixed by the bridge in stepped sessions: a patch lets the SDL
backend open no audio device, and after each frame the bridge mixes as many
samples as the frame lasts in game time. So sound keeps pace with the game
however fast it is stepped, and the bridge can measure it.

The bridge is a `friend` of `ScummEngine`, so it can read engine state
directly. It is compiled with `-Werror`: ScummVM's own code may warn, the
bridge's may not.

To add a command:

1. Declare it in `agent_bridge_commands.h` (the format is at its top). Its
   description is the command's documentation, printed by `help`: say there
   what it does and what a client must know (limits, errors, when it
   applies). Arguments are checked before the handler runs; an argument of
   kind `object`, `verb`, `var` or `bitvar` takes names in `tools/maniac`
   with no change to the Python.
2. Write the handler in `bridge_commands.cpp`. Input must go through
   `queueAction()`, so it is released one action per frame.
3. Changing what a client must understand? Bump `kBridgeProtocol` and
   `maniac.engine.runtime.bridge.PROTOCOL` together.
4. Cover it in a fixture playtest under `tests/engine/fixtures/`.

## Memory errors

Memory errors in the engine (an overflow corrupting the heap) show up as
crashes now and then, far from their cause. To find them, build the engine a
second time with AddressSanitizer (`tools/bootstrap --rebuild
scummvm_asan`) and run the fixtures on it (`tools/test --asan`): a fixture
fails when its engine log has a report, which names the faulty access and
where the memory came from. Do this after changing the engine patches or the
bridge, and when a test fails only now and then. `MANIAC_ENGINE=scummvm-asan`
makes any `tools/maniac start` use it.

## Troubleshooting

* **Build step failed** – read `build/logs/NAME.log`.
* **Engine exited or crashed** – `tools/maniac log` shows the engine's output
  for the current session. Script errors are reported as fatal events
  instead of opening ScummVM's debugger.
* **Missing host requirements** – `tools/bootstrap` names them.
