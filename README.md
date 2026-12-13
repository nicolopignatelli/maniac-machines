# Maniac Machines

*SCUMM once stood for "Script Creation Utility for Maniac Mansion".
This is the Script Creation Utility for Maniac **Machines**.*

A studio for making **original point-and-click adventure games that run on
the real SCUMM engine**, built together with a coding agent. You work with
the agent of your choice; the Studio gives it the means to write, build, play
and check a game, and gives you a place to see the work and say what you
think of it.

> **Status: early and experimental.** The server works end to end: games
> described in Python, with art, walkboxes, fonts, sound and music generated
> from code, compiled to SCUMM v6, played and verified headless through our
> own ScummVM. The Studio's home, server and app have just begun: an agent
> starts a game with the user, guided by the Studio's skills, writes it
> into the project's places, checks it with the Studio's command line, and
> the app shows it, live.

## The pieces

| Path | What it is |
|---|---|
| [`server/`](server/README.md) | The headless Studio: its home (where projects live and agents work, with a command line), its server (the app's backend), the toolchain (ScummC, ScummVM with an agent bridge, eSpeak NG), the SDK games are written with, the build, the solver and the runtime that plays games. |
| [`app/`](app/README.md) | The Studio's GUI, where you see the game in progress and give feedback. It talks to the server only through the server's API. |

Each piece has its own stack, dependencies, tools and tests, and its own
README to start from.

Maniac Machines is not affiliated with or endorsed by LucasArts, Disney or
the ScummVM project. Games made with it should be original works.

## License

[GPL-3.0-or-later](LICENSE). The engine-side code must be, since it is
compiled into ScummVM; the rest of the repository uses the same license for
simplicity.
