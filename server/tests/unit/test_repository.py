# SPDX-License-Identifier: GPL-3.0-or-later
"""Conventions of this repository that no tool enforces by itself."""

import ast
import re
import subprocess
import unittest
from pathlib import Path

import maniac

ROOT = Path(__file__).resolve().parents[2]
SPDX = "SPDX-License-Identifier: GPL-3.0-or-later"
# Source files: code, build and game scripts. Docs, patches (upstream's own
# headers), data and JSON (which has no comments) are not.
SOURCE_SUFFIXES = {".py", ".sh", ".c", ".cpp", ".h", ".scc", ".sch", ".scost", ".toml", ".Dockerfile"}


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
    """Modules a Python file imports, absolute names only."""
    out = set()
    for node in ast.walk(ast.parse(path.read_text())):
        if isinstance(node, ast.Import):
            out |= {a.name for a in node.names}
        elif isinstance(node, ast.ImportFrom) and not node.level and node.module:
            out.add(node.module)
    return out


def imported_layers(path: Path, package: Path) -> set[str]:
    """The layers (subpackages of maniac) a module of the package imports from."""
    here = path.relative_to(package).parts[:-1]    # () at the top, ("build",) in a layer
    out = set()
    for node in ast.walk(ast.parse(path.read_text())):
        if isinstance(node, ast.Import):
            names = [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            if node.level:                          # relative: resolve against this module's package
                base = here[:len(here) - node.level + 1]
                names = [".".join(("maniac", *base, *([node.module] if node.module else [])))]
                if not node.module and not base:    # from . import layer
                    names = [f"maniac.{a.name}" for a in node.names]
            else:
                names = [node.module or ""]
        else:
            continue
        out |= {n.split(".")[1] for n in names if n.startswith("maniac.")}
    return out


class LayersTest(unittest.TestCase):
    """The layers of maniac/__init__.py, and what games may depend on."""
    PACKAGE = ROOT / "src" / "maniac"

    def test_every_module_is_in_a_layer(self):
        loose = {p.name for p in self.PACKAGE.glob("*.py")} - {"__init__.py", "__main__.py"}
        self.assertEqual(loose, set(), "put modules in one of the layers' subpackages")
        layers = {p.name for p in self.PACKAGE.iterdir() if p.is_dir() and p.name != "__pycache__"}
        self.assertEqual(layers, set(maniac.LAYERS), "a subpackage per layer of maniac.USES")

    def test_modules_import_only_layers_below(self):
        wrong = []
        for path in sorted(self.PACKAGE.rglob("*.py")):
            rel = path.relative_to(self.PACKAGE)
            if rel.name == "__init__.py" and len(rel.parts) == 1:
                continue
            layer = rel.parts[0] if len(rel.parts) > 1 else "__main__"
            for other in imported_layers(path, self.PACKAGE) - maniac.USES[layer]:
                wrong.append(f"{rel} ({layer}) imports from {other}")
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


class DepsLockTest(unittest.TestCase):
    """deps.lock: an input is for "any" platform, or has one entry for each
    platform tools/bootstrap supports, all at the same version."""

    def setUp(self):
        bootstrap = (ROOT / "tools" / "bootstrap").read_text()
        self.platforms = set(re.search(r"^PLATFORMS=\((.*)\)$", bootstrap, re.M).group(1).split())
        self.rows = [line.split() for line in (ROOT / "deps.lock").read_text().splitlines()
                     if line.strip() and not line.startswith("#")]

    def test_rows_have_five_columns(self):
        self.assertEqual([r for r in self.rows if len(r) != 5], [])
        for name, _version, platform, sha, url in self.rows:
            self.assertIn(platform, self.platforms | {"any"}, name)
            self.assertRegex(sha, r"^[0-9a-f]{64}$", name)
            self.assertTrue(url.startswith("https://"), name)

    def test_each_input_covers_every_platform_once(self):
        by_name: dict[str, list[list[str]]] = {}
        for row in self.rows:
            by_name.setdefault(row[0], []).append(row)
        for name, rows in by_name.items():
            platforms = [r[2] for r in rows]
            if "any" in platforms:
                self.assertEqual(platforms, ["any"], f"{name}: 'any' and platforms mixed")
            else:
                self.assertCountEqual(platforms, self.platforms, f"{name}: one entry per platform")
                self.assertEqual(len({r[1] for r in rows}), 1, f"{name}: one version on every platform")
