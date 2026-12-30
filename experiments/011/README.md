# Experiment 011 — capability distillation + cognitive core (PROPOSAL, not run)

Status: **consultation recorded; proposal only.** No 011 training, GPU or model score. Owner authorized
open R&D and frontier-teacher use on 2026-12-31 (see `docs/indra_vajra_handoff.md` §1). A GPU
lease for training still requires separate authorization.

## Goal
Close the capability gap between the pinned base `Qwen/Qwen3.5-4B` and the named frontier
targets (DeepSeek V4 Flash, Kimi K3) on coding first, then general capability, while keeping
the shipped artifact self-contained (no parent-model runtime dependency).

## Research decision
Read the [consultation and proposed experiments](consultation.md) and [training trace contract](trace-v2.md).
The [original brief](../../docs/consult_astra_011.md) is not evidence that a method works at 4B.
MindForge and s1 used much larger students. Neither extra reasoning nor LoRA retention is guaranteed.

## Data gate — v2 boundary implemented
`src/vajra/ingest.py` now enforces the [trace contract](trace-v2.md): three independent writers
joined by fingerprint; verdicts accepted only from the isolated worker bound to a pre-run control
receipt; seal-before-independent-grading; exact check-set binding; all-public-and-independent-pass
admission; conflict quarantine; empty/timeout/truncation exclusion; linked-probe requirement;
same-context preference pairs; write-once export. 21 gate tests (`tests/test_ingest.py`) cover the
three reproduced v1 bugs plus forged/missing receipts, ID aliases, unapproved splits, swapped code,
wrong suite/image, partial/empty check sets, pre-seal grading, hidden feedback, unlinked probes,
timeout, truncation and empty generations. `src/vajra/distill.py` remains a **v1 fixture, never
training evidence**. Worker-side sandbox isolation and the family/exposure custodian still require
live controls before any collection; do not send unapproved tasks to teachers.

## Plan
1. v2 fixtures implemented (`ingest.py`); validate the new worker and runner, then clear a train-only pilot.
2. **011-S:** on separate development contracts, measure base greedy vs actual selection vs
   post-grading coverage from one fixed candidate bank. No training.
3. **011-W:** only on a separate authorized lease, test one conservative verified SFT pass
   vs a fresh matched base. Preserve 010 grading semantics under new 011 controls, not 010C's
   fixed training manifest. Defer preferences, online RL and continual updates.
4. Measure transfer, resources and quantization loss. Require a [strict disjoint win and
   independent confirmation](../../docs/roadmap.md#promotion-policy); no cross-leaderboard extrapolation.

## Integrity
No fabricated scores; no benchmark oracle in selection/grading; no hidden-test feedback; no
training on blind tasks; preserve failures, pairs, configs, costs, checksums in fresh run dirs.
