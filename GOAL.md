# Indra Vajra 1.0 — Experiment 10 preparation

## Objective
Build one laptop-runnable model that learns from execution-verified experience. Separate verifier gains from improved weights. This pass ends before GPU use, training or any blind evaluation.

## Definition of done
- `python -B tools/verify.py` must verify original hashes, rollback reconstruction, audit parity, notebook syntax and unit tests. Run live controls only on an authorized disposable offline Linux CPU worker; otherwise mark replay blocked.
- Registry, methodology, reproducible evidence, exposure exclusions, promotion policy and exact next command documented. No new model result implied.

## Constraints
Read `AGENTS.md` and `docs/indra_vajra_handoff.md`. No teacher models, hidden-test feedback, per-task overrides, publishing, paid runs, or benchmark execution on this machine.

## Plan
- Reconcile the kit against desktop evidence and migrate by hash into numbered experiments, datasets, checkpoints, private docs and archives.
- Merge reviewed audit, evaluation and runner into `src/`, add exposure/selector diagnostics, fail-closed gates and tests. Verify with the command above and independent engineering review.
- Main risks: evidence loss, credential/test leakage, or a protocol change mistaken for progress.

## Current state
- 2026-12-30: supplied audit matched, 14/14 tests passed; 42 pre-migration files hash-checked during relocation. Stage 1 Q4 118→126/140, Exp 09 BF16 32→27/40 under custom scoring; adapter rejected.
- Migrated audit matched again; `python -B tools/restore.py` verified 42 originals. `python -B tools/check_masks.py` passed 126/126 archived vs pinned tokenizer encodings. CPU worker still required for live controls.
- Independent read-only reviewer found 5 must-fix + 1 should-fix issues (per-input timeout masking, container residue, image identity, cost metadata, remote-kernel false success, tokenizer exit code). All fixed; see `reports/010/README.md`.
- `python -B tools/verify.py` passed: all 42 restored, original kit audit and 14 tests, migrated audit, six notebooks compiled, 13 registry entries, 31 current tests. `python -B tools/check_masks.py` passed 126/126 encodings with zero legacy differences. Git Bash `bash -n benchmarks/exp10/worker.sh` passes. No live worker, benchmark execution or GPU.

## Next 3 tasks
1. On an authorized disposable Linux CPU worker: `bash benchmarks/exp10/worker.sh smoke dev10-check-001`.
2. Validate the public bundle with `python -B tools/preflight.py experiments/010/runs/dev10-check-001` and review all 40 public prompts against the manifest digest.
3. Only after separately authorized GPU lease: fresh-base replay per `experiments/010/README.md` §B, then CPU scoring §C. No automatic launch.

## Blocked on
No authorized disposable Linux CPU worker attached for live EvalPlus controls. No lease. Exp 09 exact base revision and runtime compatibility of the new pipeline remain unverified.

## Handoff
- Done: migration, rollback, static audit, mask comparison, reviewer fixes, worker/runner and handoff (`reports/009`, `reports/010`, `experiments/010/README.md`). Local checks green (31 tests, masks 126/126, worker syntax); no live control receipt exists.
- Next command (external, on authorized CPU worker): `bash benchmarks/exp10/worker.sh smoke dev10-check-001`, then `python -B tools/preflight.py experiments/010/runs/dev10-check-001`.
- Open: live EvalPlus controls, 40-prompt manual review, Exp 09 exact revision unknown. No model score exists. Dirty files: n/a (not a git checkout).
- Open: live evaluator and prompt review; Exp 09 exact revision unknown. Dirty files: n/a (not a git checkout).
