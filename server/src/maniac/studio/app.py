# SPDX-License-Identifier: GPL-3.0-or-later
"""The Studio's HTTP server, the app's backend, on this machine only
(127.0.0.1):

    /api/...                the domains' APIs (maniac.projects.routes, ...)
    /api/events/SCOPE       live updates of a scope ("projects", "projects/ID", ...),
                            as Server-Sent Events (live.py)
    /                       the app's files (app/src/ in the repository)

Agents don't use it: they work on the files in the Studio's home (home.py),
with the command line.
"""

from __future__ import annotations

import json
import sys
from contextlib import asynccontextmanager
from pathlib import Path

import uvicorn
from sse_starlette import EventSourceResponse
from starlette.applications import Starlette
from starlette.middleware import Middleware
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import BaseRoute, Mount, Route
from starlette.staticfiles import StaticFiles

from ..projects import events as projects_events
from ..projects import routes as projects_routes
from ..projects.files import ProjectFiles
from ..toolchain import ROOT
from . import home as studio_home
from .live import Live

HOST = "127.0.0.1"
PORT = 8641
APP = ROOT.parent / "app" / "src"
# Requests must name this machine: a web page elsewhere can't reach the
# server through a name of its own that resolves here (DNS rebinding).
LOCAL_HOSTS = ["127.0.0.1", "localhost"]


class AppFiles(StaticFiles):
    """The app's files, which browsers must check with the server before
    using a copy they keep ("no-cache", against the ETag): a page that mixed
    the modules of two versions of the app would break."""

    def file_response(self, *args, **kwargs):
        response = super().file_response(*args, **kwargs)
        response.headers["Cache-Control"] = "no-cache"
        return response


def create_app(home: Path, app_dir: Path = APP) -> Starlette:
    home.mkdir(parents=True, exist_ok=True)
    files = ProjectFiles(home)
    live = Live(lambda name: projects_events.scope(files, name))

    async def events(request: Request):
        scope = request.path_params["scope"]
        if scope not in live:
            return JSONResponse({"error": f"no scope {scope!r}"}, status_code=404)

        async def stream():
            try:
                async with live.subscribe(scope) as queue:
                    while True:
                        name, data = await queue.get()
                        yield {"event": name, "data": json.dumps(data, ensure_ascii=False)}
            except LookupError:
                return   # gone since it was found: the client finds out when it reconnects

        return EventSourceResponse(stream())

    @asynccontextmanager
    async def lifespan(app: Starlette):
        try:
            yield
        finally:
            await live.close()

    routes: list[BaseRoute] = [
        *projects_routes.routes(files),
        Route("/api/events/{scope:path}", events),
        Mount("/", AppFiles(directory=app_dir, html=True)),
    ]
    return Starlette(routes=routes, lifespan=lifespan,
                     middleware=[Middleware(TrustedHostMiddleware, allowed_hosts=LOCAL_HOSTS)])


def serve(home: Path, port: int = PORT, app_dir: Path = APP) -> None:
    for problem in studio_home.link(home):
        print(f"warning: {problem}", file=sys.stderr, flush=True)
    print(f"Maniac Machines Studio: the app at http://{HOST}:{port}/\n"
          f"Projects are in {home}: start your agent there.", flush=True)
    uvicorn.run(create_app(home, app_dir), host=HOST, port=port, log_level="warning")
