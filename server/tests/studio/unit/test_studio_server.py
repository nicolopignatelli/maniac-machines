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
import tempfile
import threading
import time
import unittest
from pathlib import Path

import uvicorn

from maniac.benches.records import Bench
from maniac.benches.run import run
from maniac.studio.app import create_app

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
        status, _, body = self.request(path, {"Host": host} if host else {})
        return status, body

    def request(self, path: str, headers: dict) -> tuple[int, http.client.HTTPMessage, bytes]:
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=WAIT)
        try:
            conn.request("GET", path, headers=headers)
            response = conn.getresponse()
            return response.status, response.headers, response.read()
        finally:
            conn.close()

    def create(self, codename: str) -> Path:
        """A project, made as an agent makes it: its folder, in the home."""
        folder = self.home / codename
        folder.mkdir()
        return folder

    def test_a_project_the_agent_makes_shows_in_the_app(self):
        app = self.subscribe()
        self.assertEqual(app.next(), ("projects", {"projects": []}))
        self.create("the-lost-lighthouse")
        project = {"id": "the-lost-lighthouse", "title": None}
        self.assertEqual(app.next(), ("project.added", {"project": project}))
        status, body = self.get("/api/projects")
        self.assertEqual((status, json.loads(body)), (200, [project]))

    def test_a_new_subscriber_starts_from_the_whole_list(self):
        self.create("night-shift")
        self.assertEqual(self.subscribe().next(),
                         ("projects", {"projects": [{"id": "night-shift", "title": None}]}))

    def test_a_projects_title_shows_as_its_core_gets_one(self):
        app = self.subscribe()
        app.next()
        folder = self.create("by-hand")
        self.assertEqual(app.next(), ("project.added", {"project": {"id": "by-hand", "title": None}}))
        write(folder / "core.json", json.dumps({"title": "By Hand"}))
        self.assertEqual(app.next(), ("project.changed", {"project": {"id": "by-hand", "title": "By Hand"}}))
        write(folder / "core.json", json.dumps({"title": "Renamed"}))
        self.assertEqual(app.next(), ("project.changed", {"project": {"id": "by-hand", "title": "Renamed"}}))
        shutil.rmtree(folder)
        self.assertEqual(app.next(), ("project.removed", {"id": "by-hand"}))

    def test_every_subscriber_gets_every_change(self):
        first, second = self.subscribe(), self.subscribe()
        first.next()
        second.next()
        self.create("twice")
        added = ("project.added", {"project": {"id": "twice", "title": None}})
        self.assertEqual((first.next(), second.next()), (added, added))

    def test_the_app_follows_an_open_project_and_its_files(self):
        folder = self.create("the-lost-lighthouse")
        page = self.subscribe("projects/the-lost-lighthouse")
        project = {"id": "the-lost-lighthouse", "title": None}
        self.assertEqual(page.next(), ("project", {"project": project, "files": {}, "assets": {},
                                                   "puzzles": {"chapters": []}, "benches": {}}))
        write(folder / "core.json", json.dumps({"premise": "A keeper who can't remember."}))
        core = {"part": "core", "data": {"premise": "A keeper who can't remember."}}
        self.assertEqual(page.next(), ("file.changed", {"path": "core.json", "file": core}))
        (folder / "characters").mkdir()
        write(folder / "characters" / "ada.json", json.dumps({"name": "Ada"}))
        self.assertEqual(page.next(), ("file.changed", {"path": "characters/ada.json", "file": {
            "part": "character", "data": {"name": "Ada"}}}))
        write(folder / "characters" / "ada.json", json.dumps({"name": ""}))
        broken = {"part": "character",
                  "problem": "characters/ada.json: name must be longer than or equal to 1 characters"}
        self.assertEqual(page.next(), ("file.changed", {"path": "characters/ada.json", "file": broken}))
        status, body = self.get("/api/projects/the-lost-lighthouse")
        self.assertEqual((status, json.loads(body)), (200, {"project": project, "files": {
            "core.json": core, "characters/ada.json": broken}, "assets": {},
            "puzzles": {"chapters": []}, "benches": {}}))
        (folder / "assets" / "core").mkdir(parents=True)
        write(folder / "assets" / "core" / "cover.png", "a picture")
        event, data = page.next()
        self.assertEqual((event, data["path"]), ("asset.changed", "assets/core/cover.png"))
        version = data["version"]
        self.assertEqual(self.get("/api/projects/the-lost-lighthouse/assets/core/cover.png")[:2],
                         (200, b"a picture"))
        write(folder / "assets" / "core" / "cover.png", "another picture")
        event, data = page.next()
        self.assertEqual((event, data["path"]), ("asset.changed", "assets/core/cover.png"))
        self.assertNotEqual(data["version"], version)
        (folder / "assets" / "core" / "cover.png").unlink()
        self.assertEqual(page.next(), ("asset.changed", {"path": "assets/core/cover.png", "version": None}))
        self.assertEqual(self.get("/api/projects/the-lost-lighthouse/assets/core/cover.png")[0], 404)
        titled = {"title": "The Found Lighthouse", **core["data"]}
        write(folder / "core.json", json.dumps(titled))
        self.assertEqual(page.next(), ("project.changed", {"project": {
            "id": "the-lost-lighthouse", "title": "The Found Lighthouse"}}))
        self.assertEqual(page.next(), ("file.changed", {"path": "core.json", "file": {
            "part": "core", "data": titled}}))
        (folder / "core.json").unlink()
        self.assertEqual(page.next(), ("project.changed", {"project": project}))
        self.assertEqual(page.next(), ("file.changed", {"path": "core.json", "file": None}))
        shutil.rmtree(folder)
        self.assertEqual(page.next(), ("project.removed", {"id": "the-lost-lighthouse"}))
        self.create("the-lost-lighthouse")
        self.assertEqual(page.next(), ("project", {"project": project, "files": {}, "assets": {},
                                                   "puzzles": {"chapters": []}, "benches": {}}))

    def test_a_project_is_found_by_its_id_as_it_is(self):
        self.create("By Hand")
        expected = {"project": {"id": "By Hand", "title": None}, "files": {}, "assets": {}, "puzzles": {"chapters": []},
                    "benches": {}}
        self.assertEqual(json.loads(self.get("/api/projects/By%20Hand")[1]), expected)
        self.assertEqual(self.subscribe("projects/By%20Hand").next(), ("project", expected))
        self.assertEqual(self.get("/api/projects/by-hand")[0], 404)

    def test_an_unknown_scope_is_not_found(self):
        self.create("night-shift")
        (self.home / ".git").mkdir()
        for scope in ("nothing", "projects/day-shift", "projects/..", "projects/night-shift/more",
                      "projects/%2E%2E", "projects/.git"):
            self.assertEqual(self.get(f"/api/events/{scope}")[0], 404, scope)
        for id in ("day-shift", "..", "%2E%2E", ".git", "AGENTS.md"):
            self.assertEqual(self.get(f"/api/projects/{id}")[0], 404, id)

    def test_a_projects_benches_and_their_captures(self):
        folder = self.create("bench-test")
        bench = folder / "benches" / "interface"
        bench.mkdir(parents=True)
        (bench / "script.txt").write_text("wait_idle 300\n")
        page = self.subscribe("projects/bench-test")
        first = page.next()[1]
        self.assertEqual(first["benches"], {"interface": {"aspect": "interface", "subject": None, "record": None,
                                                          "outdated": False}})
        # A run the bench can't build leaves a record saying why, and the app hears of it.
        record = run(Bench(folder, "interface"))
        self.assertIn("problem", record, record)
        self.assertTrue(record["problem"].startswith("the bench doesn't build"), record["problem"])
        self.assertEqual(record["captures"], [])
        event = page.next()
        while event[0] != "benches.changed":
            event = page.next()
        self.assertEqual(event[1]["benches"]["interface"]["record"]["problem"], record["problem"])

    def test_capture_files_are_those_a_record_names(self):
        folder = self.create("bench-files")
        (folder / "benches" / "interface").mkdir(parents=True)
        (folder / "benches" / "interface" / "script.txt").write_text("")
        out = folder / "build" / "benches" / "interface"
        out.mkdir(parents=True)
        (out / "state-idle.png").write_bytes(b"\x89PNG")
        (out / "run.log").write_text("built")
        (out / "captures.json").write_text(json.dumps({"captures": [{"type": "state", "name": "Idle",
                                                                     "image": "state-idle.png"}]}))
        status, body = self.get("/api/projects/bench-files/captures/interface/state-idle.png")
        self.assertEqual((status, body), (200, b"\x89PNG"))
        self.assertEqual(self.get("/api/projects/bench-files/captures/interface/run.log")[0], 404)
        self.assertEqual(self.get("/api/projects/bench-files/captures/sound/state-idle.png")[0], 404)

    def test_the_app_is_served(self):
        self.assertEqual(self.get("/"), (200, b"<!DOCTYPE html><title>Studio</title>"))

    def test_browsers_check_the_apps_files_before_using_their_copies(self):
        status, headers, _ = self.request("/index.html", {})
        self.assertEqual((status, headers["Cache-Control"]), (200, "no-cache"))
        status, headers, _ = self.request("/index.html", {"If-None-Match": headers["ETag"]})
        self.assertEqual((status, headers["Cache-Control"]), (304, "no-cache"))

    def test_requests_must_name_this_machine(self):
        self.assertEqual(self.get("/api/projects", host="attacker.example")[0], 400)
        self.assertEqual(self.get("/api/projects", host=f"localhost:{self.port}")[0], 200)


if __name__ == "__main__":
    unittest.main()
