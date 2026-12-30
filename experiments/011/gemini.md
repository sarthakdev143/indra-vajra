# Relayed gemini-4-neon cross-check (2026-12-31) — recorded substance

Second advisor response to `docs/consult_gemini_011.md`. Faithful record of its claims; full
verbatim text lives in the session transcript. Treated as advice, not measured evidence.

## Where it says Astra is wrong / over-cautious
- Disabling native thinking by default for 011-S/011-W is the biggest strategic mistake; Qwen3.5-4B
  is a native reasoning model and Exp 08's think failure was token starvation, not evidence for
  non-thinking. Native thinking must be an arm of the first diagnostic.
- Freezing all 24 Gated DeltaNet mixers + rank-8 LoRA @2e-5 for 1 epoch is barely a perturbation;
  009 regressed from 126 narrow examples / tripled rescues / 3 epochs / template mismatch, not
  because rank-16 or 1e-4 is inherently unsafe.
- microbatch=1 without packing wastes a 192 GB MI300X (>90% idle).
- Clinical-trial sizing (two sealed 400-family cohorts) is premature at a 60% base; hunt structural
  leaps on a clean 100-150 task held-out dev split first; a 16-task screen has ±24 pp CI (blind).

## Where it says Astra is over-optimistic
- Beating DeepSeek V4 Flash / Kimi K3 on the FULL AA index at 4B is not credible: closed-book
  factual capacity scales with parameters. Compete on execution-grounded coding / CLI / repo /
  tool-assisted tasks under a local latency/RAM envelope; separate that from the general index.
- 512 non-thinking SFT windows will fix formatting/interface, not teach generalizable algorithms.
- 011-L (16 steps rank-4 @5e-6 on 32 cases) is noise; shelf until base+verifier+RLVR saturates.

## First experiment it recommends (one lease)
4-arm base-only diagnostic on 100-128 fresh execution-verified tasks with BATCHED inference
(vLLM/SGLang) on MI300X: G-nothink (1x1024), G-think (T0.6, 1x4096), K8-nothink (8x1024),
K4-think (4x4096). Claims 1,500-3,000+ aggregate decode tok/s at batch 32-64 → ~12-20 min for
~1.5-2.0M output tokens, giving tight error bars and a matched-cost think-vs-search answer.

## Compute math
- Astra's 417 training tok/s gate is off by ~10-40x: 4B LoRA ~16 GFLOPs/token; MI300X ~1,307 TFLOPS
  BF16; at 10% MFU ~8,100 tok/s; with microbatch 8-16 + packing 12,000-25,000 tok/s → 320k tokens
  in 15-30 s.
- Real ROCm risk: missing fused Triton / flash-linear-attention kernels for the 24 DeltaNet layers
  → token-by-token recurrence craters throughput. Fallback: raise microbatch + block-diagonal
  packing; verify chunked matmul path; remove .item() syncs; if <500 tok/s after calibration,
  abort training and fix the stack offline or pivot the lease to batched rollouts.

## Corpus
- 512 windows / 128 families under-sized and over-fragmented (32 probe rows = 4 optimizer steps).
  Target 4,000-10,000 verified windows (3M-10M supervised tokens) once validated.
- Hard-mine against base: direct windows only where base greedy failed / pass@4<0.5 and
  teacher/search passed independent verification; keep 15-20% easy verified replay for retention.
- Distill compact verified think traces (50-60%); prune to 300-800 token invariant/edge-case plans.
- Drop the 32-row probe slice from SFT (or build a 1,000+ mutant-killing probe set); keep
  contrastive sibling families.

## Selector it proposes
3-stage: (1) deterministic hard filter (AST/signature/imports/sandbox/timeout/public examples);
never K=2 on anchor-free (use K=1 or K>=4, ideally 6-8). (2) spec-derived checks BEFORE viewing
code: 6-10 hand-traceable unit assertions + 2-4 metamorphic/algebraic properties. (3) CodeT dual
agreement Score(C)=|C| x |T(C)| over behavioral clusters, penalize property violators;
differential-trace tie-breaker: one focused 4B call on (spec, x*, out1, out2) for the smallest
disagreeing input; fallback mean log-prob / greedy.

## Strategic gaps it flags
- Online execution RL (GRPO/Dr.GRPO/RLOO) is the #1 lever, not a footnote; co-locate vLLM rollouts
  + LoRA GRPO on one MI300X; move RLVR to milestone 2.
- Batched inference changes the whole experiment budget (50-100x serial).
- Single-function MBPP+ does not transfer to FrontierCode-AA / Terminal-Bench; add multi-file,
  CLI, traceback, minimal-diff tasks.

## Five bugs it found in ingest.py (all confirmed and FIXED in v2.1, commit pending)
1. Repair context dropped (messages used only prompt+output, discarding input bad draft/obs).
2. Zero-anchor tasks always rejected (_passes required non-empty results even when public set empty).
3. Pair builder dropped public-pass/independent-fail near-misses (the highest-value DPO negatives).
4. Unlinked probe crashed export (need() abort) and only checked immediate prior, not the chain.
5. Turn-history invariants unchecked (turn0 must have no prior/obs; turn>0 must link same episode).

## Its top-3 ranked changes
1. Execution-grounded RLVR (Dr.GRPO/RLOO) + native think + unfrozen DeltaNet LoRA rank 16-32.
2. Test-time compute K=4-8 + CodeT dual-agreement + differential-trace judge + execution-gated repair.
3. Hard-mined multi-turn agentic/patch curriculum (4K-10K compact-reasoning windows).
