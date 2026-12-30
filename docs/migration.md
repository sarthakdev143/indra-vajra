# Migration and rollback · 2026-12-30

`reports/migration.json` records `original`, `stored`, `bytes` and `sha256` for every one of the 42 original files (138,291,977 bytes). For changed root instructions the stored path points to the pre-edit copy, not the new working document. The original operator runbook moved unchanged to ignored `docs/private/GPU_ACCESS.md`. No original file was deleted. `archive/pre10/plan-transition.md` is a transitional plan, not a prior result.

| Former location | Canonical location |
|---|---|
| `Indra-Vajra-01..04.ipynb` and corresponding run JSON | `archive/001..004/` and `experiments/001..004/evidence/` |
| `l r.json` | `archive/001/duplicates/` |
| Early routing ZIPs, DOCX | `archive/pilots/`, `archive/pre10/` |
| MI300X notebook + `tools/run_exp09.py` | `archive/009/` together. Historic upload layout only; unsafe for live use |
| HumanEval report and training rows | `experiments/009/evidence/stage1/`, `datasets/009/` |
| `vajra_mi300x_out/` | `experiments/009/evidence/mi300x/` for the report, diagnostics and log; `checkpoints/009/rejected/` for the adapter |
| Original collaborator ZIP and directory | `archive/010/`; working code in `src/vajra/`, `tests/`, `benchmarks/exp10/` |
| Original handoff, rules, goal and kernel helper | `archive/pre10/`. Read the current handoff in `docs/` instead |

**Duplicates:** one group among standalone files: `l r.json` = `indra-run-20261227-232501-821947.json` (SHA-256 `b6c5e048eef698cddab2f13c53b9186fc78f8dba8569f4685976d87c1000466a`). Including decompressed ZIP members there are 48 repeated-hash groups, including all 13 extracted kit files. `!/` in the manifest denotes a ZIP member at its original path. The DOCX is treated as one document. No deduplication or extraction of executable weights was required.

## Verify or reconstruct

```powershell
python -B tools/restore.py
python -B tools/restore.py --to "..\indra-before-010-private"
```

The second command is optional. Use a **new**, owner-only, non-synced destination outside any Git checkout. It validates the pinned manifest and all sources before copying, refuses existing destinations, checks every reconstructed file, and does not change the reorganized project. That copy includes the legacy access notes and does **not** include the new ignore rules. Do not publish it. Restoration covers file contents and relative names, not NTFS metadata or historical runtime environments. If interrupted, keep the partial copy and choose a different fresh directory.

The kit intentionally retains its old relative paths in the archive. `tools/verify.py` tests it in the reconstructed layout. Run `python -B src/vajra/audit.py` in the current tree instead. Before sharing any files, inspect the exact allowlist and protect the private tree and its backups using OS permissions. Never upload the whole repository as a build context or to a model host.
