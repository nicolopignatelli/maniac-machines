# SPDX-License-Identifier: GPL-3.0-or-later
"""Live updates: what a client shows stays fresh while the agent works.

A client subscribes to a scope by name, such as "projects", the list of
projects, or "projects/ID", one project. It gets the scope's whole state
first, then an event for each change. A scope is found by its name when the
first client subscribes to it (the domains say which names there are), and
dropped when the last one leaves. The files are the truth: a scope's state is
read from them, and while anyone subscribes to it the folders the scope names
are watched, so a change shows however it is made (through the Studio's
tools, by an agent or a person editing files directly, by git). When the
folders it names change (a project added, say) the watch starts again on the
new ones.

The state is read again on each batch of changes, and also every CHECK
seconds without any: so once a watch is up the state is read at least once,
catching what changed while the watch was starting again (which no
notification reports: inotify, on Linux, tells only of changes after a watch
began), and whatever a notification may have missed.

A scope (see maniac.projects.events for one) provides:

    watched()                 the folders to watch, each without its subfolders
    state()                   its state, read from the files
    snapshot(state)           the event a new subscriber gets first
    changes(before, after)    the events from one state to the next

An event is a name and JSON data, sent to the client as a Server-Sent Event.
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
from collections.abc import AsyncGenerator, Callable
from pathlib import Path
from typing import Any, Protocol

from watchfiles import awatch

log = logging.getLogger(__name__)

type Event = tuple[str, dict]
CHECK = 1.0   # seconds without changes after which the state is read anyway
RETRY = 0.5   # seconds before watching again after the watch failed


class Scope(Protocol):
    def watched(self) -> list[Path]: ...
    def state(self) -> Any: ...
    def snapshot(self, state: Any) -> Event: ...
    def changes(self, before: Any, after: Any) -> list[Event]: ...


class Live:
    def __init__(self, find: Callable[[str], Scope | None]):
        """`find` gives the scope called a name, or None if there is none."""
        self._find = find
        self._watched: dict[str, _Watched] = {}

    def __contains__(self, scope: str) -> bool:
        return scope in self._watched or self._find(scope) is not None

    @contextlib.asynccontextmanager
    async def subscribe(self, scope: str) -> AsyncGenerator[asyncio.Queue[Event]]:
        """A queue with the scope's snapshot, then its events, for as long
        as the context lasts. LookupError if there is no such scope."""
        watched = self._watched.get(scope)
        if watched is None:
            found = self._find(scope)
            if found is None:
                raise LookupError(f"no scope {scope!r}")
            watched = self._watched[scope] = _Watched(scope, found)
        queue = asyncio.Queue[Event]()
        watched.add(queue)
        try:
            yield queue
        finally:
            watched.remove(queue)
            if not watched.subscribers:
                del self._watched[scope]

    async def close(self) -> None:
        for watched in list(self._watched.values()):
            await watched.stop()


class _Watched:
    """One scope, its subscribers and, while it has any, the watch of its
    folders. Runs on the event loop, so the state a subscriber starts from
    and the events after it follow each other without gaps."""

    def __init__(self, name: str, scope: Scope):
        self.name, self.scope = name, scope
        self.subscribers: set[asyncio.Queue[Event]] = set()
        self.state: Any = None
        self.task: asyncio.Task | None = None

    def add(self, queue: asyncio.Queue[Event]) -> None:
        if self.task is None:
            self.state = self.scope.state()
            self.task = asyncio.create_task(self._watch(), name=f"watch {self.name}")
        self.subscribers.add(queue)
        queue.put_nowait(self.scope.snapshot(self.state))

    def remove(self, queue: asyncio.Queue[Event]) -> None:
        self.subscribers.discard(queue)
        if not self.subscribers and self.task is not None:
            self.task.cancel()
            self.task = None

    async def stop(self) -> None:
        task, self.task = self.task, None
        if task is not None:
            task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await task

    def _refresh(self) -> None:
        state = self.scope.state()
        events = self.scope.changes(self.state, state)
        self.state = state
        for queue in self.subscribers:
            for event in events:
                queue.put_nowait(event)

    async def _watch(self) -> None:
        while True:
            folders = self.scope.watched()
            try:
                batches = awatch(*folders, recursive=False, watch_filter=None,
                                 rust_timeout=int(CHECK * 1000), yield_on_timeout=True)
                async with contextlib.aclosing(batches):
                    async for _ in batches:   # changes, or none for CHECK seconds: the watch is up
                        self._refresh()
                        if self.scope.watched() != folders:
                            break
            except Exception:
                # Typically a folder gone between listing and watching it.
                log.warning("watching %s failed; watching again", self.name, exc_info=True)
                await asyncio.sleep(RETRY)
