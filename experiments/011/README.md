# Experiment 011 — capability distillation + cognitive core (PROPOSAL, not run)

Status: **consultation recorded; proposal only.** No 011 training, GPU or model score. Owner authorized
open R&D and frontier-teacher use on 2026-12-31 (see `docs/indra_vajra_handoff.md` §1). A GPU
lease for training still requires separate authorization.

## Goal
Close the capability gap between the pinned base `Qwen/Qwen3.5-4B` and the named frontier
targets (DeepSeek V4 Flash, Kimi K3) on coding first, then general capability, while keeping
the shipped artifact self-contained (no parent-model runtime dependency).

## Research decision
Read the [consultation and proposed experiments](consultation.md) and [training trace contract](trace-v2.md).
The [original brief](../../docs/consult_astra_011.md) is not evidence that a method works at 4B.
MindForge and s1 used much larger students. Neither extra reasoning nor LoRA retention is guaranteed.

## Data gate — v2 admission fixtures implemented, not ready for SFT
`src/vajra/ingest.py` implements part of the [trace contract](trace-v2.md): fingerprint joins,
control/image fields, required seal field on independent receipts, check-set matching, pass-only
admission; conflict quarantine; empty/timeout/truncation exclusion; linked-probe requirement;
same-context preference pairs; write-once export. 21 gate tests (`tests/test_ingest.py`) cover the
three reproduced v1 bugs plus forged/missing receipts, ID aliases, unapproved splits, swapped code,
wrong suite/image, partial/empty check sets, pre-seal grading, hidden feedback, unlinked probes,
timeout, truncation and empty generations. `src/vajra/distill.py` remains a **v1 fixture, never
training evidence**. Worker-side sandbox isolation and the family/exposure custodian still require
live controls before any collection; do not send unapproved tasks to teachers.

## Follow-up decision · proposed, not run

**Spend the first authorized lease on 011-S, not SFT.** This refines the initial 16-task design
before registration. It is not the independent Gemini review. Keep 010 and any already sealed
bank unchanged. Require fresh authorized isolated CPU controls before GPU use.

### 011-S: refute rather than vote

Use 20 independently authored, anchor-free development functions from 20 disjoint families.
Freeze the public contracts, input domains, generator, seeds, rules, budgets and a separate
independently authored acceptance suite before inference. No teacher or benchmark tasks.

1. Freeze a small library of necessary conditions tied to **explicit public clauses**.
   “Reorder all input elements” entails multiset preservation, not ascending order. Start
   with three in-domain inputs (boundary, typical, seeded random) from the public spec and
   run seed. Ask the frozen 4B once, **before seeing solutions**, for up to three additional
   typed probes and property IDs in 192 tokens. Deduplicate. Reject ambiguous bindings,
   guessed answers and arbitrary test code. Only the deterministic library can certify a
   violation. If no clause binds, inputs may reveal disagreement but cannot resolve it.
2. Generate greedy `g` plus three seeded draws, each with the same 512-token cap, thinking
   off and otherwise the [initial sampler](consultation.md). Record cutoff and parse failures.
   On the isolated CPU worker, **reject** invalid outputs/interfaces and reproducible
   violations of certified constraints on valid inputs. **Survive** means valid with all
   applicable checks complete and no refutation. **Inconclusive** (worker fault, missing
   receipt, inconsistent replay) is neither. No switch or vote on an incomplete prefix;
   withhold its result and the lease decision rather than treating missing data as a loss.
3. **K2:** switch from `g` to the alternative only if `g` is eliminated and the alternative
   survives. Both survive → keep `g`; both rejected → record unsolved. Agreement between
   two cannot break a disagreement. For K3/K4, use the same elimination rule and prefer `g`
   if it survives, otherwise the first survivor. Separately test an agreement override:
   group **survivors only** by identical complete, successful, contract-normalized output
   vectors on nonempty shared probes. Pick the lowest index in a cluster only if its size
   exceeds half the **original** K, otherwise keep the initial choice. Never count crashes
   or reinstate a rejected candidate. Do not deploy the override on faith.
4. Recompute every selector using **only its prefix**. Store probes, candidates, decisions,
   reasons, costs and timings. Seal all choices before independent offline grading of every
   candidate, including rejected and unselected ones. No hints, retries or updates from
   grading. Compare greedy, validity-only, seeded properties, seeded + 4B probes and
   the K3/K4 agreement override on the same bank. Keep grades separate from generation logs.

**Deployment implication:** for the conservative policy, check greedy before buying another
draw. If it survives, even a perfect alternative cannot change that selection. With no
applicable property, also skip the probe call. Still generate the full bank in the study:
otherwise we cannot measure what was missed. Charge each arm for all probes it uses.

Report `G` (greedy), `Ck` (any passing candidate, post-grade only), `Sk` (selected pass),
`Ck−G` (available rescues), `Ck−Sk` (missed opportunities including regressions), `Sk−G`
(net benefit), switches, rescues/regressions, inconclusive checks, truncation, actual tokens
and wall time per solve. Show raw counts out of 20. Audit any veto of an independently passing
candidate; a conflict can indicate a bad rule or a weak grader. Without separate checks one can
report disagreement, not accuracy. The additive [selector fixture](../../src/vajra/selector.py)
is not this policy.

The ceiling is `20 × (4 × 512 + 192) = 44,800` generated tokens versus 44,032 originally.
At **hypothetical** 25 decode tok/s this is 29.9 minutes before overhead. Time the actual
generator independently of training. The new `G512` is not the historical `G1024` score.

**One lease-allocation trigger:** if greedy misses at least nine of the 20 and **none**
is rescued anywhere in K4 (`C4 = G`), prioritize a weight experiment. No selector could
add a solve from that bank. Require complete evidence, no cutoff in any of the four draws
on any miss, and a runnable greedy plus two runnable, pairwise structurally distinct
alternatives on **every** miss. Freeze the diversity check before generation: all three
must return normally on at least one common valid seeded input and have distinct Python
function-body AST shapes, ignoring locations, identifier spelling, docstrings and literal
values, preserving operators and control flow. This screens out cosmetic copies; it cannot
prove algorithmic diversity. If the checks fail, diagnose the bank, don't drop rows.

I would pay for more of this sampler if it could recover one in four greedy misses.
At nine independent misses with that conditional recovery rate the chance of zero is
`0.75^9 = 7.51%`. This is a spending heuristic, not a powered claim of negligible headroom:
even zero recoveries in 20 independent tasks gives a one-sided 95% upper bound of **13.9%**
on per-task recovery under an iid model. If `C4` rises but `S4` does not, study selection on
the cached bank instead. Post-grade changes are exploratory; retest on fresh data.

### 011-W: breadth first, depth only for distinct decisions

512 is a pilot, not a sample-complexity claim. **128 families is a floor, not a quota.**
For 256 windows, give each of 128 families one direct task and one different task requiring either
a real failure-conditioned repair (96) or a discriminating probe (32). For the other 256
use separate families: 128 varied direct tasks, 32 composition tasks and 96 verified replay
windows. Total: 288 direct, 96 repairs, 32 probes, 96 replay. Keep siblings together, ≤4
windows per family, one supervised next action per task. A second example should change a
decision (e.g. preserve vs coalesce duplicates), not paraphrase the same solution. Interleave
the groups, don't train on each in succession. If capped at exactly 128 families, the same
counts fit: 96 × (two direct, repair, replay) + 32 × (two direct, probe, composition).
Never manufacture a failed draft or duplicate a win to fill a slot.

**Later matched test (uncapped design):** replace only the focal 256 with 64 families × 4: two distinct
direct tasks each, plus two repairs in 32 families and a repair and a probe in the other
32. Same action counts, more lifecycle depth. Hold the other 256 fixed and disjoint.
Match difficulty, supervised tokens by role, updates and evaluation cost. Compare paired
fresh-family greedy gain in points per 100k actual unmasked tokens, subject to retention,
and report separate recovery accuracy and GPU time. No optimal ratio is established.

**Throughput fallback:** at 200 **total training** tok/s the original 20-minute block
allows `(1,200−240) × 0.8 × 200 = 153,600` input-plus-target tokens. A 256-window tier
fits only at ≤600 tokens/window on average. At 625, prefreeze 240 complete windows:
128 direct + 16 contrastive + 40 repairs + 8 probes + 48 replay = 150k tokens at that
mean, 30 updates at batch eight. This adds a tier **before** registration, never a mid-run
cut. Include padding and optimizer time in calibration; if nothing fits, abort. Drop redundant
windows before narrowing context; never truncate feedback or targets. With microbatch one and
dynamic lengths, lowering a maximum above the actual lengths saves no tokens.

**Pre-SFT blocker:** in [ingest.py](../../src/vajra/ingest.py#L165-L183), fixtures reproduced
repair windows with only prompt and answer, and probe links without supervised probe windows.
Validate causal prefixes, worker observations, target-only masks and per-action counts after
export before calling this a lifecycle corpus. The 011-S development bank never enters ingestion.
Any 011-W lease requires separate approval, validated training data and fresh controls.
Keep the [strict disjoint promotion policy](../../docs/roadmap.md#promotion-policy).

## Integrity
No fabricated scores; no benchmark oracle in selection/grading; no hidden-test feedback; no
training on blind tasks; preserve failures, pairs, configs, costs, checksums in fresh run dirs.

## Follow-up decision (reconciled Astra + Gemini, proposed not run)
Both advisors converge on **search-first**; Gemini cross-check recorded in [gemini.md](gemini.md).
Reconciled first lease = a **4-arm base-only diagnostic** on ~100 fresh, family-disjoint,
execution-verified tasks with **batched** inference (vLLM/SGLang) on MI300X:
`G-nothink` (1x1024), `G-think` (T0.6, 1x4096), `K8-nothink` (8x1024), `K4-think` (4x4096).
Native thinking is an arm, not deferred (Gemini); equal per-candidate budgets (Astra). Measure
G / Ck / Sk per arm plus headroom, regret, delivered gain, false vetoes and cost; grade every
candidate only AFTER selections freeze. Calibrate decode AND training throughput in-lease;
verify the DeltaNet chunked-kernel path; abort training if kernels are broken.
Selector + metrics implemented deterministically in `src/vajra/search.py` (hard filter →
spec-derived properties → CodeT dual-agreement clusters → greedy-first / injected differential
trace), tested in `tests/test_search.py`. Ingestion v2.1 fixes the five Gemini-found bugs
(repair context, zero-anchor admission, public-pass/independent-fail pairs, non-fatal unlinked
probe + ancestor chain, turn-history invariants); 27 ingestion gate tests.
Weight transfer (011-W) and RLVR stay conditional on the diagnostic; corpus scales to hard-mined
thousands of compact-reasoning windows only after the pipeline is validated. No training, GPU or
score in this pass.

## Task bank (authored, validated; scaling to 100)
`src/vajra/bank.py` authors fresh, family-disjoint, **anchor-free** coding tasks aimed at real
laptop utility (list/string/math/dict manipulation), each with an independent acceptance suite
(>=4 boundary + >=32 seeded cases + metamorphic properties) and >=2 plausible mutants that the
suite must catch. **Frozen cohort: 100 families**, all validated (reference passes own suite;
every mutant caught); ids `vajra/011/<family>`, disjoint from the MBPP dev/blind cohorts. Public
specs `experiments/011/bank/tasks.json`; suites/references in `bank/private/` (gitignored);
freeze record `bank/freeze.json` binds the bank fingerprint (`d5970478…`), family list and
per-task check counts, and `configs/exp011s.json` carries the same fingerprint. Dict-valued
outputs are JSON-safe (string keys / pair lists) so suites survive serialization.
`tests/test_bank.py` (5 tests) covers validation, decontamination, hash stability, write-once
export and lease-budget math. `src/vajra/preflight11.py` (+6 tests) re-derives the trusted bank
and requires fingerprint agreement across rebuild/freeze/config, anchor-free public tasks,
suite-hash integrity and public/private separation before generation. Worker controls
(`benchmarks/exp11/controls.py` + `worker.sh`, syntax-checked) assert known-good reference passes,
empty fails and every mutant caught on the isolated worker; trusted controls passed locally.
Config fixes the 4 arms, batched vLLM serving and in-lease calibration gates; private runner
scaffold `tools/run011s.py` (gitignored, not live-tested). **Live worker controls PASSED**
2026-12-31 on a disposable Actions CPU worker (gated `Exp11 bank controls`, run `52840627766`,
id `dev11-check-001`): rebuild + preflight fingerprint bind + `all_pass=True` over 100 tasks /
3600 checks. Selection-evidence chain complete: `probes.py` (spec-derived inputs + metamorphic
properties, distinct seed from the suite) → `search.select` → `grade11.freeze` (write-once) →
post-hoc `grade11.aggregate` (G/C/S + vetoes/overrides). The first batched generation lease was
consumed on 2026-12-31; its grading results are below.

## Diagnostic results · dev11-s-001, grading 006 (2026-12-31)

The 1400 candidates from the second lease were re-graded with the fixed harness (unambiguous
render, stop-reason acceptance, type-guarded total properties, fail-closed sandbox, total
serialization, fingerprint clusters). Public probe evidence first, selections frozen and sealed
(`10c91a7a…`), then independent grading of every candidate bound to that seal (CI run
`52991142052`, success). Report: ignored-local `vajra_mi300x_out/dev11-s-001/report.json`.

| Cohort | n | G | C | S | Headroom | Regret | Delivered | False vetoes | Overrides |
|---|---|---|---|---|---|---|---|---|---|
| All tasks | 100 | 58% | 84% | 75% | 26 pp | 9 pp | 17 pp | 0 | 17 |
| Unambiguous-interface subset | 65 | 55/65 (84.6%) | 60/65 (92.3%) | 55/65 (84.6%) | 5 tasks (7.7 pp) | 7.7 pp | 0 | 0 | 0 |

**35 tasks belong to multi-arg families whose generation was protocol-invalid under the old
render** (missing interface). Their grades are reported for completeness but are not capability
evidence; the all-task row must not be read as a model score. The 17 successful overrides all
occurred in that invalid cohort, so the agreement override remains untested on valid data.

On the clean subset the selector delivered nothing: `S = G` while `C − G = 5` tasks. The
pre-registered decision rule applies — *"If C4 rises but S4 does not, study selection on the
cached bank instead"* — so the next step is prefix-only selector analysis of those 5 rescuable
misses, not a weight experiment. A corrected-render full-bank generation still needs one
authorized lease to validate the 35 invalid families. No training, no promotion.

## Cached-bank selector study (2027-01-01)

That analysis is complete: [selection-study.md](selection-study.md). The headroom is a
selection-evidence defect, not a weight deficit — zero-property tasks make every cluster score 0
(so greedy-preference wins all ties), and a prose-keyword property (`preserv`) mis-binds on 6/65
tasks, rejecting all candidates and forcing the greedy fallback. Post-hoc counterfactuals
(diagnostic only): a size-aware tie-break rescues 2/5 with zero harm; the strict-majority override
rescues 0/5. Two hypotheses (H-S1 size tie-break, H-S2 spec-level property binding) are
pre-registered below for first valid testing on the corrected-render lease. No selector change has
been adopted from the diagnostic set.

Additional observation (not a hypothesis yet): the worker's `public_ok` is currently identical to
the interface check — there are **no public input/output examples** in the pipeline, so the
"public examples" gate is vacuous. This explains why no wrong greedy was ever public-gate-rejected.
Real public examples are a candidate H-S3 for a later pass; they are out of scope here.

## Pre-registration · H-S1 / H-S2 (2027-01-01, before implementation)

Frozen hypotheses for the next corrected-render full-bank lease. The diagnostic set
(`dev11-s-001`) motivates them but is **not** validation data; nothing is tuned on it, and the
implementation is frozen before the lease runs.

- **H-S1 — size-aware tie-break.** Cluster ranking becomes `(size × property-passes, size)`
  lexicographic: property score stays primary; agreement size breaks score ties (in particular the
  all-zero ties on zero-property tasks). Greedy-preference among fully-tied clusters, the hard
  filter, property eligibility, the injected trace-judge tie-break and the seal chain are unchanged.
  Diagnostic prediction (post-hoc, not evidence): rescues 2 of the 5 clean-subset rescuable misses,
  0 false vetoes, no other selection changes.
- **H-S2 — spec-level property binding.** Prose keywords no longer bind properties directly for
  bank families. Each family carries an author-time declaration: a prose-matched property is
  declared only if its **runtime-guarded** form holds for the trusted reference on **every**
  boundary, seeded and probe input (validated in trusted author code, exactly like suite
  validation). The declaration is a frozen per-family keyword list re-derived and checked by a
  gate test; selection uses only the public declaration, never references or answers. The public
  task export is unchanged, so the frozen bank fingerprint, freeze record, config and preflight
  are untouched.
  *Correction (2027-01-01, derivation before implementation):* the original prediction that
  `preserv` would remain bound for `stable_sort` was **wrong** — sorting reorders elements, so the
  order-preserving subsequence property is invalid there too (the study's "valid for 1 of 6" was an
  artifact of 12 probe draws that did not expose it; a boundary case fails). `preserv` is dropped
  for all 6 prose-matching families. The guarded derivation also drops 13 further mis-bindings
  across 13 families (`sum of` on digit_sum/sum_squares/zip_add/dict_values_sum, `product of` on
  dot_product, `maximum` on running_max, `distinct` on the 4 set-op families, `ascending` on
  bsearch/primes_below/dict_keys_sorted — the latter two fail the list type-guard at runtime).
  19 removals total; no declaration adds a property that prose did not match.
- **Validation protocol.** One owner-approved corrected-render full-bank 4-arm lease (smoke-gated
  render, same frozen bank and suites). Public evidence → freeze → seal → independent grading →
  G/C/S + false vetoes + overrides, reported for the unambiguous subset and the 35 previously
  invalid families separately. H-S1/H-S2 are evaluated by a 2×2 selector factorial on the **same
  fresh candidates** (see the pre-lease amendment below): S00/S10/S01/S11 all computed from public
  evidence only and frozen before grading; primary endpoint is paired S11 vs S00.
- **Adoption / falsification.** Adopt only if, on fresh data: false vetoes do not increase, S ≥ G
  with delivered gain > 0 on the unambiguous subset, and no protocol-invalid generation remains.
  Falsified if the size tie-break increases false vetoes (wrong majorities exist — the study found
  an 8/14 wrong majority) or the declarations drop properties that were semantically valid.
- **Integrity.** Prefix isolation unchanged; grades never feed selection; no promotion from the
  diagnostic set; the 011 development bank never enters ingestion.

## Implementation status (2027-01-01)

H-S1/H-S2 implemented behind the test gate (`search.py` score tuple; `probes.py` `SPEC_PROPS` +
`derive_spec_props` + shared `_guarded`); 105 local tests pass, including a gate test that
re-derives the declarations and a gate test that every declared property holds for the reference
on all inputs. The public worker needs no change (it calls `properties_for`). Post-hoc diagnostic
of the implemented selector on the cached clean subset (restriction of cached property verdicts to
the new declarations; **not** validation): S 55→58/65, exactly 3 selection changes, all
wrong→right, 0 false vetoes, no other changes — matching the predicted ceiling. The 2
agreement-resistant rescues remain. Implementation frozen; first valid test is the
owner-approved corrected-render lease.

## Pre-lease amendment (2027-01-01, after Astra follow-up, before freeze)

[Astra's follow-up advice](consultation-followup.md) was relayed before dispatch and is recorded
verbatim. Amendments adopted in writing before the lease freeze:

1. **H-S2 authoring independence (critical fix).** The original derivation vetted declarations on
   `boundary + gen(Random(41090))` — which **are** the private acceptance suite inputs. Per Astra's
   condition, declarations were rebuilt under an independent authoring protocol:
   `gen(Random(431090))` (disjoint from suite seed 41090 and suite boundary constants) plus the
   public probe inputs. The rebuilt declarations are **identical** (32 prose-matched properties
   proposed, 13 retained, 19 rejected); a gate test now asserts authoring/suite input disjointness.
   Binding decisions use no candidate behavior and no acceptance outcomes; declarations are frozen
   in committed code before generation; retained properties are exercised (guard passes) on every
   authoring input. H-S2 is classified honestly as **anchor-free, reference-vetted public
   specification metadata** — not pure specification-only inference. Long-term direction: positive
   semantic contracts by construction (reference validates the contract, never determines it).
2. **2×2 factorial instead of two selectors.** Freeze S00 (old ranking + old prose binding),
   S10 (new ranking + old binding), S01 (old ranking + vetted declarations), S11 (combined) on
   identical candidate evidence, all before independent grading; seal binds S11. **Primary
   endpoint:** paired S11 vs S00 on the unambiguous subset — discordant rescues/regressions, exact
   two-sided McNemar, opportunity capture (S−G)/(C−G), gross rescues and regressions reported
   separately; a positive delivered-gain result must beat **both S00 and greedy**; component
   contrasts and interaction are secondary. Dry-run on the cached 001 bank (post-hoc diagnostic):
   S00 55/65, S10 57/65, S01 55/65, S11 58/65 — the +1 interaction is the task needing both fixes.
3. **H-S1 unchanged; safety measured, not guarded.** No margin or majority guard (uncalibrated; a
   strict >K/2 guard would pass the observed wrong 8/14 majority and block the correct 6/14 and
   7/14 clusters). Report winning-cluster size and lead over greedy, zero-*applicable* vs
   zero-*passed* property decisions, and full override accounting (rescues, regressions,
   wrong→wrong). Zero false vetoes under zero overrides is not evidence of override safety.
4. **H-S3 excluded from the primary condition.** Public examples are behavioral anchors; adding
   them answers a different question. A selection-only H-S3 condition may be pre-registered
   separately on the same fresh bank (no GPU needed); end-to-end H-S3 needs fresh matched
   generation. The vacuous `public_ok` (= interface check) is reported as such, not as an
   independent verifier.
5. **Replication draw — owner-approved 2027-01-01.** A second independently seeded K=14 bank
   (seed 41091; primary bank A seed 41090) is generated in the same lease with the same loaded
   model, sequential arms, identical budgets and per-arm deadline guards. Separate files
   (`candidates_b.jsonl`), separate grading stages (`dev11-grade-pub-007b` / `dev11-grade-ind-007b`)
   and report (`report_b.json`, role=replication). Bank B measures selector stability across draws,
   persistence of majority errors and coverage variability; it is secondary and the two banks are
   **never pooled into K=28** for the primary result.
6. **Honest framing.** Fresh candidates on the same 100 families are prospective replication on a
   development distribution, not untouched-holdout validation; promotion reserves untouched
   families. If the decomposition persists, generation coverage (5 unrescuable misses) is the
   larger remaining bottleneck, not selector sophistication.

## Lease 3 results · dev11-s-002 (2027-01-01)

One authorized MI300X lease, pod `…270101071106`: both banks generated in **605.9 s**, 1400
candidates each, **zero skipped arms**, interface smoke 3/3; pull SHA-256-verified; pod shut down,
token invalidated. The corrected render restored protocol validity for the 35 multi-arg families:
interface-OK 420/490 (bank A) and 421/490 (bank B) versus ~0 under the old render; the remaining
failures are genuine contract-following failures, not protocol defects. Grading: public stages
`dev11-grade-pub-007/007b`, all four selectors frozen before the sealed independent stages
`dev11-grade-ind-007/007b`; temporary gists deleted. Reports: ignored-local
`vajra_mi300x_out/dev11-s-002/{report.json,report_b.json}` (registered artifacts).

**Unambiguous subset (65 tasks), task counts:**

| Bank | G | C | S00 = S01 | S10 = S11 | S11 overrides (rescue / wrong→wrong / regression) |
|---|---|---|---|---|---|
| A (primary, 41090) | 56 | 61 | 58 | **59** | 3 / 0 / 0 |
| B (replication, 41091) | 56 | 60 | 56 | **57** | 1 / 2 / 0 |

All-task rows (100): A — G 86, C 95, S00 88, S11 91; B — G 86, C 94, S00 86, S11 89.
**Zero false vetoes and zero regressions for every selector in both banks.**

**Primary endpoint (paired S11 vs S00, clean subset):** +1 discordant rescue, 0 regressions in
each bank; exact two-sided McNemar p = 1.0 in both (one discordant pair per bank — directionally
consistent, **not** statistically significant); opportunity capture 0.60 (A) and 0.25 (B).
S11 beats both S00 and greedy in both banks.

**Attribution:** S01 ≡ S00 and S11 ≡ S10 exactly (identical selection fingerprints in both banks).
**H-S1 carries the entire delivered effect on fresh data; H-S2 is neutral here** — it removes a
real mis-binding class (19 declarations) with zero harm, but changed no selection on these draws.
The cached-bank interaction (+1 needing both fixes) did not reproduce. Agreement behavior varies
by draw: bank A's old selector already rescued 2; bank B's old selector made 2 wrong→wrong
overrides — the replication draw was worth its cost.

**Pre-registered adoption criteria — all pass:** false vetoes did not increase (0 everywhere);
delivered gain > 0 on the unambiguous subset (+3 A, +1 B); S11 beats S00 and greedy; no
protocol-invalid generation remains. **Adopted as a development-screen result only.** This is
prospective replication on the development distribution with p = 1.0 — not promotion; the
roadmap's untouched confirmation sets remain required for any weight or system claim.

**Remaining bottleneck is generation coverage, as predicted:** 4 (A) / 5 (B) tasks have no correct
candidate in the bank; residual selector headroom is only 2 (A) / 3 (B) tasks. Next lever per the
follow-up advice: diversified generation strategies vs homogeneous resampling at matched token
budget, with oracle coverage C as the primary diagnostic endpoint — a separate pre-registered,
owner-approved lease.

## H-C1 coverage experiment — pre-registered and staged (2027-01-01)

[coverage-prereg.md](coverage-prereg.md) fixes the hypothesis, conditions, endpoints and adoption
criteria before any generation: one lease, two banks on the same frozen bank — control (seed
41092, lease-3 arms) vs diversified (seed 41093, four task-independent strategy prompts splitting
the K-arms), matched ceiling budget, paired coverage C as the primary endpoint. Implementation
staged behind the test gate: `configs/exp011c.json`, strategy-aware `generate.py` (backward
compatible with the exp011s shape), parameterized runner/orchestrator (`dev11-c-001`, stages
`008/008b`), coverage-comparison endpoint (paired McNemar, gross gains/losses, realized-budget and
interface-validity checks). Stub rehearsal passed (per-bank arms, 4×2 / 4×1 strategy splits,
contiguous sample indices). **No generation has run under this protocol; the lease awaits owner
authorization.**

## Lease 4 results · dev11-c-001 (2027-01-01) — protocol-deviant, no pre-registered verdict

Owner-authorized lease executed; **the deadline guard skipped bank B's D4-think arm** (pod
provisioned 11:57:54 UTC, generation started ~12:44 — ~46 min handoff gap). Bank A (control)
1400 candidates; bank B (diversified) 1000. Pull hash-verified, pod shut down, token invalidated,
gists deleted. Deviation recorded in [coverage-prereg.md](coverage-prereg.md) before results.
**The pre-registered 14-vs-14 primary is not evaluable; no adoption/falsification verdict is
issued.** Reports: ignored-local `vajra_mi300x_out/dev11-c-001/` (registered artifacts).

**Selector factorial (clean 65-task subset) — H-S1 replicates on both fresh draws:**

| Bank | G | C | S00 | S11 | S11 vs S00 |
|---|---|---|---|---|---|
| A control (41092, 14 cand.) | 56 | 61 | 56 | 57 | +1 rescue / 0 regressions, p=1.0 |
| B diversified (41093, 10 cand.) | 56 | 61 | 58 | 59 | +1 rescue / 0 regressions, p=1.0 |

Zero false vetoes everywhere; development-screen evidence only.

**Coverage (descriptive, confounded by arm composition):** C 61 (control, 14 cand.) = C 61
(diversified, 10 cand.); 0 discordant pairs. Realized tokens 1.95M vs 0.51M (−74%, the missing
think arm dominates); D8-nothink alone realized +78% tokens vs K8-nothink.

**Balanced skeleton diagnostic (post-hoc, NOT pre-registered):** both banks share the identical
10-candidate skeleton (G-nothink + K8/D8-nothink + G-think). Coverage 61 = 61, **0 gains /
0 losses** — nothink strategy diversification bought no coverage at matched ceiling budget, and
cost more realized tokens. Interface validity on the balanced skeleton: control **90.15%** vs
diversified **87.38%** — the raw full-bank contrast (72.6% vs 90.8%) was an arm-composition
artifact (control's K4-think arm has low interface validity), not a strategy benefit.

**Stable coverage failures (strongest finding):** `index_of_all`, `remove_value`, `replace_value`,
`transpose` are uncovered in **all four independent draws** (lease 3 A/B + lease 4 A/B; 56
candidates per family across draws, never a correct one). These are stable capability gaps of the
4B base on this bank, not sampling noise — the right target for any future targeted generation
work, or an accepted boundary. (`gcd` was additionally uncovered in lease-3 bank B only.)

**Implications:** (1) plain prompt-strategy diversification of nothink sampling is a null lever
for coverage here; (2) the think-K diversification contrast remains untested (the skipped arm);
(3) the coverage ceiling is concentrated in four stable families. Recovery options require a new
owner authorization: complete H-C1 as designed with prompt dispatch (~12 min generation), or
pivot to a pre-registered targeted protocol for the four stable-failure families.
