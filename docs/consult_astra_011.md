# Consultation prompt for gpt-astra-6.3 / gemini-4-neon (Exp 011)

Single prompt to relay via an opencode Astra session. Response will be recorded under
`experiments/011/` before any recipe is frozen.

---

You are advising a solo research effort to build "Indra Vajra", a few-billion-parameter
open-weight "cognitive core" (Karpathy-style: capability over encyclopedic knowledge) that must
remain fully self-contained at inference (no parent-model runtime dependency). Base:
`Qwen/Qwen3.5-4B` (pinned revision `851bf6e8`). North star: compete with and ultimately beat
much larger frontier models — named targets DeepSeek V4 Flash and Kimi K3 on the Artificial
Analysis Intelligence Index — on coding first, then general capability.

Current verified evidence (proper EvalPlus MBPP+, original+extended, 40 development tasks,
isolated CPU worker, exact frozen image): fresh base 24/40; a previously LoRA-RFT-tuned adapter
20/40 (0 rescued, 4 regressed) → rejected. So naive LoRA RFT on this base hurt. We have one
~1h AMD MI300X (ROCm, native BF16, no torch/CUDA replacement) lease per authorized run, a
disposable isolated Linux CPU worker for execution-verified grading, and deterministic tooling.
We may use frontier teachers (you / Gemini) for architecture advice and to generate distillation
traces during R&D, but teachers are never a benchmark oracle, never see blind/holdout tasks, and
are never a runtime dependency. No benchmark contamination, no fabricated scores.

Literature we are building on: MindForge (arXiv:2607.27146, small model matching frontier via
whole-life-cycle program-synthesis trajectory distillation); s1 (arXiv:2501.19393, ~1k examples
+ budget forcing for test-time scaling); TT-SI / Online-SDFT / LoRA-TTT (test-time self-improvement
and on-device continual LoRA without catastrophic forgetting).

Please give a concrete, prioritized R&D recipe answering:
1. ARCHITECTURE: For a 4B cognitive core, what buys the most capability per parameter — reasoning
   dial / test-time compute, tool-use scaffolding, Matryoshka-style depth, memory/retrieval over
   weights, or something else? What should we NOT spend capacity on?
2. DISTILLATION: Exact teacher-trace schema and curation (whole-life-cycle synthesis vs
   step-by-step vs self-correction), volume, and filtering so a 4B student absorbs capability
   rather than memorizing answers. How to avoid the regression we saw with naive LoRA RFT?
3. TRAINING: SFT vs preference (DPO/KTO) vs RL-from-execution ordering; LoRA rank/targets;
   curriculum; how to fit a meaningful run in ~1h MI300X BF16; catastrophic-forgetting controls.
4. TEST-TIME: budget forcing / Verify-K / resampling budget and the reasoning dial; how to trade
   tokens for accuracy on a 4B model; latency/RAM ceilings for laptop deployment.
5. LEARNING-TO-LEARN: on-device LoRA self-improvement loop from execution-verified hindsight that
   generalizes instead of overfitting; how to keep it oracle-free.
6. EVAL: a honest milestone ladder from 24/40 dev MBPP+ toward the two targets; which benchmarks
   and protocols make a small-vs-frontier comparison valid; what interim result would justify
   scaling up.
Be specific and technical; flag anything you believe is infeasible at this scale and why.
