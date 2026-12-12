# SPDX-License-Identifier: GPL-3.0-or-later
"""The Studio: its home, where projects live and agents work, and its
server, the app's backend, one process on this machine only.

    home.py    the home, and the links agents need in it
    app.py     the HTTP server: the domains' APIs, live updates, the app's files
    live.py    live updates: scopes the app subscribes to, kept fresh by
               watching the files
"""
