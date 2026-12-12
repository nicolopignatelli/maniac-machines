# SPDX-License-Identifier: GPL-3.0-or-later
"""The Studio's server end to end, over HTTP on 127.0.0.1: an agent works
with the command line, the app follows through live updates, the API
answers, and changes made directly to the files show like the agent's."""

import http.client
import json
import os
import queue
import shutil
import socket
import subprocess
import tempfile
import threading
import time
import unittest
from pathlib import Path

import uvicorn

from maniac.projects.files import CONCEPT, MANIFEST
from maniac.studio.app import create_app
from maniac.toolchain import ROOT

WAIT = 10   # seconds an event may take, at most


def write(path: Path, text: str) -> None:
    """`path` replaced whole, as editors and agents commonly save: so the
    watcher never reads it half written."""
    tmp = path.with_name(f".{path.name}.tmp")
    tmp.write_text(text)
    os.replace(tmp, path)


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class EventStream:
    """A subscription to /api/events/SCOPE, read the way the app reads it, on
    a thread of its own."""

    def __init__(self, port: int, scope: str):
        self.conn = http.client.HTTPConnection("127.0.0.1", port, timeout=WAIT)
        self.conn.request("GET", f"/api/events/{scope}", headers={"Accept": "text/event-stream"})
        self.sock = self.conn.sock
        self.response = self.conn.getresponse()
        self.events: queue.Queue[tuple[str, dict]] = queue.Queue()
        self.thread = threading.Thread(target=self._read, daemon=True)
        self.thread.start()

    def _read(self) -> None:
        name, data = None, []
        try:
            while line := self.response.readline():
                line = line.decode().rstrip("\r\n")
                if line.startswith("event:"):
                    name = line[6:].strip()
                elif line.startswith("data:"):
                    data.append(line[5:].strip())
                elif not line and name:
                    self.events.put((name, json.loads("\n".join(data))))
                    name, data = None, []
        except OSError:
            pass   # closed

    def next(self) -> tuple[str, dict]:
        try:
            return self.events.get(timeout=WAIT)
        except queue.Empty:
            raise AssertionError(f"no event in {WAIT}s") from None

    def close(self) -> None:
        # Hang up, so the reading thread sees the stream end, then close.
        self.sock.shutdown(socket.SHUT_RDWR)
        self.thread.join(WAIT)
        self.conn.close()


class StudioServerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name) / "home"
        app_dir = Path(self.tmp.name) / "app"
        app_dir.mkdir()
        (app_dir / "index.html").write_text("<!DOCTYPE html><title>Studio</title>")
        self.port = free_port()
        config = uvicorn.Config(create_app(self.home, app_dir), host="127.0.0.1", port=self.port,
                                log_level="warning", timeout_graceful_shutdown=1)
        self.server = uvicorn.Server(config)
        self.thread = threading.Thread(target=self.server.run, daemon=True)
        self.thread.start()
        deadline = time.monotonic() + WAIT
        while not self.server.started:
            if time.monotonic() > deadline or not self.thread.is_alive():
                self.fail("the server didn't start")
            time.sleep(0.01)
        self.streams: list[EventStream] = []

    def tearDown(self):
        for stream in self.streams:
            stream.close()
        self.server.should_exit = True
        self.thread.join(WAIT)
        self.tmp.cleanup()

    def subscribe(self, scope: str = "projects") -> EventStream:
        stream = EventStream(self.port, scope)
        self.streams.append(stream)
        return stream

    def get(self, path: str, host: str | None = None) -> tuple[int, bytes]:
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=WAIT)
        try:
            conn.request("GET", path, headers={"Host": host} if host else {})
            response = conn.getresponse()
            return response.status, response.read()
        finally:
            conn.close()

    def create(self, name: str) -> dict:
        """A project, created as an agent does: with the command line."""
        proc = subprocess.run([ROOT / "tools" / "maniac", "projects", "--home", self.home, "create", name],
                              capture_output=True, text=True, timeout=WAIT)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        return json.loads(proc.stdout)["project"]

    def test_a_project_the_agent_creates_shows_in_the_app(self):
        app = self.subscribe()
        self.assertEqual(app.next(), ("projects", {"projects": []}))
        project = self.create("The Lost Lighthouse")
        self.assertEqual(project, {"id": "the-lost-lighthouse", "name": "The Lost Lighthouse"})
        self.assertEqual(app.next(), ("project.added", {"project": project}))
        status, body = self.get("/api/projects")
        self.assertEqual((status, json.loads(body)), (200, [project]))

    def test_a_new_subscriber_starts_from_the_whole_list(self):
        self.create("Night Shift")
        self.assertEqual(self.subscribe().next(),
                         ("projects", {"projects": [{"id": "night-shift", "name": "Night Shift"}]}))

    def test_changes_made_to_the_files_directly_show_too(self):
        app = self.subscribe()
        app.next()
        folder = self.home / "by-hand"
        folder.mkdir()
        self.assertEqual(app.next(), ("project.added",
                                      {"project": {"id": "by-hand", "problem": "project.json is missing"}}))
        (folder / MANIFEST).write_text(json.dumps({"name": "By Hand"}))
        self.assertEqual(app.next(), ("project.changed", {"project": {"id": "by-hand", "name": "By Hand"}}))
        (folder / MANIFEST).write_text(json.dumps({"name": "Renamed"}))
        self.assertEqual(app.next(), ("project.changed", {"project": {"id": "by-hand", "name": "Renamed"}}))
        shutil.rmtree(folder)
        self.assertEqual(app.next(), ("project.removed", {"id": "by-hand"}))

    def test_every_subscriber_gets_every_change(self):
        first, second = self.subscribe(), self.subscribe()
        first.next()
        second.next()
        self.create("Twice")
        added = ("project.added", {"project": {"id": "twice", "name": "Twice"}})
        self.assertEqual((first.next(), second.next()), (added, added))

    def test_the_app_follows_an_open_project_and_its_concept(self):
        self.create("The Lost Lighthouse")
        page = self.subscribe("projects/the-lost-lighthouse")
        project = {"id": "the-lost-lighthouse", "name": "The Lost Lighthouse"}
        self.assertEqual(page.next(), ("project", {"project": project, "concept": None}))
        folder = self.home / "the-lost-lighthouse"
        write(folder / CONCEPT, "# The Lost Lighthouse\n\nA keeper who can't remember.\n")
        concept = {"text": "# The Lost Lighthouse\n\nA keeper who can't remember.\n"}
        self.assertEqual(page.next(), ("concept.changed", {"concept": concept}))
        status, body = self.get("/api/projects/the-lost-lighthouse")
        self.assertEqual((status, json.loads(body)), (200, {"project": project, "concept": concept}))
        write(folder / MANIFEST, json.dumps({"name": "The Found Lighthouse"}))
        self.assertEqual(page.next(), ("project.changed", {"project": {
            "id": "the-lost-lighthouse", "name": "The Found Lighthouse"}}))
        (folder / CONCEPT).unlink()
        self.assertEqual(page.next(), ("concept.changed", {"concept": None}))
        shutil.rmtree(folder)
        self.assertEqual(page.next(), ("project.removed", {"id": "the-lost-lighthouse"}))
        self.create("The Lost Lighthouse")
        self.assertEqual(page.next(), ("project", {"project": project, "concept": None}))

    def test_a_project_is_found_by_its_id_as_it_is(self):
        folder = self.home / "By Hand"
        folder.mkdir(parents=True)
        write(folder / MANIFEST, json.dumps({"name": "By Hand"}))
        expected = {"project": {"id": "By Hand", "name": "By Hand"}, "concept": None}
        self.assertEqual(json.loads(self.get("/api/projects/By%20Hand")[1]), expected)
        self.assertEqual(self.subscribe("projects/By%20Hand").next(), ("project", expected))
        self.assertEqual(self.get("/api/projects/by-hand")[0], 404)

    def test_an_unknown_scope_is_not_found(self):
        self.create("Night Shift")
        for scope in ("nothing", "projects/day-shift", "projects/..", "projects/night-shift/more",
                      "projects/%2E%2E", "projects/.lock"):
            self.assertEqual(self.get(f"/api/events/{scope}")[0], 404, scope)
        for id in ("day-shift", "..", "%2E%2E", ".lock", "AGENTS.md"):
            self.assertEqual(self.get(f"/api/projects/{id}")[0], 404, id)

    def test_the_app_is_served(self):
        self.assertEqual(self.get("/"), (200, b"<!DOCTYPE html><title>Studio</title>"))

    def test_requests_must_name_this_machine(self):
        self.assertEqual(self.get("/api/projects", host="attacker.example")[0], 400)
        self.assertEqual(self.get("/api/projects", host=f"localhost:{self.port}")[0], 200)


if __name__ == "__main__":
    unittest.main()
