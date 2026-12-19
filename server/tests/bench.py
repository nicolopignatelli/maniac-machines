# SPDX-License-Identifier: GPL-3.0-or-later
"""One bench fixture from start to end, in a process of its own (tests/run.py
starts one per bench fixture):

  bench.py BENCH_DIR OUT_DIR

Copies the bench into a project made in OUT_DIR (OUT_DIR/a project/benches/
NAME, NAME being the bench folder's name, which is its aspect; a space in the
path, as homes often have one), runs it with
maniac.benches.run, then runs its check.py with the project's folder as
argument. Prints what failed; exits 1 if anything did.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

from maniac.benches.records import BENCHES, Bench
from maniac.benches.run import run


def main(bench_dir: Path, out: Path) -> int:
    project = out / "a project"
    shutil.rmtree(project, ignore_errors=True)
    shutil.copytree(bench_dir, project / BENCHES / bench_dir.name, ignore=shutil.ignore_patterns("check.py"))
    record = run(Bench(project, bench_dir.name))
    if record["problem"]:
        log = (Bench(project, bench_dir.name).out / "run.log")
        print(f"  FAIL bench: {record['problem']}")
        print("\n".join("    " + ln for ln in (log.read_text() if log.is_file() else "").splitlines()[-30:]))
        return 1
    check = bench_dir / "check.py"
    if check.is_file():
        proc = subprocess.run([sys.executable, "-s", str(check), str(project)], capture_output=True, text=True)
        if proc.returncode:
            print("  FAIL check.py")
            print("\n".join("    " + ln for ln in (proc.stdout + proc.stderr).splitlines()))
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()))
