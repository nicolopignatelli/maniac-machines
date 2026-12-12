# SPDX-License-Identifier: GPL-3.0-or-later
"""The projects' HTTP API.

    GET /api/projects    every project: [{"id", "name"} | {"id", "problem"}, ...]

The app keeps its list fresh through the "projects" scope of /api/events
(events.py), which starts with the same list.
"""

from __future__ import annotations

from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route

from . import services
from .files import ProjectFiles


def routes(files: ProjectFiles) -> list[Route]:
    async def list_projects(request: Request) -> JSONResponse:
        return JSONResponse([p.to_json() for p in services.list_projects(files)])

    return [Route("/api/projects", list_projects, methods=["GET"])]
