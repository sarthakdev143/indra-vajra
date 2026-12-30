# Consultation prompt for gemini-4-neon (Exp 011 cross-check)

Send this prompt together with the bundled context files (`consultation.md` = Astra 6.3's
recipe, `trace-v2.md` = the ingestion contract, `ingest.py` = the implemented trusted boundary).
We want an independent second opinion, not agreement.

---

You are the second advisor on "Indra Vajra", a solo effort to build a few-billion-parameter
open-weight cognitive core (base `Qwen/Qwen3.5-4B`, pinned `851bf6e8`) that must stay
self-contained at inference. North star: beat DeepSeek V4 Flash and Kimi K3 on coding first,
then general capability (Artificial Analysis index). Verified baseline: proper EvalPlus MBPP+
40 development tasks, fresh base 24/40; a naive LoRA-RFT adapter 20/40 (rejected). One ~1h
AMD MI300X (ROCm BF16) lease per authorized run; isolated offline CPU worker for
execution-verified grading; frontier teachers allowed for R&D/distillation but never a
benchmark oracle, never see blind tasks, never a runtime dependency.

Astra 6.3 proposed the attached recipe (read `consultation.md`): prioritize execution-guided
search (011-S) before training; measure G/C/S headroom; then conservative rank-8 LoRA SFT on
~512 verified windows across >=128 families (011-W); then delayed hindsight consolidation
(011-L). It corrected the MindForge/s1 scale (27B/32B students, not 4B), flagged that our v1
distill scaffold admitted failed anchors / cross-prompt pairs / hidden verdict conflicts, and
set a ~417 training-tokens/s requirement to fit a 320k-token corpus in one lease. We have
implemented the trusted trace-v2 ingestion boundary (`ingest.py`, 21 gate tests).

Give an independent, technical cross-check:
1. Where is Astra WRONG or over-cautious for a 4B student? Where is it over-optimistic?
2. Is the G/C/S search-first ordering right, or should weight recovery come first given the
   adapter regression? What single experiment gives the most information per GPU-minute?
3. Sanity-check the ~417 tokens/s MI300X BF16 rank-8 requirement and the 20-minute training
   allocation; propose a realistic fallback if throughput is lower.
4. Is 512 windows / 128 families enough signal at 4B, or mis-sized? What corpus shape maximizes
   transfer per supervised token?
5. The Verify-2 "no discriminating evidence on anchor-free tasks" caveat: how should selection
   actually work there? Propose a concrete selector.
6. What did Astra MISS that matters most for beating frontier models on coding at this scale
   (data, curriculum, inference, eval, or deployment)?
7. Your own top-3 architecture/recipe changes for a 4B cognitive core, ranked by expected
   capability-per-parameter, with the reasoning.
Be blunt about infeasibility; do not defer to Astra by default.
