# SPDX-License-Identifier: GPL-3.0-or-later
"""Projects: the games made in the Studio, each a folder in the Studio's home.

    model.py      a project, its codename, the known places of what is in it,
                  and how a list of them changes
    files.py      projects on disk: a folder each, with the files of its places
    schemas.py    the schemas the files of each place are checked against
    services.py   the use cases: listing projects, opening and checking one
    events.py     the scopes of live updates, "projects" and "projects/ID":
                  what they watch, what they publish
    routes.py     the HTTP API, for the app (agents use the command line)
"""
