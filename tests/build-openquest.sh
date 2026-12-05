#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Build ScummC's OpenQuest example with the vendored toolchain only.
# Output: build/games/scummc-examples/openquest/scummc6.{000,001,sou}
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export PATH="$ROOT/toolchain/bin:/usr/bin:/bin"

SRC="$(ls -d "$ROOT"/build/src/scummc-*/examples | head -1)"
W="$ROOT/build/games/scummc-examples"
rm -rf "$W"; mkdir -p "$(dirname "$W")"; cp -R "$SRC" "$W"
cat > "$W/scummc-config.mak" <<EOF
SCUMMC_DIR = $ROOT/toolchain
BIN_DIR    = $ROOT/toolchain/bin
INC_DIR    = $ROOT/toolchain/share/scummc/include
EOF
make -C "$W/openquest" MAK_DIR=.. >"$W/openquest/build.log" 2>&1 || { tail -30 "$W/openquest/build.log"; exit 1; }
ls -la "$W"/openquest/scummc6.*
