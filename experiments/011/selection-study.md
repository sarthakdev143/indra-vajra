# 011-S cached-bank selector study · dev11-s-001

Date: 2027-01-01. Inputs: the frozen PUBLIC evidence and the sealed independent grades of grading
006 (seal `10c91a7a…`). The selector replay reproduces the frozen selections exactly (0 mismatches).
Grades are used **only post-hoc** to identify which greedy misses were rescuable and to measure
counterfactuals; they feed no selector input. Per-task detail is ignored-local
(`vajra_mi300x_out/dev11-s-001/selection_study.json`); this document is aggregate-only.

Scope: the 65 unambiguous-interface tasks. The 35 protocol-invalid multi-arg families are excluded.
Baseline: G 55/65, C 60/65, S 55/65 — 10 greedy misses, 5 rescuable, 0 false vetoes, 0 overrides.

## Findings

1. **Public gates never filtered a wrong greedy.** All 10 independently-wrong greedy candidates
   survived stop-reason, interface and public-example checks; no independently-correct candidate
   was rejected at any public gate. *(Correction, 2027-01-01: the worker's `public_ok` is identical
   to the interface check — there are no public input/output examples at all, so this gate is
   vacuous rather than merely weak. Candidate H-S3 for a later pass.)*
2. **Property coverage is sparse.** 44/65 tasks bind **zero** spec-derived properties (21 bind ≥1).
   The cluster score is `size × property-passes`, so on zero-property tasks every cluster scores 0,
   all clusters tie, and the greedy-preference tie-break always wins. Agreement size is annihilated
   exactly where it is the only available evidence.
3. **Keyword over-binding of properties.** The `preserv` (output-is-subsequence) rule binds on 6/65
   tasks through incidental "preserving …" wording in prompts. *(Correction, 2027-01-01: it is
   semantically valid for **none** of the 6 — sorting reorders elements, so `stable_sort` fails the
   order-preserving subsequence property on a boundary case; the original "valid for 1" was an
   artifact of 12 probe draws.)* On 5 of the 6 it rejects every candidate (correct ones included),
   no cluster remains eligible, and the selector falls back to greedy. 14/65 tasks overall took
   that fallback path.
4. **Decomposition of the 5 rescuable misses:** 3 lost on zero-score ties with an eligible correct
   cluster present; 2 lost to the false property binding above; 0 lost at public gates.

## Counterfactuals — post-hoc diagnostics, NOT promotion evidence

Any rule change must be pre-registered and re-tested on fresh generated data; nothing here is a
tuned selector or a claim on new data.

| Variant (mechanics on public evidence only) | S /65 | False vetoes | Tasks changed |
|---|---|---|---|
| Frozen selector | 55 | 0 | — |
| Cluster size as secondary tie-break on equal scores | 57 | 0 | exactly 2, both wrong→right |
| Strict-majority (>K/2) agreement override | 55 | 0 | 0 |
| Unbind the false property + size tie-break | 58 | 0 | 3 total, all wrong→right |

- The documented strict-majority override could have rescued **none** of the 5: the largest correct
  clusters were 6/14 and 7/14 (not >K/2), and the third score-loss task's correct cluster was a
  singleton.
- Of the 2 remaining rescuable misses after both structural fixes: one has a correct cluster tied
  3–3 with greedy's wrong cluster (greedy-preference keeps greedy); one has a **wrong** majority
  cluster (8/14) against a correct singleton — agreement actively supports the wrong answer there.
- Agreement is common but not reliable: 58/65 tasks have some cluster ≥K/2, and at least one
  majority cluster is wrong. Majority alone is unsafe as an override.

## Conclusion

The 5-task headroom is a **selection-evidence defect, not a weight deficit**:
(a) properties are sparse and sometimes semantically mis-bound, (b) the score formula discards
agreement size whenever no properties pass, (c) tie-breaking always prefers greedy. The 5
unrescuable misses (no correct candidate in the bank) plus the 2 agreement-resistant rescues are
generation/evidence problems that selection rules cannot fix.

Recommended hypotheses to **pre-register** for the next corrected-render lease (not adopted here):
- **H-S1:** cluster size as a secondary score/tie-break dimension (rescued 2/5 post-hoc, 0 harm).
- **H-S2:** spec-level property binding — a prose keyword may bind a property only when the
  property's semantics match the specification (the `preserv` over-binding affected 6/65 tasks).
- Keep prefix isolation and the seal chain unchanged; re-measure G/C/S on fresh generations before
  any claim. The corrected-render lease also validates the 35 protocol-invalid families and
  re-tests the agreement override on valid data.

Reproduce: `python -B tools/study011s.py` (private tool; reads ignored-local evidence only).

## Addendum (2027-01-01): pre-registered and implemented

H-S1/H-S2 were pre-registered and implemented behind the test gate the same day (see the
[follow-up README](README.md#pre-registration--h-s1--h-s2-2027-01-01-before-implementation)).
The guarded author-time derivation dropped 19 mis-bindings across 19 families (the 6 `preserv`
cases plus 13 others, including two properties that could never pass their runtime type-guard).
Post-hoc diagnostic of the implemented selector on this cached subset — **not** validation:
S 55→58/65, exactly 3 selection changes (all wrong→right), 0 false vetoes, no other changes.
First valid test awaits the owner-approved corrected-render lease.

## Validation outcome (2027-01-01, lease 3 · dev11-s-002)

The corrected-render lease ran with two independently seeded banks and the pre-registered 2×2
factorial. On fresh data the size tie-break (H-S1) delivered +3 (bank A) and +1 (bank B) over
greedy on the clean subset, with **zero false vetoes and zero regressions** in every selector;
the declaration fix (H-S2) changed no selection (S01≡S00, S11≡S10) — neutral here, kept for the
defect class it removes. Paired S11-vs-S00: +1 rescue / 0 regressions per bank, McNemar p=1.0
(underpowered). All adoption criteria passed; adopted as a **development-screen result only**, not
promotion. The study's core conclusion held — the headroom was a selection-evidence defect — and
the remaining bottleneck is now generation coverage (4–5 tasks/bank with no correct candidate).
Full numbers: [follow-up README](README.md) and ignored-local
`vajra_mi300x_out/dev11-s-002/{report.json,report_b.json}`.
