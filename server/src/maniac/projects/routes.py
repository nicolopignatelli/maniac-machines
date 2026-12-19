# SPDX-License-Identifier: GPL-3.0-or-later
"""The projects' HTTP API.

    GET /api/projects        every project: [PROJECT, ...]
    GET /api/projects/ID     one project with what is in it:
                             {"project": PROJECT, "files": {PATH: FILE, ...}, "assets": {ASSET: VERSION, ...},
                              "puzzles": MAP, "benches": {NAME: BENCH, ...}};
                             404 if none
    GET /api/projects/ID/ASSET   the file in the project's assets/; 404 if none
    GET /api/projects/ID/captures/NAME/FILE   a file bench NAME's record names; 404 if none

PROJECT, PATH, FILE, ASSET, VERSION, MAP and BENCH are as in events.py. The app keeps them fresh through the
scopes of /api/events "projects" and "projects/ID", which start with the same.
"""

from __future__ import annotations

from starlette.requests import Request
from starlette.responses import FileResponse, JSONResponse, Response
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

    async def asset(request: Request) -> Response:
        id, path = request.path_params["id"], f"assets/{request.path_params['path']}"
        found = services.asset(files, id, path)
        if found is None:
            return JSONResponse({"error": f"no asset {path!r} in project {id!r}"}, status_code=404)
        # Browsers check with the server before using a copy they keep: an
        # asset changes in place when it is replaced.
        return FileResponse(found, headers={"Cache-Control": "no-cache"})

    async def capture(request: Request) -> Response:
        id, path = request.path_params["id"], request.path_params["path"]
        found = files.capture(id, path)
        if found is None:
            return JSONResponse({"error": f"no capture {path!r} in project {id!r}"}, status_code=404)
        return FileResponse(found, headers={"Cache-Control": "no-cache"})

    return [Route("/api/projects", list_projects, methods=["GET"]),
            Route("/api/projects/{id}", open_project, methods=["GET"]),
            Route("/api/projects/{id}/assets/{path:path}", asset, methods=["GET"]),
            Route("/api/projects/{id}/captures/{path:path}", capture, methods=["GET"])]
