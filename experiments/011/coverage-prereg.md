# H-C1 pre-registration · generation coverage (2027-01-01, before implementation and lease)

Status: pre-registered. No generation has run under this protocol; the lease requires separate
owner authorization. Follows the lease-3 decomposition and Astra's follow-up advice: the dominant
remaining bottleneck is **generation coverage** (4 bank-A / 5 bank-B tasks with no correct
candidate in `dev11-s-002`), not selector sophistication (residual headroom 2–3 tasks).

## Hypothesis

**H-C1:** strategy-diversified sampling raises oracle coverage **C** (fraction of tasks with ≥1
independently correct candidate) relative to homogeneous resampling at matched ceiling token
budget, on the unambiguous-interface subset of the frozen 100-family bank.

Rationale: homogeneous resampling draws from one behavioral mode; the observed coverage failures
are mode failures (no correct candidate anywhere in 14 draws). Task-independent strategy
diversification changes the decomposition approach, not just the sampling noise.

## Conditions (one lease, two banks, same frozen bank and suites)

Bank fingerprint `d8cabc40…` unchanged; preflight must bind rebuild/freeze/config.

| Bank | Seed | Arms (14 candidates/task) |
|---|---|---|
| C — control | 41092 | G-nothink (1, temp 0) · K8-nothink (8) · G-think (1) · K4-think (4) — identical to lease 3 |
| D — diversified | 41093 | G-nothink (1, temp 0) · **D8-nothink** (4 strategies × 2) · G-think (1) · **D4-think** (4 strategies × 1) |

- **Matched ceiling budget:** identical sample counts and identical per-candidate `max_tokens`
  per corresponding arm; ceiling = samples × max_tokens. Realized generation tokens are measured
  and reported per arm; a realized-budget difference >10% between banks is flagged and the
  comparison qualified accordingly.
- Greedy anchors (G-nothink, G-think) are identical in both banks and serve as the paired
  reference; the contrast isolates the K-arm diversification.

## Strategies (fixed before generation; task-independent)

Authored without inspecting candidate outputs, disagreements, or graded failures; identical for
every task; prepended to the same unambiguous spec render:

1. **Contract-first:** "Before coding, restate the exact input/output contract and list the edge
   cases (empty input, single element, duplicates, extremes). Then implement to that contract."
2. **Decomposition:** "Decompose the problem into small helper functions with clear
   responsibilities, then compose them into the required entry function."
3. **Simple-correct-first:** "Implement the simplest obviously-correct version first (brute force
   is acceptable). Only refine it if the specification demands it."
4. **Boundary-check:** "After writing the function, mentally trace it on boundary inputs (empty,
   single element, repeated values) and fix any mismatch before answering."

No strategy references any task family, candidate behavior, or acceptance content.

## Endpoints and decision rule

- **Primary:** paired coverage C_D vs C_C on the 65-task unambiguous subset — per-task coverage
  indicators, discordant gains/losses, exact two-sided McNemar; gross coverage gains and losses
  reported separately (net can conceal churn).
- **Secondary:** delivered S under the frozen S11 selector in each bank (same factorial grading
  pipeline, selections frozen and sealed before independent grades); interface validity rate;
  realized tokens; per-strategy coverage contribution (diagnostic only).
- **Adoption (development screen only):** C_D − C_C ≥ +2 tasks, interface-validity drop ≤ 5 pp,
  realized-budget difference ≤ 10%. **Falsified** if C_D ≤ C_C. Delivered-S improvement is
  secondary — coverage is the target of this experiment.
- Any adopted diversification is a development-screen result; untouched confirmation families
  remain required for promotion. Fresh candidates on these 100 families are prospective
  replication, never holdout validation.

## Integrity

- Strategies and arm definitions committed and hashed before the lease; config fingerprint bound
  by preflight; no mid-lease edits.
- Private grading feedback stays outside generation and repair; no grade-derived prompt content.
- Grading reuses the sealed two-stage pipeline (public evidence → freeze → seal → independent);
  S11 is the delivered selector; the 35 multi-arg families are reported separately with their
  interface-validity rates.
- Lease ops per standing protocol: smoke-gated render, per-arm deadline guards, hash-verified
  pull into ignored-local `vajra_mi300x_out/<run-id>/`, pod shutdown + token invalidation +
  temporary-gist deletion at lease end. Expected generation ~12–14 min (2 × 1400 candidates).

## Protocol deviation — lease 4, run dev11-c-001 (2027-01-01, recorded before results)

**What happened:** the deadline guard skipped bank B's `D4-think` arm. Bank A (control) completed
1400 candidates; bank B (diversified) completed **1000** (G-nothink, D8-nothink, G-think only).
Pull hash-verified; pod shut down; token invalidated; generation elapsed 465.5 s.

**Cause:** the lease clock starts at pod provisioning (11:57:54 UTC), but generation began
~12:44 UTC — ~46 min elapsed in the provisioning→dispatch handoff gap. The guard correctly
refused an arm whose estimated finish (~12:55) exceeded the lease deadline (12:53:54). The guard
worked as designed; the operational lesson is to dispatch immediately after provisioning.

**Consequence for the pre-registered design:** the primary 14-vs-14 paired coverage comparison is
**not evaluable as pre-registered** — the diversified bank is missing exactly its diversified
thinking arm, so any full-bank coverage difference is confounded by candidate count and arm
composition. **No adoption/falsification verdict will be issued from this run.** The pre-registered
"realized budget ≤10%" criterion is also moot for the full banks (D8-nothink alone realized +78%
tokens vs K8-nothink: strategy prompts lengthen outputs; ceiling budget was matched).

**What will be reported instead (clearly labeled):**
1. Descriptive full-bank numbers (control 14 vs diversified 10) with the confound stated — not a
   hypothesis test.
2. A **post-hoc balanced diagnostic**: both banks contain the same 10-candidate skeleton
   (G-nothink + K8/D8-nothink + G-think). The D8-vs-K8 coverage contrast on that skeleton is
   balanced and isolates nothink diversification; it was not pre-registered and is reported as a
   diagnostic only.
3. Selector factorial and interface validity per bank, as usual.

**Recovery (requires new owner authorization):** a fresh lease regenerating both banks with prompt
dispatch (generation needs ~12 min of the hour), or a redesigned token-capped D4 arm. Nothing from
this run may be laundered into the pre-registered verdict.
