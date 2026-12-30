# 010 · controlled development comparison

**Prepared, not run.** The local audit and fixtures are not live controls. No 010 score, worker image or smoke receipt exists yet. This pass authorizes neither a GPU lease nor training. Never use blind tasks here.

## Local mask check

`python -B tools/check_masks.py` checks the archived and proposed tokenizers on the 126 input rows without a model. It uses `Jinja2 3.1.6` in a sandbox and `tokenizers 0.23.3`, not `AutoTokenizer`. For another checkout, pass `--pinned-dir DIR` containing only `chat_template.jinja` and `tokenizer.json` from [the pinned public revision](https://huggingface.co/Qwen/Qwen3.5-4B/tree/851bf6e806efd8d0a36b00ddf55e13ccb7b8cd0a). Their hashes are checked before parsing. The [record](../../reports/010/masks.json) has the expected encoding hash. Runtime encoding must match before the first update. Static template agreement does **not** prove the old base revision or ROCm compatibility.

## A. First external action: disposable Linux CPU worker

Use only an authorized, credential-free worker with Docker BuildKit, Bash, Python 3 and GNU coreutils. No GPU, private mounts or host socket in the container. Transfer **only** `benchmarks/exp10/`, `src/vajra/{dev.py,protocol.py,run10.py}` and `configs/exp10.json` with paths and bytes preserved. Run at that minimal root:

```bash
bash benchmarks/exp10/worker.sh smoke dev10-check-001
```

Build uses network for Python dependencies and the [v0.2.0 release](https://github.com/evalplus/mbppplus_release/releases/tag/v0.2.0). It filters by the 40 historical IDs in temporary memory, includes only those tasks in the final image, and uses EvalPlus 0.3.1's override path. It exports no hidden fields. Do not mount training data or access notes. First build is not bit-reproducible from a floating base and transitive dependencies: retain that exact image locally by ID, release SHA-256 and package freeze. Do not publish the image. No confirmation set is constructed.

Execution is offline, non-root, read-only, no capabilities, no new privileges, CPU/memory/PID and wall-time bounded. The worker records the exact image ID in the receipt and forcibly removes its container on timeout or interruption. Python checks are guardrails, not containment. Smoke requires **40/40 reference successes on both suites and 40/40 empty failures on both**, with no timeout substitutions, including per-input EvalPlus timeouts that surface as ordinary FAIL. Keep restricted worker logs local. A partial `smoke.json` or nonzero exit is a stop. Use a new destination on retry.

Return only `dev40.json`, `packages.txt`, `release.sha256`, `image-id.txt` and `smoke.json` to an ignored local run folder. Then:

```powershell
python -B tools/preflight.py experiments/010/runs/dev10-check-001
```

Review the manifest and overlap flags. Verify every public statement is sufficient for argument order, types and expected output, with no assertions, expected values or examples. If ambiguous, stop; fix the general public format from public sources only, refreeze and repeat controls. Record review against the printed manifest digest. The receipt is a consistency check, **not** cryptographic proof of trusted execution. Keep it under operator control.

## B. Future replay, separately authorized

Only after A and approval, read the private runbook and the current [operating rules](../../docs/indra_vajra_handoff.md). Preserve the preinstalled ROCm stack. Transfer `run10.py`, `protocol.py`, `exp10.json`, `dev40.json`, `smoke.json` together in a clean flat directory plus `checkpoints/009/rejected/vajra_lora_rft_exp09.zip` by basename. No evaluator, grading data or old reports. `REV` must be the full pin in `configs/exp10.json`, `DIGEST` the reviewed manifest fingerprint, `RUN` a new unique output directory. Capture a fresh restricted log; run only the authorized mode:

```bash
python -u run10.py replay --revision "$REV" --digest "$DIGEST" --out "$RUN"
```

This is a **fresh comparison**, not exact reconstruction. Freeze BF16, disabled thinking, greedy single beam, 1024 new tokens, one system prompt, same two arms per task. The base uses `disable_adapter()`; only the other arm uses the adapter. No candidate execution. Collect `start.json`, `run.json`, `pairs.jsonl`, `complete.json`, logs and adapter artifacts incrementally before expiry. Check SHA-256 after transfer. Keep partials for diagnosis, never as scores.

## C. CPU scoring, then optional later recipe

Use the exact worker image from A; scoring refuses a different image ID, and the run's stored controls must match it. Give UID 10001 read access to a fresh directory containing **only** `run.json`, `pairs.jsonl`, `complete.json`, without symlinks. Input validation requires timings, peak memory, runtime metadata, adapter hash (for training) and well-formed artifact chain. From the same minimal root:

```bash
bash benchmarks/exp10/worker.sh score dev10-check-001 "$ABSOLUTE_INPUT_DIR" dev10-replay-001.json
```

Both original and extended EvalPlus checks must pass. Review infrastructure errors, timeouts, token limits, paired flips, cost and uncertainty. Any per-input or outer timeout withholds a replay receipt and blocks training. Do not send scores, tests, diagnostic hints or raw benchmark answers back to the model. After a complete, timeout-free replay the only allowed replay transfer to a later training job is the `replay_receipt` object saved alone as `replay-receipt.json`.

For a separately approved recipe experiment start from the **fresh pinned base**, not the replay adapter. Use the same public files as in B, **replace** the adapter ZIP with `datasets/009/stage1_verified_trajectories.jsonl` by basename and the replay receipt, and run `python -u run10.py train --revision "$REV" --digest "$DIGEST" --out "$NEW_RUN"` in a new directory. Verify `adapter/adapter_model.safetensors` against `run.json`. Score in the same image with new input/output paths. Check `base_matches_replay` before comparing deltas. Raw outputs and pass flags stay separate. No development result may promote.
