# SPDX-License-Identifier: GPL-3.0-or-later
"""Client for the agent bridge compiled into our ScummVM build.

Protocol: one text command per line to the socket, one JSON object per line
back. Lines with an "event" key (hello, fatal) are unsolicited notifications;
everything else is the reply to the oldest outstanding command. The engine
sends its strings as bytes (each byte a JSON \\u00XX escape): files' paths in
UTF-8, the game's text in the Studio's code page
(maniac.engine.resources.text); the client reads each as what it is.
"""

from __future__ import annotations

import json
import socket
import time

from ..resources import text as code_page

# The protocol this client speaks; the engine says which it speaks in `hello`.
PROTOCOL = 11


def quote(arg: str) -> str:
    """`arg` as one argument of a bridge command: in double quotes, which the
    bridge reads as one word whatever spaces it holds (it knows no other
    quoting, and no escapes). Raises ValueError for an argument holding a
    double quote."""
    if '"' in arg:
        raise ValueError(f"a bridge argument can't hold a double quote: {arg!r}")
    return f'"{arg}"'


# The fields whose strings are files' paths; every other string is the game's text.
PATH_FIELDS = frozenset({"path", "file"})


def _read_strings(value, key: str | None = None):
    """`value`, from the engine's JSON, with each string read from the bytes
    it stands for: a path (a field in PATH_FIELDS) as UTF-8, the rest in the
    code page."""
    if isinstance(value, str):
        data = value.encode("latin-1", "replace")
        return data.decode("utf-8", "replace") if key in PATH_FIELDS else code_page.decode(data)
    if isinstance(value, list):
        return [_read_strings(v, key) for v in value]
    if isinstance(value, dict):
        return {k: _read_strings(v, k) for k, v in value.items()}
    return value


class BridgeError(RuntimeError):
    pass


class EngineFatal(BridgeError):
    """The engine hit error() and is terminating."""


class Bridge:
    def __init__(self, path: str, timeout: float = 120.0):
        self.path = path
        self.timeout = timeout
        self.sock: socket.socket | None = None
        self._buf = b""
        self.hello: dict | None = None
        self.notifications: list[dict] = []

    # -- connection -----------------------------------------------------------
    def connect(self, wait: float = 15.0) -> Bridge:
        deadline = time.monotonic() + wait
        last_err: Exception | None = None
        while time.monotonic() < deadline:
            try:
                s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
                s.settimeout(self.timeout)
                s.connect(self.path)
                self.sock = s
                self.hello = self._read_line()
                self._check_protocol()
                return self
            except (FileNotFoundError, ConnectionRefusedError) as e:
                last_err = e
                time.sleep(0.05)
        raise BridgeError(f"cannot connect to bridge at {self.path}: {last_err}")

    def _check_protocol(self) -> None:
        got = (self.hello or {}).get("protocol")
        if got != PROTOCOL:
            self.close()
            raise BridgeError(f"the engine speaks bridge protocol {got}, this server {PROTOCOL}: rebuild the "
                              "engine (tools/bootstrap --rebuild scummvm) and restart the session")

    def close(self) -> None:
        if self.sock:
            self.sock.close()
            self.sock = None

    def __enter__(self):
        return self

    def __exit__(self, *_exc):
        self.close()

    # -- I/O --------------------------------------------------------------------
    def _read_line(self) -> dict:
        assert self.sock
        while b"\n" not in self._buf:
            try:
                chunk = self.sock.recv(65536)
            except TimeoutError:
                raise BridgeError(f"timed out after {self.timeout}s waiting for the engine") from None
            if not chunk:
                raise BridgeError("engine closed the connection (crashed or quit; see `maniac log`)")
            self._buf += chunk
        line, self._buf = self._buf.split(b"\n", 1)
        return _read_strings(json.loads(line))

    def command(self, line: str) -> dict:
        """Send one command and return its reply (raises on ok=false)."""
        reply = self.raw(line)
        if not reply.get("ok"):
            if reply.get("fatal"):
                raise EngineFatal(reply.get("error", "fatal engine error"))
            raise BridgeError(reply.get("error", "command failed"))
        return reply

    def raw(self, line: str) -> dict:
        """Send one command and return the reply as-is (ok may be false)."""
        if "\n" in line:
            raise ValueError("one command per call")
        assert self.sock, "not connected"
        self.sock.sendall(line.encode() + b"\n")
        while True:
            msg = self._read_line()
            if "event" in msg:
                self.notifications.append(msg)
                if msg["event"] == "fatal":
                    raise EngineFatal(msg.get("error", "fatal engine error"))
                continue
            return msg

    # -- conveniences -----------------------------------------------------------
    def step(self, frames: int = 1) -> dict:
        return self.command(f"step {int(frames)}")

    def wait_idle(self, max_frames: int = 600) -> bool:
        return bool(self.command(f"wait_idle {int(max_frames)}").get("idle"))

    def state(self) -> dict:
        return self.command("state")

    def events(self) -> list[dict]:
        return self.command("events")["events"]

    def screenshot(self, path: str) -> str:
        return self.command(f'screenshot "{path}"')["path"]
