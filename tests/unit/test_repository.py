# SPDX-License-Identifier: GPL-3.0-or-later
"""Conventions of this repository that no tool enforces by itself."""

import ast
import subprocess
import unittest
from pathlib import Path

import maniac

ROOT = Path(__file__).resolve().parents[2]
SPDX = "SPDX-License-Identifier: GPL-3.0-or-later"
# Source files: code, build and game scripts. Docs, patches (upstream's own
# headers), data and JSON (which has no comments) are not.
SOURCE_SUFFIXES = {".py", ".sh", ".c", ".cpp", ".h", ".scc", ".sch", ".scost", ".toml"}


def tracked_files() -> list[Path]:
    out = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard"],
                         cwd=ROOT, capture_output=True, text=True, check=True).stdout
    return [ROOT / line for line in out.splitlines() if (ROOT / line).is_file()]


def is_source(path: Path) -> bool:
    rel = path.relative_to(ROOT)
    return (path.suffix in SOURCE_SUFFIXES or path.name == "playtest.txt"
            or (rel.parts[0] == "tools" and path.suffix == ""))


class LicenseHeaderTest(unittest.TestCase):
    def test_every_source_file_has_the_spdx_header(self):
        missing = [str(p.relative_to(ROOT)) for p in tracked_files()
                   if is_source(p) and SPDX not in "".join(p.read_text(errors="replace").splitlines(True)[:20])]
        self.assertEqual(missing, [], f"add '{SPDX}' near the top of these files")


def imported_modules(path: Path) -> set[str]:
    """Modules a Python file imports, relative imports as maniac.NAME."""
    out = set()
    for node in ast.walk(ast.parse(path.read_text())):
        if isinstance(node, ast.Import):
            out |= {a.name for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                out.add(f"maniac.{node.module}" if node.module else "maniac")
            elif node.module:
                out.add(node.module)
    return out


class LayersTest(unittest.TestCase):
    """The layers of maniac/__init__.py, and what games may depend on."""
    PACKAGE = ROOT / "harness" / "maniac"

    def test_every_module_has_a_layer(self):
        modules = {p.stem for p in self.PACKAGE.glob("*.py")} - {"__init__"}
        self.assertEqual(modules - maniac.LAYERS.keys(), set(), "add new modules to maniac.LAYERS")

    def test_modules_import_only_layers_below(self):
        wrong = []
        for path in self.PACKAGE.glob("*.py"):
            if path.stem == "__init__":
                continue
            layer = maniac.LAYERS[path.stem]
            for mod in imported_modules(path):
                if mod.startswith("maniac.") and mod.split(".")[1] in maniac.LAYERS:
                    other = maniac.LAYERS[mod.split(".")[1]]
                    if other not in maniac.USES[layer]:
                        wrong.append(f"{path.name} ({layer}) imports {mod} ({other})")
        self.assertEqual(wrong, [])

    def test_games_use_only_the_game_api(self):
        wrong = []
        for path in (ROOT / "tests" / "fixtures").glob("*/*.py"):
            if path.name == "check.py":  # a fixture's test code, not the game's
                continue
            for mod in imported_modules(path):
                if mod.startswith("maniac") and mod not in maniac.GAME_API:
                    wrong.append(f"{path.relative_to(ROOT)} imports {mod}")
        self.assertEqual(wrong, [], f"games may import only {', '.join(maniac.GAME_API)}")


if __name__ == "__main__":
    unittest.main()
