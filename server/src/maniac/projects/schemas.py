# SPDX-License-Identifier: GPL-3.0-or-later
"""The schemas a project's files are checked against, one per known place:
home/schemas/NAME.schema.json (JSON Schema), which the Studio links into its
home, so agents read the very definitions the Studio checks.

A field that holds one of the project's assets says so: its schema is a
reference to the schema's definition of an asset (ASSET)."""

from __future__ import annotations

import copy
import functools
import json
from collections.abc import Callable

import fastjsonschema

from ..toolchain import ROOT

SCHEMAS = ROOT / "home" / "schemas"
ASSET = "#/definitions/asset"


@functools.cache
def _schema(name: str) -> dict:
    return json.loads((SCHEMAS / f"{name}.schema.json").read_text(encoding="utf-8"))


@functools.cache
def _validator(name: str) -> Callable:
    # A copy: compiling rewrites the schema's references in place.
    return fastjsonschema.compile(copy.deepcopy(_schema(name)))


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


def assets(name: str, data: object) -> list[tuple[tuple[str, ...], str]]:
    """The assets `data`, as the schema `name` has it, holds: each with
    where its field is (the names of the fields down to it, and for an item
    of a list, its id, or else its position) and its path."""
    found = []

    def walk(schema: dict, value: object, where: tuple[str, ...]) -> None:
        if schema.get("$ref") == ASSET and isinstance(value, str):
            found.append((where, value))
        elif isinstance(value, dict):
            for key, field in schema.get("properties", {}).items():
                if key in value:
                    walk(field, value[key], (*where, key))
        elif isinstance(value, list) and "items" in schema:
            for i, item in enumerate(value):
                key = item["id"] if isinstance(item, dict) and isinstance(item.get("id"), str) else str(i)
                walk(schema["items"], item, (*where, key))

    walk(_schema(name), data, ())
    return found
