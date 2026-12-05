#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Fixture build script: build.sh OUT_DIR leaves compiled game data in OUT_DIR.
#
# OpenQuest is an example game that ships with ScummC's sources (downloaded by
# tools/bootstrap, not part of this repository). It is built with ScummC's own
# Makefile, so this fixture covers the toolchain independently of
# `maniac build`.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
OUT="${1:?usage: build.sh OUT_DIR}"
export PATH="$ROOT/toolchain/bin:/usr/bin:/bin"

EXAMPLES="$(ls -d "$ROOT"/build/src/scummc-*/examples | head -1)"
rm -rf "$OUT"; mkdir -p "$OUT"
cp -R "$EXAMPLES" "$OUT/src"
cat > "$OUT/src/scummc-config.mak" <<EOF
SCUMMC_DIR = $ROOT/toolchain
BIN_DIR    = $ROOT/toolchain/bin
INC_DIR    = $ROOT/toolchain/share/scummc/include
EOF
make -C "$OUT/src/openquest" MAK_DIR=.. >"$OUT/build.log" 2>&1 || { tail -30 "$OUT/build.log"; exit 1; }
cp "$OUT"/src/openquest/scummc6.* "$OUT/"
