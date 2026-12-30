"""011-S worker controls: known-good reference passes, empty fails, every mutant caught.

Trusted author code only (bank references/mutants). Untrusted candidate grading is a separate
sandboxed step. Reads the private suites at runtime; writes a control receipt. No network.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src/vajra")]
import bank


def run(suites_path, out_path):
    suites = json.loads(Path(suites_path).read_text(encoding="utf-8"))
    by_family = {f["family"]: f for f in bank.FAMILIES}
    results = {}
    for tid, s in suites.items():
        fam = by_family[tid.split("/")[-1]]
        ref_ok = all(fam["ref"](c["input"]) == c["expected"] for c in s["checks"])
        empty_fails = all(None != c["expected"] for c in s["checks"])
        mutants_caught = [any(m(c["input"]) != c["expected"] for c in s["checks"]) for m in fam["mut"]]
        results[tid] = dict(reference_pass=ref_ok, empty_fail=empty_fails,
                            mutants_caught=all(mutants_caught))
    ok = all(r["reference_pass"] and r["empty_fail"] and r["mutants_caught"] for r in results.values())
    receipt = dict(schema="controls-011s-v1", n_tasks=len(results), all_pass=ok, per_task=results)
    Path(out_path).write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    if not ok:
        raise SystemExit("011 controls failed")
    return receipt


if __name__ == "__main__":
    run(sys.argv[1], sys.argv[2])
