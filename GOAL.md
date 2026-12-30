# Indra Vajra 1.0 — Experiment 011 consultation

## Objective
Specify the next falsifiable coding-first experiments for one laptop-sized core. This consultation ends before implementation, data generation, GPU use, training or any blind evaluation.

## Definition of done
- `python -B tools/verify.py` and `git diff --check` pass; six concrete recommendations with sources, proposed budgets, disjoint evaluation gates and the next falsification test recorded under `experiments/011/`. No new model result implied.

## Constraints
Read `AGENTS.md` and `docs/indra_vajra_handoff.md`. No parent-model runtime dependency in production; R&D teacher/oracle use (architecture advice, distillation data) is owner-authorized (2026-12-31) but never a benchmark oracle. No hidden-test feedback, per-task overrides, paid runs, or benchmark execution on this machine. Publishing: the public-safe core lives in the public repo `github.com/sarthakdev143/indra-vajra` (owner-authorized 2026-12-30 to enable GitHub Actions); private research files, weights, datasets and credentials are never uploaded.

## Plan
- Check the 009/010 evidence, 011 scaffold and primary sources; record the consultation and proposed data contract in `experiments/011/` with local research notes.
- Align the experiment index, registry, handoff and entry-point status; keep the 010 protocol and evidence untouched.
- Acceptance: `python -B tools/verify.py` (baseline 40 current tests + 14 restored), `git diff --check`, verify numerical examples and independent review.
- Risks: teacher or grade leakage, conflating selected-system performance with pass@1, treating hypotheses or paper results as measured 4B performance.

## Current state
- 2026-12-30: supplied audit matched, 14/14 tests passed; 42 pre-migration files hash-checked during relocation. Stage 1 Q4 118→126/140, Exp 09 BF16 32→27/40 under custom scoring; adapter rejected.
- Migrated audit matched again; `python -B tools/restore.py` verified 42 originals. `python -B tools/check_masks.py` passed 126/126 archived vs pinned tokenizer encodings. CPU worker still required for live controls.
- Independent read-only reviewer found 5 must-fix + 1 should-fix issues (per-input timeout masking, container residue, image identity, cost metadata, remote-kernel false success, tokenizer exit code). All fixed; see `reports/010/README.md`.
- `python -B tools/verify.py` passed: all 42 restored, original kit audit and 14 tests, migrated audit, six notebooks compiled, 13 registry entries, 31 current tests. `python -B tools/check_masks.py` passed 126/126 encodings with zero legacy differences. Git Bash `bash -n benchmarks/exp10/worker.sh` passes. No live worker, benchmark execution or GPU.
- 2026-12-30 (later): **live isolated EvalPlus controls PASSED** on a disposable GitHub Actions Linux CPU worker, run `dev10-check-002`: 40/40 reference successes and 40/40 empty failures on both original and extended suites, no timeouts. Image `sha256:d550f799…`, manifest digest `8d52ccc6…`. `python -B tools/preflight.py experiments/010/runs/dev10-check-002` passed (zero overlap flags); all 40 public prompts manually reviewed and cleared (`review.json`). First attempt `dev10-check-001` hit ENOSPC on the 512m `/tmp` tmpfs; fixed by enlarging to 3g in `worker.sh` (isolation unchanged). No GPU, training or model score.
- 2026-12-30 (GPU attempt): one authorized MI300X lease consumed for `dev10-replay-001`. The adapter ZIP was uploaded and **SHA-256-verified on pod** `jupyter-user-261230131729-76c026ae`, but the replay-launch WebSocket dropped and the pod died unexpectedly (~37 min before expiry). **No outputs, no model score**; ROCm/PEFT runtime compatibility still unverified. See `reports/010/README.md` (GPU replay attempt).
- 2026-12-30 (GPU replay completed): a second authorized lease (pod `jupyter-user-261230175641-6ff0bb48`, re-authenticated via an emailed Okta code) ran `dev10-replay-001` to completion: **40/40 paired base/adapter generations**, greedy bf16, thinking off, `Qwen3_5ForCausalLM`, ROCm `torch 2.11.0+hip7.2`. Adapter exact key/value load verified; elapsed 755 s, peak ~8.7 GB. Outputs pulled to ignored `vajra_mi300x_out/dev10-replay-001/`; `complete.json` hash chain **PASS** (pairs `56a75465…`, run `c878b386…`), manifest `8d52ccc6…`, controls bound to image `d550f799…`. ROCm/PEFT runtime compatibility now verified.
- 2026-12-30 (CPU scoring completed): scored `dev10-replay-001` in the exact image `d550f799…` on a disposable GitHub Actions CPU worker (gated `Exp10 CPU scoring` workflow; inputs transferred via a temporary secret gist, deleted after). **Fresh pinned base 24/40 vs rejected Exp 09 adapter 20/40** under proper EvalPlus MBPP+ (original+extended): 0 rescued, 4 regressed (20,57,606,781), −10.0 pp, exact McNemar p=0.125 (descriptive); 0 timeouts, 0 token-limit hits. `promote_adapter=False` (development tasks). Adapter stays rejected. A timeout-free `replay_receipt` was saved for a separately approved recipe experiment. Score: ignored `vajra_mi300x_out/dev10-replay-001/score/dev10-replay-001.json`.

- 2026-12-31: owner clarified the north star (few-B-param cognitive core to beat DeepSeek V4 Flash / Kimi K3; "no parent model" = no production runtime dependency, R&D teacher/distillation use authorized). Experiment 011 proposed and scaffolded; consultation brief in `docs/consult_astra_011.md`.
- 011 consultation recon: rechecked the 010 score against its completion receipt and file hashes. Synthetic, non-executing fixtures reproduced v1 accepting a failed anchor, cross-prompt pairing and silently discarding a conflicting verdict. **Do not build a training corpus with v1.**
- 2026-12-31: research advice recorded in [011 consultation](experiments/011/consultation.md) and [v2 trace proposal](experiments/011/trace-v2.md). Separate search from weight transfer; defer preference tuning until real pairs exist. No 011 implementation, data collection, GPU, training or score.
- 011 review: addressed six protocol findings (seal before grading, action-specific probe receipts, candidate/grader isolation, K2 prefix independence, empty-failure logging and exact replay count). `python -B tools/verify.py`: 42 originals, 14 restored + 40 current tests passed. `python -B tools/check_masks.py`: 126/126 historical encodings matched. `git diff --check`, replay-count, budget and document checks passed. These checks do not validate an unbuilt training pipeline.

- 2026-12-31 (later): trusted trace-v2 ingestion boundary **implemented** in `src/vajra/ingest.py` (fingerprint join, worker-bound receipts, seal-before-grading, exact check sets, all-public+independent-pass admission, conflict quarantine, linked probes, same-context pairs, write-once export) with 21 gate tests in `tests/test_ingest.py` covering the three reproduced v1 bugs plus forged/missing receipts, aliases, unapproved splits, swapped code, wrong suite/image, partial/empty checks, pre-seal grading, hidden feedback, unlinked probes, timeout, truncation and empty generations. `distill.py` marked **v1 fixture only**. `tools/verify.py`: 61 tests, 14 registry entries. Gemini cross-check bundle `artifacts/indra_gemini_consult_011.zip` prepared. No collection, GPU, training or score.

## Next 3 tasks
1. Validate the new isolated worker + runner controls, then clear a train-only pilot through `ingest.export` (v2 boundary implemented; v1 never used as evidence).
2. Propose a cleared 32-task training pilot and a separate 16-task base-only development bank (011-S). Measure greedy, selected and post-grade any-correct rates before scaling data or search.
3. Only after those gates, a separately authorized 011-W single-pass SFT screen vs fresh matched base. Do not use 010C as an 011 runner. No development promotion, automatic training or blind access.

## Blocked on
None for advice. Execution requires a new validated 011 protocol, authorized isolated CPU controls and separate permission for each GPU run. Exp 09 exact base revision remains unknown (`legacy_revision_unknown: true`).

## Handoff
- Done: 010 paired replay and isolated scoring (24/40 vs 20/40, adapter rejected); [011 consultation](experiments/011/consultation.md) and [data gate](experiments/011/trace-v2.md) are advice, not a run.
- Evidence: [009 audit](reports/009/README.md), [010 report](reports/010/README.md), `.jarvis/research/exp11/{sources.md,references/checks.md}` (ignored); consultation acceptance and independent review complete.
- Control evidence (ignored local): `experiments/010/runs/dev10-check-002/{dev40.json,packages.txt,release.sha256,image-id.txt,smoke.json,review.json}`. Image `sha256:d550f7990309c1b5738270463616b6c9cb6d0b54b65e718d5d13784f634b5d01`; manifest `8d52ccc60d10a115ced09f8f587676e701c6c33829b3a4fe91263aedea4607a8`.
- Replay + score evidence (ignored local): `vajra_mi300x_out/dev10-replay-001/{start.json,run.json,pairs.jsonl,complete.json,replay.log,replay-receipt.json,score/dev10-replay-001.json}`; pairs `56a75465d3393720e870b942523ddfff1a13f95a38e28d6fffaaa1a9a87dd249`, run `c878b3860a72cb7c180d162a8572f26e7ea9fa817efbe578a8a7f7992c95326f`.
- Next engineering action: v2 boundary implemented (`ingest.py`, 21 gate tests; `python -B tools/verify.py` 61 tests). Next: live 011 worker controls + the 16-task 011-S bank; relay the Gemini cross-check. Keep 010 immutable.
- Open: future run approval, representative device, comparable same-version index results; none required for advice.
- Git: 011 ingestion + consultation updates committed and pushed to `origin/main`; 010 evidence untouched.
