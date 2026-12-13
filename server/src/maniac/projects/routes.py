# SPDX-License-Identifier: GPL-3.0-or-later
"""The projects' HTTP API.

    GET /api/projects        every project: [PROJECT, ...]
    GET /api/projects/ID     one project with what is in it:
                             {"project": PROJECT, "files": {PATH: FILE, ...}}; 404 if none

PROJECT, PATH and FILE are as in events.py. The app keeps them fresh through the
scopes of /api/events "projects" and "projects/ID", which start with the same.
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

    async def open_project(request: Request) -> JSONResponse:
        id = request.path_params["id"]
        details = services.open_project(files, id)
        if details is None:
            return JSONResponse({"error": f"no project {id!r}"}, status_code=404)
        return JSONResponse(details.to_json())

    return [Route("/api/projects", list_projects, methods=["GET"]),
            Route("/api/projects/{id}", open_project, methods=["GET"])]
