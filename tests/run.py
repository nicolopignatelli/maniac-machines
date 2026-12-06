# SPDX-License-Identifier: GPL-3.0-or-later
"""Test suite runner (invoked by tools/test). See tests/README.md.

  tools/test                 everything: lint, unit tests, then every fixture
  tools/test lint            Ruff on all Python (configured in ruff.toml)
  tools/test unit            unit tests only
  tools/test knock-knock     one fixture (several names may be given)
"""

from __future__ import annotations

import subprocess
import sys
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TESTS = ROOT / "tests"
FIXTURES = TESTS / "fixtures"
OUT = ROOT / "build" / "tests"
MANIAC = str(ROOT / "tools" / "maniac")
RUFF = str(ROOT / "toolchain" / "bin" / "ruff")


def run_lint() -> bool:
    return _step([RUFF, "check", "--no-cache", str(ROOT)], "ruff check (see ruff.toml)")


def run_unit() -> bool:
    suite = unittest.defaultTestLoader.discover(str(TESTS / "unit"), top_level_dir=str(TESTS / "unit"))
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
    """Build the fixture into build/tests/NAME, start it, replay playtest.txt."""
    out = OUT / fixture.name
    build_sh = fixture / "build.sh"
    if build_sh.is_file():  # games whose sources live elsewhere
        ok = _step(["bash", str(build_sh), str(out)], "build.sh")
    else:
        ok = _step([MANIAC, "build", str(fixture), "-o", str(out)], "maniac build")
    if not ok:
        return False
    if not _step([MANIAC, "start", str(out)], "maniac start"):
        return False
    try:
        proc = subprocess.run([MANIAC, "play", str(fixture / "playtest.txt")],
                              capture_output=True, text=True)
        if proc.returncode != 0:
            print("  FAIL playtest")
            for line in (proc.stdout + proc.stderr).rstrip().splitlines():
                print(f"    {line}")
            return False
        # A fixture may check more than a playtest can, on the same session:
        # check.py is test code and may use the harness's internals.
        check = fixture / "check.py"
        if check.is_file():
            return _step([sys.executable, "-s", str(check)], "check.py")
        return True
    finally:
        subprocess.run([MANIAC, "stop"], capture_output=True)


def main(argv: list[str]) -> int:
    fixtures = sorted(p for p in FIXTURES.iterdir() if (p / "playtest.txt").is_file())
    names = {f.name for f in fixtures} | {"lint", "unit"}
    wanted = argv or ["lint", "unit"] + [f.name for f in fixtures]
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
        else:
            ok = run_fixture(FIXTURES / name)
        results.append((name, ok, time.monotonic() - t0))

    print()
    for name, ok, secs in results:
        print(f"{'PASS' if ok else 'FAIL'}  {name:<16} {secs:6.1f}s")
    return 0 if all(ok for _, ok, _ in results) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
