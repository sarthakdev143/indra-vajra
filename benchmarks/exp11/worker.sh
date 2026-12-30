#!/usr/bin/env bash
# 011-S isolated CPU worker controls. Rebuilds the trusted bank/suites from public author code,
# binds them to the public freeze fingerprint via preflight11, then asserts known-good reference
# passes, empty fails and every mutant caught. Trusted author code only; untrusted candidate
# grading is a separate sandboxed step. On the disposable worker, mount a size-limited tmpfs and
# drop privileges (as in exp10) before running; no network, no credentials.
set -euo pipefail

RUN_ID="${1:?fresh unique control run id}"
PYBIN="$(command -v python3 || command -v python)"
TMP="$(mktemp -d)"
mkdir -p "$RUN_ID"

"$PYBIN" -B - "$TMP" <<'PY'
import sys
from pathlib import Path
sys.path[:0] = [str(Path.cwd() / "src/vajra")]
import bank
tmp = Path(sys.argv[1])
bank.export(tmp / "tasks.json", tmp / "suites.json")
print("rebuilt bank on worker")
PY

"$PYBIN" -B - "$TMP" "$RUN_ID" <<'PY'
import sys
from pathlib import Path
sys.path[:0] = [str(Path.cwd() / "src/vajra")]
import preflight11
tmp, run = Path(sys.argv[1]), Path(sys.argv[2])
r = preflight11.main(tmp / "tasks.json", tmp / "suites.json",
                     Path("experiments/011/bank/freeze.json"), Path("configs/exp011s.json"),
                     run / "preflight.json")
print("preflight ok", r["bank_fingerprint"][:16], r["n_tasks"])
PY

"$PYBIN" -B benchmarks/exp11/controls.py "$TMP/suites.json" "$RUN_ID/controls.json"
echo "011 controls receipt: $RUN_ID/controls.json"
