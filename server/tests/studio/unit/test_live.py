# SPDX-License-Identifier: GPL-3.0-or-later
"""Live updates on their own, with a scope of the test's making: scopes are
found by name, watched while subscribed and dropped after, and every
subscriber gets the state, then its changes."""

import asyncio
import tempfile
import unittest
from pathlib import Path

from maniac.studio.live import Live

WAIT = 10   # seconds an event may take, at most


class Names:
    """The names of the files in a folder."""

    def __init__(self, folder: Path):
        self.folder = folder

    def watched(self) -> list[Path]:
        return [self.folder]

    def state(self) -> list[str]:
        return sorted(p.name for p in self.folder.iterdir())

    def snapshot(self, state: list[str]) -> tuple[str, dict]:
        return "names", {"names": state}

    def changes(self, before: list[str], after: list[str]) -> list[tuple[str, dict]]:
        return [] if before == after else [self.snapshot(after)]


class LiveTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.folder = Path(self.tmp.name)
        self.found: list[str] = []
        self.live = Live(self.find)

    async def asyncTearDown(self):
        await self.live.close()
        self.tmp.cleanup()

    def find(self, name: str) -> Names | None:
        self.found.append(name)
        return Names(self.folder) if name == "names" else None

    async def next(self, queue: asyncio.Queue) -> tuple[str, dict]:
        return await asyncio.wait_for(queue.get(), WAIT)

    async def test_an_unknown_scope_cant_be_subscribed_to(self):
        self.assertNotIn("nothing", self.live)
        with self.assertRaises(LookupError):
            async with self.live.subscribe("nothing"):
                pass

    async def test_subscribers_get_the_state_then_its_changes(self):
        (self.folder / "a").write_text("")
        async with self.live.subscribe("names") as first, self.live.subscribe("names") as second:
            self.assertEqual(await self.next(first), ("names", {"names": ["a"]}))
            self.assertEqual(await self.next(second), ("names", {"names": ["a"]}))
            (self.folder / "b").write_text("")
            self.assertEqual(await self.next(first), ("names", {"names": ["a", "b"]}))
            self.assertEqual(await self.next(second), ("names", {"names": ["a", "b"]}))

    async def test_a_scope_is_kept_while_subscribed_and_found_again_after(self):
        async with self.live.subscribe("names"), self.live.subscribe("names"):
            pass
        self.assertEqual(self.found, ["names"])
        async with self.live.subscribe("names") as queue:
            self.assertEqual(await self.next(queue), ("names", {"names": []}))
        self.assertEqual(self.found, ["names", "names"])


if __name__ == "__main__":
    unittest.main()
