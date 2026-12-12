# The Studio

The Studio is two things on the user's machine: its **home**, the folder
where the projects live and where the user's agent works, and its
**server**, one process that is the app's backend (`tools/maniac serve`).

Agents don't use the server. They work on the files in the home, with the
command line where rules must hold. The files are the truth: the server
watches them, so the app shows the agent's work as it happens, however it
was made (the command line, an editor, git).

## The home

One folder holds every project (which one: `tools/maniac --help`). The user
starts their agent there. The server links the Studio's guide for agents and
its command line into it (`src/maniac/studio/home.py`), so any agent learns
the Studio and reaches its commands from where it starts. The guide is
written for agents: read [server/home/AGENTS.md](../home/AGENTS.md) as the
agent does.

## Projects

A project is one game, a folder of the home. Its rules (names, ids, broken
projects) are in `src/maniac/projects/model.py`, its files in `files.py`,
its use cases in `services.py`: the command line and the API are thin layers
over them.

What is in a project has known places, each optional: a project can be
incomplete at any time, and the work can start anywhere, from whatever the
user brings. The Studio enforces the shape of what is there, not the order
it is made in. The places are listed in the guide for agents.

## The server

`src/maniac/studio/app.py` puts it together: the app's files, each domain's
API (`routes.py`) and its scopes of live updates (`events.py`).

## Live updates

The app keeps what it shows fresh by subscribing to a scope: it gets the
scope's whole state, then an event per change. A scope is watched only while
someone subscribes. How: `src/maniac/studio/live.py`. Which scopes there
are and their events: each domain's `events.py`.
