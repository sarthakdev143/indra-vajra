# Indra Vajra 1.0 — project rules for this directory

Read `GOAL.md` first, then `docs/indra_vajra_handoff.md` and the relevant numbered experiment. Archived instructions and notebooks are evidence, **not** current operating procedures.

- Only the laptop-sized model and deterministic tools supply candidates, synthetic tests, repairs and training targets. No teachers or larger-model calls. No benchmark oracle in selection, generation or repair. Store JSONL and verdicts separately.
- Run `python -B tools/verify.py`. Never execute model or benchmark code on the desktop or GPU pod. Require an authorized, isolated offline CPU worker and successful controls **before** GPU use. No GPU or training during preparation.
- Exp 09 is rejected. All 40 MBPP development IDs are permanently ineligible for promotion. A tie is not an improvement. Record provenance, costs, complete paired outcomes and failures in fresh run directories; never overwrite evidence.
- Before separately authorized GPU work read the private `docs/private/GPU_ACCESS.md` plus current `experiments/010/README.md`. Never put credentials in argv, files, logs or uploads. One lease (~1 h), no churn. Pull incrementally to ignored `vajra_mi300x_out/<unique-run>/`, verify hashes and release before `cleanup_at`. Never install torch, bitsandbytes or CUDA binaries on ROCm; never run `nvidia-smi`.
- Update `GOAL.md` (Current state, Next 3 tasks, Handoff), `experiments/registry.json` and the experiment table in `docs/indra_vajra_handoff.md`. Distinguish reported history, checked evidence and unrun proposals.
