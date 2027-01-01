# Indra Vajra 1.0 — technical handoff · 2026-12-30

## 1. Mission and hard rules

One laptop-sized open-weight model, currently `Qwen/Qwen3.5-4B`, plus deterministic tools. Learn from execution-verified experience. Frontier performance is a target, not an observed property. The last model decision is **retain the base**.

**North star (owner, 2026-12-31):** a few-billion-param "cognitive core" (Karpathy-style: capability over encyclopedic knowledge) that competes with — and ultimately beats — much larger frontier models on coding and general capability. Named targets: DeepSeek V4 Flash and Kimi K3 on the Artificial Analysis index. The shipped model must be self-contained in production (no parent-model runtime dependency).

1. No parent/larger-model **runtime dependency** in production. During R&D, frontier teachers/oracles may advise architecture and supply distillation/training targets (owner-authorized 2026-12-31); the target model plus deterministic tools remain the core learning loop. Teachers are never a benchmark oracle in selection/grading and never see blind tasks. Keep model-agnostic JSONL.
2. Separate generation, selection, grading and learning. Only public prompt anchors and small-model synthetic tests inform selection. No hidden checks, expected answers, canonical solutions or grade-derived hints in generation/repair. Never train on blind tasks. Keep benchmark code off the desktop and training host.
3. No fabricated scores. Distinguish original reports, independently recomputed counts, and fresh execution. Preserve failures, per-task pairs, configuration, revisions, costs and checksums. A malformed or missing run is not a zero.
4. Never promote from development, a tie, partial evidence or a reused holdout. Require a frozen, disjoint, complete paired win with uncertainty and resource checks, then independent confirmation. See [decision policy](roadmap.md#promotion-policy).

## 2. Current performance and decisions

| ID | Scope | Recorded outcome | Evidence status |
|---|---|---|---|
| 001 | 3 retrieval pairs | Each arm 2/6 answers; pages 3/3 | Local JSON |
| 002 | 24 cases | Direct 0, bound 17, tool 19 | Local JSON |
| 003 | 24 cases | Arithmetic 12, meaning 13, examples 12 | Local JSON / earlier handover |
| 004 | 48 attempts per variant | Original 27, renamed 30; robust 1 vs 2 of 12 | Local JSON |
| 005 | No confirmed mapping | Unknown | Never infer an experiment number from a ZIP date |
| Pilots | Legacy routing, not current base | GPU 100→104/120; CPU transfer 39→38/48. Example routing 112→97/192 | Archived `RESULTS.md`; neither promoted |
| 006 | Source-first | Direct 77→97/144 | Reported in DOCX only |
| 007 | 1,000 synthetic routing decisions | Fixed 23.0%, model-check 98.4% | Reported in newer handoff; raw report absent |
| 008 | T4 Q4 HumanEval+ | Greedy 30/40; synthetic test starvation | Prior handoff only |
| 008.1 | Same ten failures | Greedy 1/10 → Verify-K 5/10 | Prior handoff only, selected subset |
| 009 S1 | T4 Q4 HumanEval+ 0–139 | A 118/140 (84.29%); B and C 126/140 (90%); 10 rescued, 2 lost | Counts recomputed, not independently regraded. 24 tasks not in this report |
| 009 S2/S3 | MI300X BF16, 40 custom MBPP tasks | Base 32/40 → LoRA 27/40; 0 rescued, 5 lost, −12.5 pp | Report/log/diagnostics agree; adapter rejected. Not full MBPP+ |
| 010 | Development replay + scoring | Fresh pinned base 24/40 → rejected Exp 09 adapter 20/40 under proper EvalPlus MBPP+ (original+extended); 0 rescued, 4 regressed (20,57,606,781), −10 pp; McNemar p=0.125 descriptive; 0 timeouts/limit hits. Adapter stays rejected; no promotion (development) | `dev10-check-002` controls + `dev10-replay-001` replay/score (ignored local); exact image `sha256:d550f799…` |
| 011 | Base-only diagnostic + selector screen adopted | V2 admission fixtures implemented; v1 not safe for corpus ingestion. `dev11-s-001` (old render): clean subset G/C/S 55/60/55, 35 families protocol-invalid. Study → H-S1/H-S2 pre-registered + implemented. Lease 3 `dev11-s-002` (corrected render, two seeded banks): clean subset A G56/C61/S11 59, B G56/C60/S11 57; 0 false vetoes/regressions; paired S11-vs-S00 +1/bank (p=1.0). H-S1 carries the effect; H-S2 neutral. Development-screen adoption only — not promotion. Bottleneck now generation coverage. No 011 training or adapter | [Decision](../experiments/011/consultation.md) · [Trace contract](../experiments/011/trace-v2.md) · [Follow-up + results](../experiments/011/README.md) |

[Registry with paths](../experiments/registry.json) · [009 audit](../reports/009/README.md) · [010 runbook](../experiments/010/README.md)

## 3. What transfers

- Historical A used greedy generation, B added three samples (K=4) and scored visible anchors, small-model assertions and agreement. The prior handoff describes `2 × anchors + synth + 0.35 × (cluster size − 1)`. C used at most one bounded repair. The original selector implementation and full candidate matrices are not present. `src/vajra/selector.py` is prospective instrumentation, not evidence of historical tie-breaking.
- Keep thinking disabled for bounded structured synthesis and the 010 protocol. Verify template alignment; never let truncation erase the target. Former `python -I` was interpreter isolation, **not** security containment. The current generator never executes completions.
- `docs/private/GPU_ACCESS.md` is an unchanged, private historical runbook. Its legacy command-line credential example, path inventory, automatic upgrades and 009 launcher are superseded. `tools/pod_exec.py BASE KERNEL_ID LOCAL_FILE` now requests a credential interactively without echo and exits nonzero unless the kernel reports both a successful reply and idle state; no live connection was tested. Keep access material out of argv, URLs in logs, shared files and training artifacts.
- Only after separate authorization: one authorized MI300X lease, native ROCm BF16, no torch replacement, bitsandbytes or CUDA utilities. Capture actual installed versions; do not assume the old image or upgrade blindly. Track `cleanup_at`, pull incrementally to `vajra_mi300x_out/<unique-id>/`, validate hashes and release before expiry. Preserve the candidate even if scoring is pending.

## 4. Next action

Follow [GOAL.md](../GOAL.md). The timeout-free 010 replay and CPU score are complete. Its `replay_receipt` is specific to the optional, separately approved 010C experiment (not started), **not** a gate for 011. The 011 selector screen is complete through lease 3 (`dev11-s-002`, two seeded banks, factorial adopted as a development-screen result only); next work is a pre-registered generation-coverage experiment (diversified strategies at matched budget, C as primary endpoint), optionally an H-S3 selection-only condition on the existing banks. Verify lifecycle export before SFT. No automatic launch; no blind access.
