# SPDX-License-Identifier: GPL-3.0-or-later
"""Test suite runner (invoked by tools/test). See tests/README.md.

  tools/test                 everything: lint, unit tests, then every fixture
  tools/test lint            Ruff on all Python (configured in ruff.toml)
  tools/test unit            unit tests only
  tools/test knock-knock     one fixture (several names may be given)
  tools/test bench-interface one bench fixture (tests/benches/fixtures/NAME)
  tools/test --asan ...      fixtures on the engine built with AddressSanitizer
                             (tools/bootstrap --rebuild scummvm_asan); a memory
                             error the engine makes fails its fixture
"""

from __future__ import annotations

import os
import subprocess
import sys
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TESTS = ROOT / "tests"
# The parts' tests (the engine's, the SDK's, the benches', the stash's, the
# projects', the Studio server's) and the repository's conventions; helpers/
# holds what unit tests share.
UNITS = [TESTS / "engine" / "unit", TESTS / "sdk" / "unit", TESTS / "benches" / "unit", TESTS / "stash" / "unit",
         TESTS / "projects" / "unit", TESTS / "studio" / "unit", TESTS / "repository"]
FIXTURES = [TESTS / "engine" / "fixtures", TESTS / "stash" / "fixtures"]
BENCH_FIXTURES = TESTS / "benches" / "fixtures"   # benches, each run in a project of its own
OUT = ROOT / "build" / "tests"
RUFF = str(ROOT / "toolchain" / "bin" / "ruff")


def run_lint() -> bool:
    return _step([RUFF, "check", "--no-cache", str(ROOT)], "ruff check (see ruff.toml)")


def run_unit() -> bool:
    sys.path.insert(0, str(TESTS / "helpers"))
    suite = unittest.TestSuite(unittest.defaultTestLoader.discover(str(d), top_level_dir=str(d)) for d in UNITS)
    result = unittest.TextTestRunner(verbosity=1, stream=sys.stdout).run(suite)
    return result.wasSuccessful()


def _step(cmd: list[str], what: str) -> bool:
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        print(f"  FAIL {what}\n    $ {' '.join(cmd)}")
        for line in (proc.stdout + proc.stderr).rstrip().splitlines():
            print(f"    {line}")
        return False
    return True


def run_fixture(fixture: Path) -> bool:
    """tests/fixture.py on the fixture, in a process of its own, building into
    build/tests/NAME."""
    proc = subprocess.run([sys.executable, "-s", str(TESTS / "fixture.py"), str(fixture), str(OUT / fixture.name)],
                          capture_output=True, text=True)
    if proc.returncode != 0:
        print((proc.stdout + proc.stderr).rstrip() or "  FAIL (no output)")
        return False
    return True


def run_bench_fixture(bench: Path) -> bool:
    """tests/bench.py on the bench, in a process of its own, in build/tests/bench-NAME."""
    proc = subprocess.run([sys.executable, "-s", str(TESTS / "bench.py"), str(bench), str(OUT / f"bench-{bench.name}")],
                          capture_output=True, text=True)
    if proc.returncode != 0:
        print((proc.stdout + proc.stderr).rstrip() or "  FAIL (no output)")
        return False
    return True


def main(argv: list[str]) -> int:
    asan = "--asan" in argv
    if asan:
        argv = [a for a in argv if a != "--asan"]
        if not (ROOT / "toolchain" / "bin" / "scummvm-asan").is_file():
            print("no AddressSanitizer engine: run tools/bootstrap --rebuild scummvm_asan")
            return 2
        os.environ["MANIAC_ENGINE"] = "scummvm-asan"
    fixtures = {p.name: p for d in FIXTURES for p in sorted(d.iterdir()) if (p / "playtest.txt").is_file()}
    benches = {f"bench-{p.name}": p for p in sorted(BENCH_FIXTURES.iterdir()) if (p / "script.txt").is_file()}
    if asan:  # the fixtures only: the rest doesn't run the engine
        argv = argv or list(fixtures)
    names = set(fixtures) | set(benches) | {"lint", "unit"}
    wanted = argv or ["lint", "unit"] + list(fixtures) + list(benches)
    unknown = [w for w in wanted if w not in names]
    if unknown:
        print(f"unknown test(s): {', '.join(unknown)}; available: {', '.join(sorted(names))}")
        return 2

    results: list[tuple[str, bool, float]] = []
    for name in wanted:
        print(f"==> {name}")
        t0 = time.monotonic()
        if name == "lint":
            ok = run_lint()
        elif name == "unit":
            ok = run_unit()
        elif name in benches:
            ok = run_bench_fixture(benches[name])
        else:
            ok = run_fixture(fixtures[name])
        results.append((name, ok, time.monotonic() - t0))

    print()
    for name, ok, secs in results:
        print(f"{'PASS' if ok else 'FAIL'}  {name:<16} {secs:6.1f}s")
    return 0 if all(ok for _, ok, _ in results) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
