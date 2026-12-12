# SPDX-License-Identifier: GPL-3.0-or-later
"""Projects: the games made in the Studio, each a folder in the Studio's home.

    model.py      a project, its name and id, and how a list of them changes
    files.py      projects on disk: a folder each, with its manifest
    services.py   the use cases: listing projects and creating one
    events.py     the "projects" scope of live updates: what it watches, what
                  it publishes
    routes.py     the HTTP API, for the app (agents use the command line)
"""
