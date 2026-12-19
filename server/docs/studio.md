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
starts their agent there. The server links into it what agents need from
the Studio (`src/maniac/studio/home.py`): its guide, its command line, the
schemas of what a project holds and its skills, the workflows that lead the
user through making a game. So any agent finds them where it starts. The
guide is written for agents: read [server/home/AGENTS.md](../home/AGENTS.md)
as the agent does.

## Projects

A project is one game, a folder of the home named after its codename, not
its title (`src/maniac/projects/model.py` says why). Agents make a project by
making its folder; its files are read in `files.py`, its use cases are in
`services.py`, and the command line and the API are thin layers over them.

What is in a project has known parts, each optional: a project can be
incomplete at any time, and the work can start anywhere, from whatever the
user brings. The Studio enforces the shape of what is there, not the order
it is made in. Each part has a schema (`home/schemas/`), which agents read
and `maniac check` checks against. The parts are listed in the
guide for agents.

The files a project's data holds by their path (its images) are its assets,
all in its `assets/` folder, each a file or a folder of files. The Studio
checks only that each is there and that nothing is there that no field
holds: how they are laid out is the agent's, by a method (the `assets`
skill) rather than a fixed scheme, so that the layout can follow kinds of
asset the Studio doesn't know yet.

A chapter's puzzles are designed as what each needs and what it makes so
or no longer so (items held, places open, characters there, facts true,
verbs the player has),
not as arrows drawn between them: a puzzle comes after whatever gives what
it needs, so the chart can't disagree with the design. That makes the
design something the Studio can play: `src/maniac/projects/puzzles.py`
tries every order the puzzles can be solved in, chapter after chapter, as
the solver does with a built game, so a puzzle needing what nothing gives
in time and an order of play that strands the player are problems while
they are cheap to fix. The same play gives the map the app shows and
`maniac puzzles` prints, so the director and the agent see one map.

How a game is played is the director's to decide, never the Studio's:
what the model would otherwise take for granted (whom the player can play,
and when; which items the protagonists hold in common; whether an event's
delay runs during conversations) is something the project says, on what it
qualifies, and the check asks for it once the game needs it. The model has no special cases
for how many protagonists a game has: every action has someone doing it
and everything held someone holding it, so a second protagonist needs
nothing new.

A game's verbs are its own (`verbs.json`), never a list the Studio fixes:
which actions a game offers is a design decision, game by game. A verb the
player has is one more thing that can be so, so verbs that come later in
the game or are taken away need nothing new: the puzzles' play follows them
as it follows items. A puzzle says how it is solved as the sentence the
player says to the game (a verb done to a spot or to a carried item), and
needs that verb.

A room's layout is its geometry before any art, and it follows SCUMM's own
room model (walk boxes, layers in front of actors, objects with a stand
point and states, named points, rooms with no floor), so that whatever a
SCUMM room can be, a layout can say: the schema describes, it doesn't
narrow the games. Positions are proportions of the room rather than pixels,
so a layout doesn't depend on the game's screen. `src/maniac/projects/layout.py`
checks only what leaves a room broken; how a room is composed is taught in
the `rooms` skill, and `maniac layout` draws a layout for agents, who can't
place what they can't see.

## Benches

The design says what the game is; benches implement it, one aspect at a
time. A bench is a project's game focused on one aspect (its interface, a
character, a room), a folder under `benches/` that the engine builds and
runs like any game, with a script that drives it and captures what the
aspect looks like. Three decisions shape it:

* **The game sources the benches.** A bench holds the aspect's real
  implementation, not a sketch of it: when the game is put together it uses
  what each bench implements, so what the director approves in the app is
  what the compiled game runs.
* **The engine is the judge.** Captures come from the engine running the
  bench in a stepped session, frame by frame, so a run gives the same
  captures every time and they always match the code. Nothing in the Studio
  describes an implementation in data of its own: what a bench shows is what
  the engine drew and reported.
* **Each aspect is captured and shown its own way.** An aspect has capture
  types of its own (an interface's states, with every verb slot the engine
  reports) and a screen of its own in the app; a new aspect brings both.

How: `maniac.benches` (`maniac bench --help`); what a bench's code may use:
`maniac.sdk` (`maniac sdk`).

## The server

`src/maniac/studio/app.py` puts it together: the app's files, each domain's
API (`routes.py`) and its scopes of live updates (`events.py`).

## Live updates

The app keeps what it shows fresh by subscribing to a scope: it gets the
scope's whole state, then an event per change. A scope is watched only while
someone subscribes. How: `src/maniac/studio/live.py`. Which scopes there
are and their events: each domain's `events.py`.
