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


def part_of(module: tuple[str, ...]) -> str | None:
    """The part of maniac (a key of maniac.USES) a module path under maniac belongs to."""
    if not module:
        return None
    if module[0] == "engine":
        return f"engine.{module[1]}" if len(module) > 1 and module[1] in ("resources", "build", "runtime") else None
    return module[0] if module[0] in maniac.USES else None


def imported_parts(path: Path, package: Path) -> set[str]:
    """The parts of maniac a module of the package imports from."""
    here = path.relative_to(package).with_suffix("").parts[:-1]   # the module's package, under maniac
    out = set()
    for node in ast.walk(ast.parse(path.read_text())):
        if isinstance(node, ast.Import):
            mods = [tuple(a.name.split("."))[1:] for a in node.names if a.name.startswith("maniac.")]
        elif isinstance(node, ast.ImportFrom):
            if node.level:                          # relative: resolve against this module's package
                base = here[:len(here) - node.level + 1]
                mod = base + tuple(node.module.split(".") if node.module else ())
                mods = [mod + (a.name,) for a in node.names] if not node.module else [mod]
            elif node.module and node.module.startswith("maniac."):
                mods = [tuple(node.module.split("."))[1:]]
            else:
                mods = []
        else:
            continue
        out |= {p for m in mods if (p := part_of(m))}
    return out


class LayersTest(unittest.TestCase):
    """The parts of maniac/__init__.py, and what games may depend on."""
    PACKAGE = ROOT / "src" / "maniac"

    def modules(self) -> list[Path]:
        return [p for p in sorted(self.PACKAGE.rglob("*.py")) if p.relative_to(self.PACKAGE) != Path("__init__.py")]

    def test_every_module_is_in_a_part(self):
        loose = [str(p.relative_to(self.PACKAGE)) for p in self.modules()
                 if part_of(p.relative_to(self.PACKAGE).with_suffix("").parts) is None
                 and p.name != "__init__.py" or p.parent == self.PACKAGE / "engine" and p.name != "__init__.py"]
        self.assertEqual(loose, [], "put modules in one of the parts of maniac.USES")

    def test_parts_import_only_what_they_may(self):
        wrong = []
        for path in self.modules():
            rel = path.relative_to(self.PACKAGE)
            part = part_of(rel.with_suffix("").parts) or part_of(rel.parts[:-1])
            if part is None:  # engine/__init__.py: documentation only
                continue
            for other in imported_parts(path, self.PACKAGE) - maniac.USES[part]:
                wrong.append(f"{rel} ({part}) imports from {other}")
        self.assertEqual(wrong, [])

    def test_the_engine_never_runs_espeak(self):
        # eSpeak NG is a Studio utility (maniac.stash.voice), not part of the engine.
        uses = [str(p.relative_to(self.PACKAGE)) for p in (self.PACKAGE / "engine").rglob("*.py")
                if "espeak-ng" in p.read_text()]
        self.assertEqual(uses, [])

    def test_games_use_only_the_game_api(self):
        wrong = []
        for path in [*(ROOT / "tests" / "engine" / "fixtures").glob("*/*.py"),
                     *(ROOT / "tests" / "stash" / "fixtures").glob("*/*.py"),
                     *(ROOT / "tests" / "benches" / "fixtures").glob("**/*.py")]:
            if path.name == "check.py":  # a fixture's test code, not the game's
                continue
            api = (maniac.STASH_GAME_API if "stash" in path.parts else maniac.SDK_GAME_API if "benches" in path.parts
                   else maniac.ENGINE_GAME_API)
            for mod in imported_modules(path):
                if mod.startswith("maniac") and not any(mod == a or mod.startswith(a + ".") for a in api):
                    wrong.append(f"{path.relative_to(ROOT)} imports {mod}")
        self.assertEqual(wrong, [], "engine games may import only maniac.ENGINE_GAME_API, "
                                    "story games maniac.STASH_GAME_API, benches maniac.SDK_GAME_API")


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
