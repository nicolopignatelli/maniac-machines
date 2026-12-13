# SPDX-License-Identifier: GPL-3.0-or-later
"""The schemas a project's files are checked against, one per known place:
home/schemas/NAME.schema.json (JSON Schema), which the Studio links into its
home, so agents read the very definitions the Studio checks."""

from __future__ import annotations

import functools
import json
from collections.abc import Callable

import fastjsonschema

from ..toolchain import ROOT

SCHEMAS = ROOT / "home" / "schemas"


@functools.cache
def _validator(name: str) -> Callable:
    return fastjsonschema.compile(json.loads((SCHEMAS / f"{name}.schema.json").read_text(encoding="utf-8")))


def problem(name: str, file: str, data: object) -> str | None:
    """What is wrong with `data`, the content of `file`, against the schema
    `name`, or None. One problem at a time: the first the schema finds."""
    try:
        _validator(name)(data)
    except fastjsonschema.JsonSchemaValueException as e:
        # The validator calls the whole file "data": "data.player.goal must be string".
        message = e.message
        if message.startswith("data."):
            return f"{file}: {message.removeprefix('data.')}"
        return f"{file}{message.removeprefix('data')}"
    return None
