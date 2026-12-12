# The Studio

The Studio is two things on the user's machine: its **home**, the folder
where the projects live and where the user's agent works, and its
**server**, one process that is the app's backend.

```sh
tools/maniac serve          # the app at http://127.0.0.1:8641/; links the home; until interrupted
tools/maniac serve --home DIR --port N
```

Agents don't use the server. They work on the files in the home, with the
command line where rules must hold. The server watches the files, so the
app shows the agent's work as it happens.

## The home

One folder holds every project: `~/Maniac Machines`, or `$MANIAC_HOME`, or
`--home`. The user starts their agent there.

```
~/Maniac Machines/
  AGENTS.md     -> server/home/AGENTS.md    the guide to working in the Studio
  maniac        -> server/tools/maniac      the command line
  the-lost-lighthouse/
    project.json      {"name": "The Lost Lighthouse"}
```

The two links are how the agent learns the Studio and reaches its command
line, whichever agent it is. The guide is written for agents, so read
`server/home/AGENTS.md` as the agent does. `maniac serve` makes the links
(`src/maniac/studio/home.py`) and mends them when the checkout has moved. A
file of the same name that is not a link is left alone and reported. Run
through the home's link, the command line acts on that home, whatever
`$MANIAC_HOME` says. That is why `tools/maniac` follows links to find the
repository.

## Projects

A project is one game: a folder of the home, named after the project's id,
with a manifest. Its name is unique, ignoring case. Its id is the name in
lowercase ASCII words joined by `-`, numbered if taken (`night-shift-2`),
and it never changes, so a project can be renamed without moving it. Every
folder of the home is a project (hidden ones aside); one whose manifest is
missing or unreadable is listed as broken, with what is wrong.

| Use case | Command line (agents) | API (the app) |
|---|---|---|
| List the projects | `maniac projects list` | `GET /api/projects` |
| Create a project | `maniac projects create NAME` | none: the agent creates |

The use cases are `src/maniac/projects/services.py`; the command line and
the API are thin layers over them. Creating takes the home's lock
(`.lock`, `flock`), so the rules hold between the server, any number of
command lines and their threads. The Studio writes its files whole: written
aside under a hidden name, then renamed, so a watcher never sees a
half-made project.

## The server

| Path | What |
|---|---|
| `/` | The app (`app/src/` in the repository). |
| `/api/...` | The domains' HTTP APIs. |
| `/api/events/SCOPE` | Live updates of a scope, as Server-Sent Events. |

It listens on 127.0.0.1 only and answers only requests that name this
machine (`127.0.0.1` or `localhost`), so a web page elsewhere can't reach it
through a name of its own (DNS rebinding).

The code is `src/maniac/studio/`: `app.py` puts the pieces together and
`live.py` keeps scopes fresh. Each domain brings its own pieces, as
`src/maniac/projects/` does: `routes.py` for the API and `events.py` for its
scope, over its `services.py`.

## Live updates

The app keeps what it shows fresh by subscribing to a scope. It gets the
scope's whole state first, then an event per change. The files are the
truth: while a scope has subscribers, the server watches the folders it
names and turns what changed into events. So a change shows however it is
made: by the command line, by an agent or a person editing files directly,
or by git. When the folders to watch change (a project added), the watch
starts again on the new ones.

The state is read again on each batch of changes and, when there are none,
every second. Some changes produce no notification: those made while a
watch was starting again (inotify, on Linux, reports only changes after a
watch began), or any a notification missed. They still show within a
second. A scope nobody subscribes to is not watched.

The `projects` scope watches the home and each project's folder (not their
subfolders):

| Event | Data |
|---|---|
| `projects` | `{"projects": [PROJECT, ...]}`, first, by name, broken ones last |
| `project.added` | `{"project": PROJECT}` |
| `project.changed` | `{"project": PROJECT}`: renamed, broken or mended |
| `project.removed` | `{"id": ID}` |

`PROJECT` is `{"id", "name"}`, or `{"id", "problem"}` for a broken one.
A client that reconnects gets the whole state again.
