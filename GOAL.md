# Indra Vajra 1.0 — Experiment 10 preparation

## Objective
Build one laptop-runnable model that learns from execution-verified experience. Separate verifier gains from improved weights. This pass ends before GPU use, training or any blind evaluation.

## Definition of done
- `python -B tools/verify.py` must verify original hashes, rollback reconstruction, audit parity, notebook syntax and unit tests. Run live controls only on an authorized disposable offline Linux CPU worker; otherwise mark replay blocked.
- Registry, methodology, reproducible evidence, exposure exclusions, promotion policy and exact next command documented. No new model result implied.

## Constraints
Read `AGENTS.md` and `docs/indra_vajra_handoff.md`. No parent-model runtime dependency in production; R&D teacher/oracle use (architecture advice, distillation data) is owner-authorized (2026-12-31) but never a benchmark oracle. No hidden-test feedback, per-task overrides, paid runs, or benchmark execution on this machine. Publishing: the public-safe core lives in the public repo `github.com/sarthakdev143/indra-vajra` (owner-authorized 2026-12-30 to enable GitHub Actions); private research files, weights, datasets and credentials are never uploaded.

## Plan
- Reconcile the kit against desktop evidence and migrate by hash into numbered experiments, datasets, checkpoints, private docs and archives.
- Merge reviewed audit, evaluation and runner into `src/`, add exposure/selector diagnostics, fail-closed gates and tests. Verify with the command above and independent engineering review.
- Main risks: evidence loss, credential/test leakage, or a protocol change mistaken for progress.

## Current state
- 2026-12-30: supplied audit matched, 14/14 tests passed; 42 pre-migration files hash-checked during relocation. Stage 1 Q4 118→126/140, Exp 09 BF16 32→27/40 under custom scoring; adapter rejected.
- Migrated audit matched again; `python -B tools/restore.py` verified 42 originals. `python -B tools/check_masks.py` passed 126/126 archived vs pinned tokenizer encodings. CPU worker still required for live controls.
- Independent read-only reviewer found 5 must-fix + 1 should-fix issues (per-input timeout masking, container residue, image identity, cost metadata, remote-kernel false success, tokenizer exit code). All fixed; see `reports/010/README.md`.
- `python -B tools/verify.py` passed: all 42 restored, original kit audit and 14 tests, migrated audit, six notebooks compiled, 13 registry entries, 31 current tests. `python -B tools/check_masks.py` passed 126/126 encodings with zero legacy differences. Git Bash `bash -n benchmarks/exp10/worker.sh` passes. No live worker, benchmark execution or GPU.
- 2026-12-30 (later): **live isolated EvalPlus controls PASSED** on a disposable GitHub Actions Linux CPU worker, run `dev10-check-002`: 40/40 reference successes and 40/40 empty failures on both original and extended suites, no timeouts. Image `sha256:d550f799…`, manifest digest `8d52ccc6…`. `python -B tools/preflight.py experiments/010/runs/dev10-check-002` passed (zero overlap flags); all 40 public prompts manually reviewed and cleared (`review.json`). First attempt `dev10-check-001` hit ENOSPC on the 512m `/tmp` tmpfs; fixed by enlarging to 3g in `worker.sh` (isolation unchanged). No GPU, training or model score.
- 2026-12-30 (GPU attempt): one authorized MI300X lease consumed for `dev10-replay-001`. The adapter ZIP was uploaded and **SHA-256-verified on pod** `jupyter-user-261230131729-76c026ae`, but the replay-launch WebSocket dropped and the pod died unexpectedly (~37 min before expiry). **No outputs, no model score**; ROCm/PEFT runtime compatibility still unverified. See `reports/010/README.md` (GPU replay attempt).
- 2026-12-30 (GPU replay completed): a second authorized lease (pod `jupyter-user-261230175641-6ff0bb48`, re-authenticated via an emailed Okta code) ran `dev10-replay-001` to completion: **40/40 paired base/adapter generations**, greedy bf16, thinking off, `Qwen3_5ForCausalLM`, ROCm `torch 2.11.0+hip7.2`. Adapter exact key/value load verified; elapsed 755 s, peak ~8.7 GB. Outputs pulled to ignored `vajra_mi300x_out/dev10-replay-001/`; `complete.json` hash chain **PASS** (pairs `56a75465…`, run `c878b386…`), manifest `8d52ccc6…`, controls bound to image `d550f799…`. ROCm/PEFT runtime compatibility now verified.
- 2026-12-30 (CPU scoring completed): scored `dev10-replay-001` in the exact image `d550f799…` on a disposable GitHub Actions CPU worker (gated `Exp10 CPU scoring` workflow; inputs transferred via a temporary secret gist, deleted after). **Fresh pinned base 24/40 vs rejected Exp 09 adapter 20/40** under proper EvalPlus MBPP+ (original+extended): 0 rescued, 4 regressed (20,57,606,781), −10.0 pp, exact McNemar p=0.125 (descriptive); 0 timeouts, 0 token-limit hits. `promote_adapter=False` (development tasks). Adapter stays rejected. A timeout-free `replay_receipt` was saved for a separately approved recipe experiment. Score: ignored `vajra_mi300x_out/dev10-replay-001/score/dev10-replay-001.json`.

- 2026-12-31: owner clarified the north star (few-B-param cognitive core to beat DeepSeek V4 Flash / Kimi K3; "no parent model" = no production runtime dependency, R&D teacher/distillation use authorized). Docs corrected (AGENTS/handoff/GOAL/README). **Experiment 011 proposed + scaffolded**: oracle-free capability-distillation pipeline `src/vajra/distill.py` (+ `tests/test_distill.py`), runbook `experiments/011/README.md`, grounded lever set (MindForge / s1 / TT-SI / Online-SDFT / LoRA-TTT). Single Astra/Gemini consultation prompt drafted (`docs/consult_astra_011.md`); response pending relay. No training, GPU or score.

## Next 3 tasks
1. Relay `docs/consult_astra_011.md` to gpt-astra-6.3 / gemini-4-neon; record the response under `experiments/011/` and finalize the distillation + test-time-compute recipe.
2. Generate teacher traces on public/synthetic tasks; execution-verify in the isolated CPU worker; build the distill corpus via `distill.export` (oracle-free, dev/blind excluded).
3. On a separately authorized MI300X lease: SFT + preference-tune a LoRA on the pinned base, add the reasoning dial / Verify-K, score against the frozen 010 protocol; promotion only via a frozen disjoint holdout. No blind access; no development promotion.

## Blocked on
Astra/Gemini consultation response (owner relays) and a separate GPU lease authorization for 011 training. The 010 development replay + scoring are complete (base 24/40 vs adapter 20/40, adapter rejected, no promotion). Exp 09 exact base revision remains unknown (`legacy_revision_unknown: true`). No blind access; no promotion from development.

## Handoff
- Done: migration, rollback, static audit, mask comparison, reviewer fixes, worker/runner, handoff, live isolated CPU controls + 40-prompt review (`dev10-check-002`), the fresh-base GPU replay `dev10-replay-001` (40/40 pairs, hash-verified), **and CPU scoring in the exact image (base 24/40 vs adapter 20/40, adapter rejected)**. Local checks green (31 tests, masks 126/126, worker syntax). Public repo with CI + gated smoke and scoring workflows.
- Control evidence (ignored local): `experiments/010/runs/dev10-check-002/{dev40.json,packages.txt,release.sha256,image-id.txt,smoke.json,review.json}`. Image `sha256:d550f7990309c1b5738270463616b6c9cb6d0b54b65e718d5d13784f634b5d01`; manifest `8d52ccc60d10a115ced09f8f587676e701c6c33829b3a4fe91263aedea4607a8`.
- Replay + score evidence (ignored local): `vajra_mi300x_out/dev10-replay-001/{start.json,run.json,pairs.jsonl,complete.json,replay.log,replay-receipt.json,score/dev10-replay-001.json}`; pairs `56a75465d3393720e870b942523ddfff1a13f95a38e28d6fffaaa1a9a87dd249`, run `c878b3860a72cb7c180d162a8572f26e7ea9fa817efbe578a8a7f7992c95326f`.
- Next: Experiment 011 (capability distillation + cognitive core). Relay `docs/consult_astra_011.md`, record response, build the oracle-free distill corpus, then train on a separately authorized lease. No automatic launch; no blind access.
- Open: recipe-experiment approval, Exp 09 exact revision unknown. Git: `main` @ `origin/main` (public repo); scored-result doc updates pending commit.
