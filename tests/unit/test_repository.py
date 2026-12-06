# SPDX-License-Identifier: GPL-3.0-or-later
"""Conventions of this repository that no tool enforces by itself."""

import subprocess
import unittest
from pathlib import Path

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


if __name__ == "__main__":
    unittest.main()
