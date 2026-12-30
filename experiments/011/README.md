# Experiment 011 — capability distillation + cognitive core (PROPOSAL, not run)

Status: **proposal / scaffolding only.** No training, no GPU, no model score. Owner authorized
open R&D and frontier-teacher use on 2026-12-31 (see `docs/indra_vajra_handoff.md` §1). A GPU
lease for training still requires separate authorization.

## Goal
Close the capability gap between the pinned base `Qwen/Qwen3.5-4B` and the named frontier
targets (DeepSeek V4 Flash, Kimi K3) on coding first, then general capability, while keeping
the shipped artifact self-contained (no parent-model runtime dependency).

## Lever set (grounded, 2026-12-31 literature pass)
1. **Capability distillation** — MindForge (arXiv:2607.27146): a small model matches much
   larger frontier models via a data + SFT recipe over whole-life-cycle program-synthesis
   trajectories. Distill teacher *reasoning + tool-use + self-correction* traces, not answers.
2. **Test-time compute** — s1 (arXiv:2501.19393): ~1k curated examples + budget forcing give
   strong reasoning; a reasoning dial buys capability at inference without more weights.
3. **Test-time self-improvement / learning-to-learn** — TT-SI (ACL 2026 Findings),
   Online-SDFT (NeurIPS 2026), LoRA-TTT (ICML 2025): on-device LoRA updates from
   execution-verified hindsight, with LoRA mitigating catastrophic forgetting.

## Pipeline (local, deterministic, oracle-free)
`src/vajra/distill.py` ingests model-agnostic teacher traces, rejects benchmark oracles and
the dev/blind cohorts, keeps only execution-verified traces, and exports SFT targets plus
verified-vs-rejected preference pairs with a corpus fingerprint. Unit-tested in
`tests/test_distill.py`. Execution verdicts must come from the isolated CPU worker, never a
benchmark grader; teachers never see blind tasks.

## Plan
1. Consult `gpt-astra-6.3` / `gemini-4-neon` on architecture + recipe (`docs/consult_astra_011.md`);
   relay response, finalize recipe.
2. Generate teacher traces on public/synthetic tasks; execution-verify in the isolated worker;
   build the distill corpus (`distill.export`).
3. SFT + preference-tune a LoRA on the pinned base (authorized MI300X lease, native ROCm BF16).
4. Add the reasoning dial / Verify-K at inference; measure tokens, latency, peak RAM.
5. Score against the frozen 010 protocol on development; promotion only via a frozen disjoint
   holdout with uncertainty + resource checks (roadmap promotion policy). Compare to the two
   targets only under compatible protocols; no cross-leaderboard extrapolation.

## Integrity
No fabricated scores; no benchmark oracle in selection/grading; no hidden-test feedback; no
training on blind tasks; preserve failures, pairs, configs, costs, checksums in fresh run dirs.
