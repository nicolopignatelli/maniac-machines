# Maniac Machines app

The Studio's GUI: where you see the game in progress, play it, and give
feedback that the agent picks up. The agent itself is whichever coding agent
you use; the app doesn't embed one.

**Not started.** Its stack (a web app or a native one) is still to be chosen.

What is decided:

* The app talks to the server only through the server's API, never its
  internals or its files directly. What the app needs that the API lacks is
  added to the server first, with the server's tests.
* It has its own stack, lockfile, tools and tests here in `app/`, under the
  rules of the [root AGENTS.md](../AGENTS.md).
