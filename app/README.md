# Maniac Machines app

The Studio's GUI: where you see the game in progress, play it, and give
feedback that the agent picks up. The agent itself is whichever coding agent
you use; the app doesn't embed one.

**Just begun.** For now it lists your projects and shows what each one
holds, domain by domain, fresh while the agent works.

It is a web page, served by the Studio's server. Plain HTML, CSS and
JavaScript modules in `src/`, with no build step. To run it:

```sh
tools/bootstrap     # from app/, once and after deps.lock changes: vendors the dependencies
```

then `tools/maniac serve` in `server/`, open <http://127.0.0.1:8641/>, and
start your agent in the Studio's home (`~/Maniac Machines`).

## What is decided

* The app talks to the server only through the server's API
  ([server/docs/studio.md](../server/docs/studio.md)), never its internals or
  its files directly. What the app needs that the API lacks is added to the
  server first, with the server's tests. The API gives data, not
  presentation: how things look (Markdown rendered, say) is the app's.
* What it shows stays fresh: it subscribes to the server's live updates
  rather than asking again.
* Its pages are addressed by the fragment (`#/projects/ID`), so the server
  knows nothing of them.
* Dependencies are single JavaScript modules, pinned in `deps.lock` and
  loaded as they are: no package manager, no bundler.
* It has its own stack, lockfile, tools and tests here in `app/`, under the
  rules of the [root AGENTS.md](../AGENTS.md). It has no tests of its own
  yet; the server's tests cover what it relies on.
