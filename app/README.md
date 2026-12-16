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

Its tests are in `tests/`, run by `tools/test` (from `app/`; its top says
how to run some of them). Besides what the server needs, the host needs
`unzip`, and on Linux the headless browser's libraries and a font
(`server/tools/linux.Dockerfile` lists them for Debian).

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
* The page's dependencies are single JavaScript modules, pinned in
  `deps.lock` and loaded as they are: no package manager, no bundler.
* It has its own stack, lockfile, tools and tests here in `app/`, under the
  rules of the [root AGENTS.md](../AGENTS.md).
* The tests run on Node's own test runner, pinned in `deps.lock` like the
  page's dependencies, in two kinds. Most check what the page holds, in
  linkedom's DOM: the views build elements from the server's data, so
  elements are enough, and fast. How the page is drawn (a frame holding a
  drawing, controls lining up), which no DOM without layout can tell, is
  checked in a real browser: Chrome for Testing's headless shell, the one
  official build for every platform the app supports, driven over the
  DevTools protocol by Node's own WebSocket rather than a driver library.
  Those tests measure relations between boxes, never pixels, which differ
  with platforms and fonts. Both run on small projects shaped like the
  server's JSON. A behaviour known to be wrong is a `todo` test, saying
  why, until it is fixed; every change to the app comes with its tests.
