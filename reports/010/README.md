# 010 preflight evidence · 2026-12-30

| Gate | Observation | Scope |
|---|---|---|
| Preservation | All 42 files reconstructed and checked against the pre-edit inventory; original kit matches its ZIP | Files, not runtime state |
| Audit | Restored and migrated audit both equal `reports/009/audit09.json`; first-party log pairs and archive CRC match | No regrading |
| Template boundary | [Mask record](masks.json): 126 complete examples, 171–1,216 total tokens and 54–735 supervised tokens; no archived vs pinned encoding differences | Saved Jinja template + tokenizer, no weights loaded |
| Adapter structure | 256 FP32 tensors, 21,233,664 parameters from the header, matching the log | Future replay checks exact PEFT state keys and values; runtime load unverified |
| Checker compatibility | Static wheel hash/CRC and function signatures checked; worker Bash parses; fixture tests cover missing, stale, extended-fail, per-input timeout, incomplete cost, wrong image, adapter key mismatch and partial inputs | Not live EvalPlus |
| Isolation | The Windows host rejected `dev.py smoke` before loading any dataset or creating a receipt | Expected fail-closed behavior, not a sandbox validation |

## Independent review follow-up (2026-12-30)

A fresh read-only reviewer found five must-fix and one should-fix issues in the preparation code; all were fixed and re-tested (31 tests):

1. EvalPlus 0.3.1 reports per-input `TimeoutException` as `fail`. `dev.py::input_timeouts` observes the exception in the forked child via shared memory without changing timing or grading, marks the verdict `input_timeout`, and `timeout_count` withholds replay receipts for either timeout kind.
2. `worker.sh` now tracks the container ID, traps exit/interrupt, and `docker rm -f`s the job with a bounded grace period, so a timeout always terminates the container.
3. Worker image ID is recorded in receipts (`provenance` reads `VAJRA_IMAGE_ID`), required by `check_controls`, compared by `preflight.py` and `dev.load_run`, and verified by `docker image inspect` before every create.
4. `load_run` now requires elapsed time, peak allocated/reserved bytes, runtime/package metadata (including template and model class), per-arm seconds, and training adapter hash/loss bounds.
5. `tools/pod_exec.py` now requires a matching `execute_reply` status `ok` and an `idle` status; errors, disconnects and timeouts exit nonzero. It was refactored into `execute()` for fixture testing. No live connection tested.
6. `tools/check_masks.py` now exits nonzero when archived and pinned tokenizer encodings differ.
| Live development controls | **Passed** (run `dev10-check-002`, disposable GitHub Actions Linux CPU worker): 40/40 reference + 40/40 empty on both suites, no timeouts; preflight clean; 40 prompts reviewed | Image `sha256:d550f799…`, manifest `8d52ccc6…`; receipt + review in ignored `experiments/010/runs/dev10-check-002/` |
| Generation and training | Replay attempted under one authorized lease; **failed (pod lost)**, no score | Adapter transfer + SHA-256 verified on pod; no generation completed; see GPU replay attempt below |

Use `python -B tools/verify.py`, `python -B tools/check_masks.py` and `bash -n benchmarks/exp10/worker.sh` to reproduce local checks. The full preflight requires the private research files. See [next action](../../experiments/010/README.md).

## Live control validation (2026-12-30)

The first live evaluator validation ran on a disposable GitHub Actions `ubuntu-latest` Linux CPU worker via the gated `Exp10 smoke controls` workflow (repo `github.com/sarthakdev143/indra-vajra`, public, owner-authorized). The container ran offline, non-root, read-only, capability-dropped and resource-bounded; the runner is disposable.

- Attempt `dev10-check-001` failed: EvalPlus `get_groundtruth` writes its cache pickle to `/tmp`, which exceeded the 512 MB tmpfs (`OSError: Errno 28`). Fix: enlarge the bounded `/tmp` tmpfs to 3 GB in `worker.sh` (still within the 6 GB memory cap; isolation unchanged).
- Run `dev10-check-002` passed: 40/40 reference successes and 40/40 empty failures on both original and extended suites, no per-input or outer timeouts.
- Image `sha256:d550f7990309c1b5738270463616b6c9cb6d0b54b65e718d5d13784f634b5d01`; manifest digest `8d52ccc60d10a115ced09f8f587676e701c6c33829b3a4fe91263aedea4607a8`; dataset hash `9eca64d49051196305e74aac99c905fe`; release SHA-256 `af43697e8791c4c149bdfd6b489d8b5412507551ac20e28a439f650b8225db63`.
- `python -B tools/preflight.py experiments/010/runs/dev10-check-002` passed with zero overlap flags. All 40 public prompts manually reviewed and cleared (`review.json`); inherent MBPP terseness noted, no hidden-test leakage.
- The exact image is retained as the 30-day Actions artifact `dev10-check-002-image` for later scoring (§C). If it expires, rebuild and re-run controls under a new run id before scoring.
- Still no GPU, training, model inference or score. Replay requires a separately authorized MI300X lease.

## GPU replay attempt (2026-12-30, failed — pod lost)

One owner-authorized ~1 h MI300X lease was consumed for the fresh-base replay `dev10-replay-001`. Pod `jupyter-user-261230131729-76c026ae` was launched from the AI Academy dashboard (`mi300x-vllm-serving`). Because in-browser script execution was unavailable, the transfer and launch were driven locally by the private helper `tools/replay_gpu.py` (gitignored), reusing `tools/pod_exec.py` for the kernel WebSocket.

- **Checked:** the five-file transfer set uploaded; the 82,494,920-byte adapter ZIP uploaded in three 32 MB chunks, reassembled in `/workspace`, and SHA-256-verified on the pod as `854bc4be3bef1ee1e200bce834f88bb291bf64cdad8bd8915065bb269c10cae2` (matches the frozen contract). A kernel was created.
- **Failed:** the replay-launch kernel WebSocket closed abnormally (`ConnectionClosedError: no close frame received or sent`). The pod then became unreachable (HTTP 502 on all contents/kernels calls) and `/get_url` returned all-null — the pod was gone well before its stamped `cleanup_at` (`2026-12-30T14:17:29Z`). Cause unconfirmed; consistent with platform-side pod loss, not a protocol action.
- **No result:** `vajra_mi300x_out/dev10-replay-001/` is empty; no `start.json/run.json/pairs.jsonl/complete.json` were produced or pulled. No model score exists. ROCm/PEFT runtime compatibility of the new pipeline remains unverified (the model was never loaded).
- Evidence: ignored `vajra_mi300x_out/orchestrator.log` (token-redacted).
- A retry requires a **fresh, separately authorized lease** (respect the one-launch-per-session / no-churn rule). Before retrying, harden the helper: tolerate a launch-WebSocket drop and confirm the job over HTTP, pull outputs incrementally, and monitor pod liveness via `/get_url` so outputs are retrieved before any unexpected expiry.

## GPU replay completed (2026-12-30, lease 2)

A second owner-authorized lease ran `dev10-replay-001` to completion on pod `jupyter-user-261230175641-6ff0bb48` (re-authenticated via an emailed Okta code; the pod token was read through Brave DevTools because the embedded browser's script bridge was unavailable). The hardened `tools/replay_gpu.py` uploaded the transfer set + chunked adapter ZIP (SHA-256 verified `854bc4be…`) and launched the replay; a resume poller pulled the outputs once `complete.json` appeared.

- **Checked:** 40/40 paired base/adapter generations; `Qwen3_5ForCausalLM`, bf16, greedy single beam, `enable_thinking=False`, 1024 new tokens, seed 41090; ROCm `torch 2.11.0+gitd0c8b1f` / hip `7.2.53211`, 191.69 GiB; `transformers 5.14.1`, `peft 0.19.1`. Adapter exact key/value round-trip verified (`verify_loaded`). Elapsed 755.02 s; peak allocated 8,682,940,416 B / reserved 8,724,152,320 B.
- **Hash chain PASS:** `complete.json` pairs_sha256 `56a75465d3393720e870b942523ddfff1a13f95a38e28d6fffaaa1a9a87dd249`, run_sha256 `c878b3860a72cb7c180d162a8572f26e7ea9fa817efbe578a8a7f7992c95326f`; manifest `8d52ccc6…`; controls bound to image `sha256:d550f799…` and the `dev10-check-002` receipt (release `af43697e…`).
- Evidence (ignored local): `vajra_mi300x_out/dev10-replay-001/{start.json,run.json,pairs.jsonl,complete.json,replay.log}`.
- `legacy_revision_unknown: true` — the Exp 09 exact base revision is still unproven; this is a fresh pinned-base comparison, not a reconstruction.
- The pod auto-releases at `cleanup_at`; outputs were pulled and verified before expiry.

## CPU scoring completed (2026-12-30)

`dev10-replay-001` was scored in the exact worker image `sha256:d550f799…` on a disposable GitHub Actions `ubuntu-latest` CPU worker via the gated `Exp10 CPU scoring` workflow (run `52813344292`). The workflow downloaded the retained `dev10-check-002-image` artifact, `docker load`ed it and verified its ID against the control receipt, fetched the three replay inputs (transferred via a temporary secret gist, deleted immediately after), and ran `worker.sh score` offline in the isolated container.

- **Result (proper EvalPlus MBPP+, original + extended):** fresh pinned base **24/40**, rejected Exp 09 adapter **20/40**; **0 rescued, 4 regressed** (tasks 20, 57, 606, 781; each base pass → adapter fail), delta **−10.0 pp**, `strict_win=false`. Exact two-sided McNemar **p=0.125** (descriptive on reused development tasks). **0 per-input/outer timeouts, 0 token-limit hits** in both arms.
- `promote_adapter=false`, reason "Previously seen development tasks". The adapter stays rejected; this is the first proper MBPP+ paired comparison and is **not** comparable to the historical 32/40 custom example-visible score.
- Because the replay is timeout-free, a `replay_receipt` (8 fields) was emitted and saved alone as `vajra_mi300x_out/dev10-replay-001/replay-receipt.json` — the only artifact a later, separately approved training job may receive.
- Score evidence (ignored local): `vajra_mi300x_out/dev10-replay-001/score/dev10-replay-001.json` (also retained as the 30-day Actions artifact `dev10-replay-001-score`). No training, no blind access, no promotion.

## Interface provenance

- [EvalPlus 0.3.1 wheel](https://pypi.org/pypi/evalplus/0.3.1/json), Apache-2.0, SHA-256 `cd601debb67419113d10ac5c3317689d847f27de5d8cf3837975f3cab571b75d`. Static inspection of [checker](https://github.com/evalplus/evalplus/blob/v0.3.1/evalplus/evaluate.py), [statuses](https://github.com/evalplus/evalplus/blob/v0.3.1/evalplus/eval/__init__.py) and [data loader](https://github.com/evalplus/evalplus/blob/v0.3.1/evalplus/data/mbpp.py) confirmed the public keyword contract, `base`/`plus` keys, fresh cache requirement, `MBPP_OVERRIDE_PATH`, default v0.2.0 release and pass/fail/timeout vocabulary. No provider or model use. The minimal image intentionally omits unused code-generation dependencies; verify installed imports when building.
- The [HF schema](https://huggingface.co/api/datasets/evalplus/mbppplus) exposes `test` and `test_list`. The historical dataset revision is unknown. The worker uses the EvalPlus release instead; its native dataset identifier is augmented with SHA-256 of the release and actual 40-row input. Rebuilds require new controls.
- [Pinned model](https://huggingface.co/Qwen/Qwen3.5-4B/tree/851bf6e806efd8d0a36b00ddf55e13ccb7b8cd0a) matches the earlier pilot's Qwen3.5 selection pin, not necessarily the exact Exp 09 base. [Transformers scheduling](https://github.com/huggingface/transformers/blob/main/src/transformers/optimization.py) and [PEFT adapter disable](https://github.com/huggingface/peft/blob/main/src/peft/peft_model.py) informed review. Live ROCm/PEFT compatibility was verified by the completed `dev10-replay-001` (model + adapter loaded and generated 40/40 pairs); the Exp 09 exact base revision remains unproven.
