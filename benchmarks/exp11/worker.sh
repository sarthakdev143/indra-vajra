#!/usr/bin/env bash
# 011-S isolated CPU worker controls (scaffold). Mirrors exp10 isolation: fresh tmpfs, non-root,
# no network, no credentials. Runs trusted known-good/empty/mutant controls before any candidate
# grading. NOT live-tested; requires an authorized disposable offline Linux CPU worker.
set -euo pipefail

SUITES="${1:?private suites path}"
OUT="${2:?receipt out path}"
TMP="${TMPDIR:-/tmp}/exp11-$$"
mkdir -p "$TMP"
# On the disposable worker, mount a size-limited tmpfs and drop privileges here (as in exp10):
#   mount -t tmpfs -o size=3g,mode=1777 tmpfs "$TMP"
#   runuser -u nobody -- ...
python3 -B "$(dirname "$0")/controls.py" "$SUITES" "$OUT"
echo "011 controls receipt: $OUT"
