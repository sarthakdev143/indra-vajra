# Indra Vajra 1.0

Research on a single laptop-runnable "cognitive core" that solves unfamiliar problems, checks its own work and learns from verified experience. Current base: `Qwen/Qwen3.5-4B`. **North star:** compete with — and ultimately beat — much larger frontier models (targets: DeepSeek V4 Flash, Kimi K3) on coding and general capability, while staying self-contained in production (no parent-model runtime dependency). Frontier teachers/oracles may advise R&D and supply distillation data (owner-authorized 2026-12-31); they are never a benchmark oracle or a runtime dependency. **Keep the base. No adapter is promoted.** There is no verified frontier comparison or laptop gain yet.

| Evidence | Matched outcome | Interpretation |
|---|---|---|
| 009 Stage 1 · Q4 · HumanEval+ 0–139 | Greedy 118 → Verify-K 126 → repair 126 / 140 | +10 rescues, −2 regressions; search with extra compute, not better weights |
| 009 Stage 2–3 · BF16 · 40 MBPP tasks | Base 32 → LoRA 27 / 40 | −12.5 pp. Custom, example-visible scoring. **Rejected** |
| 010 · MBPP+ development, both suites | Pinned base 24 → 009 adapter 20 / 40 | 0 rescued, 4 lost; **rejected**. [Isolated score](reports/010/README.md) |
| 011 · selector screen adopted (dev only) | Lease 3, two seeded banks, clean subset: A greedy 56 → S11 59/65 (C 61); B greedy 56 → S11 57/65 (C 60) | [Search-first protocol + results](experiments/011/README.md) · [Trace contract](experiments/011/trace-v2.md). 0 false vetoes/regressions; size tie-break carries the gain; McNemar p=1.0 — development-screen adoption, **not promotion**. Bottleneck now generation coverage. No training |

Start at [GOAL.md](GOAL.md). See the [experiment registry](experiments/registry.json), [performance table and rules](docs/indra_vajra_handoff.md), [research audit](reports/009/README.md), [roadmap](docs/roadmap.md) and [010 operating procedure](experiments/010/README.md).

## Local verification

From this directory, Python 3.10+ with the **private research files present**:

```powershell
python -B tools/verify.py
python -B src/vajra/audit.py
python -B src/vajra/research.py
```

The first command checks the original inventory, reconstructs a temporary private rollback, runs the untouched kit audit and tests, matches the migrated audit, checks paths and syntax, then runs the current suite. It never runs a notebook, model, benchmark or generated solution. The last two commands show audit details. The additional [static tokenizer check](experiments/010/README.md#local-mask-check) needs the pinned tokenizer assets; it is not a model run.

## Continuous integration

GitHub Actions runs two workflows (`.github/workflows/`):

- **CI** (`ci.yml`, on push/PR): compiles tracked Python, validates the experiment registry and frozen config, and shell-checks the worker launcher. These are public-safe checks only.
- **Exp10 smoke controls** (`exp10-smoke.yml`, manual `workflow_dispatch`): the gated first external action of Experiment 010. It builds the isolated CPU evaluator image on a disposable runner and runs the offline reference/empty controls, exporting the five-file control bundle (and a best-effort saved image) as artifacts.

The **full acceptance gate** — 42-file rollback, restored-kit audit, recorded mask fingerprint and current tests — runs **locally** via `python -B tools/verify.py`, because it requires private research files that are intentionally never committed. `python -B tools/check_masks.py` separately recomputes the historical tokenizer check. Neither validates a future 011 corpus.

## Layout

| Path | Contents |
|---|---|
| `AGENTS.md`, `GOAL.md`, `README.md` | Rules, active handoff, entry point |
| `docs/` | Research handoff, roadmap, migration guide; ignored `private/` holds the original GPU runbook |
| `src/vajra/`, `configs/` | Portable Python scripts, public protocol and frozen 010 settings |
| `datasets/009/`, `checkpoints/009/rejected/` | Original training JSONL and unmodified rejected weights |
| `experiments/` | Registry, numbered evidence and run instructions |
| `benchmarks/exp10/` | Isolated CPU worker build and launcher; no benchmark data in source |
| `reports/` | SHA-256 migration inventory, 009 audit, exposure ledger and 010 preflight records |
| `tools/`, `tests/` | Verification, safe reconstruction, preflight, private operator helper and regression tests |
| `archive/` | Numbered legacy notebooks and runners, pilots, original kit, pre-migration notes and duplicate copies |
| `vajra_mi300x_out/` | Ignored intake area for future authorized runs only |

There is no active notebook: the versioned script is authoritative. Do not run archived launchers. Add new runs under `experiments/NNN/runs/<UTC>-<unique-id>/` and index their immutable evidence in the registry. Never recycle a run ID. The [migration guide](docs/migration.md) explains restoration and `.gitignore` boundaries. This workspace is not a Git checkout; ignoring files is not encryption or a backup.
