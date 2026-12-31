# Astra follow-up consultation · 011-S pre-lease (2027-01-01)

Relayed via opencode (`openai/gpt-6.3-astra`) from the [brief](../../docs/consult_astra_011_followup.md).
Advice only — no run authorization, no fitted result. Recorded before the pre-lease freeze was
amended. Astra did not independently verify implementation or declaration-input independence; the
independence check was performed locally afterwards (see the amendment in the
[follow-up README](README.md)).

---

**Recommendation: retain H-S1 unchanged, retain H-S2 with a qualification about its information
source, and keep H-S3 out of the primary experiment.** Run the paired selector comparison and add
a same-bank factorial ablation. I would not spend another lease on selector validation before
seeing these results.

The most important correction is that the diagnostic identified two distinct failures: **absence
of usable evidence** and **incorrect evidence**. They require different interventions.

## 1. H-S1 — Keep the plain size tie-break

I would pre-register exactly:

R(c) = (|c| · P(c), |c|, 1[g ∈ c])

Maximize lexicographically over eligible clusters, where P(c) is the existing property-pass count
and g is the greedy candidate. Preserve the existing deterministic final tie-break and
representative-selection policy.

**No margin guard for this lease.**

A margin guard is principled only if motivated by a decision model or independent calibration, not
merely by the observation that consensus sometimes fails.

| Rule | Assessment |
|---|---|
| Largest cluster on score ties | Minimal intervention; tests the stated hypothesis directly. |
| Lead of ≥2 over greedy cluster | Potentially reasonable conservative policy, but presently uncalibrated. |
| Strict majority, >K/2 | Especially unattractive: the observed wrong 8/14 majority passes this guard, while correct 6/14 and 7/14 clusters cannot. |

The deeper issue is that 14 samples from one model are not 14 independent correctness witnesses.
They share systematic misconceptions. Cluster size estimates behavioral prevalence under the
decoding distribution, not probability of correctness.

A safety guard should eventually approximate:

P(rescue | e) > λ · P(regression | e)

where e is observable selection evidence and λ is the relative cost of destroying a correct greedy
answer. Neither quantity is calibrated here.

For now, measure safety rather than inventing a threshold.

Pre-register reporting by:

- Winning-cluster size and lead over the greedy cluster.
- Zero-property versus property-supported decisions.
- Greedy-correct → selected-wrong regressions.
- Greedy-wrong → selected-correct rescues.
- Wrong → wrong overrides.

One correction: **zero false vetoes under zero overrides is not evidence of override safety.** The
cached three successful flips are encouraging but insufficient to establish it.

Also distinguish zero *applicable* properties from zero *passed* properties. The current score
conflates ignorance with negative evidence. Keep that behavior frozen for H-S1, but log the
distinction.

## 2. H-S2 — Legitimate, but not strictly reference-independent

There are three different properties here:

| Claim | H-S2 |
|---|---|
| Selector never accesses reference implementations | Yes, as described. |
| Selector receives no reference input/output pairs | Yes. |
| Selector's specification evidence is independent of reference behavior | **No.** |

The third distinction matters. A reference-conditioned declaration is a small information channel
from the trusted implementation into selection. Even the absence of a keyword can convey
information.

I would describe H-S2 as **anchor-free, reference-vetted public specification metadata**, not as
pure specification-only inference.

That is a legitimate experimental condition if declared honestly. It becomes problematic if
presented as evidence that the original prose-only selector independently recovered the correct
semantics.

### The more serious concern: evaluation-input coupling

If the boundary, seeded or probe inputs used to vet declarations overlap with private acceptance
inputs, the metadata can encode information about the evaluation distribution.

For a clean protocol, require:

1. Authoring-validation inputs generated independently of private acceptance inputs.
2. No declaration decisions based on candidate behavior or acceptance outcomes.
3. Frozen, hashed declarations before candidate generation.
4. Non-vacuous runtime guards: a property must actually be exercised during authoring validation.
5. Separate reporting of which properties were proposed, exercised, rejected and retained.

If existing declarations were vetted against private grading inputs, I would not call that
condition clean. Rebuild them under an independently seeded authoring protocol and document the
amendment before freezing.

### Cleaner long-term binding

Use **positive semantic declarations by construction**, not prose matching followed by reference
rejection. For example:

```yaml
input: list[int]
output: list[int]
operation: stable_sort
properties:
  - multiset_preserved
  - nondecreasing
```

The property set should follow from the authored operation contract. The reference then validates
the contract rather than determining it.

Types alone are insufficient. Both filtering and sorting can have signature `list[int] -> list[int]`,
while their valid semantic invariants differ substantially.

Additionally, passing a finite reference-validation suite does not establish that a property is
universally valid, especially for tasks admitting multiple correct outputs.

**Keep H-S2 for this experiment, subject to the independence check above. Move toward explicit
semantic contracts afterward.**

## 3. H-S3 — Do not add examples to the primary condition

The empty public-example gate is a protocol discovery, not a missing implementation detail that
should silently be repaired during H-S1/H-S2 validation.

Adding examples changes the information available to the selector. It answers a different
question:

> How much additional selection accuracy can be obtained from a small amount of explicit
> behavioral supervision?

That is a valuable question. It is not the same as improving anchor-free selection.

**Public examples are behavioral anchors by definition.** Their legitimacy depends on the intended
deployment setting.

I would distinguish three conditions:

| Condition | Generator sees examples | Selector sees examples |
|---|---:|---:|
| H-S1/S2 primary | No | No |
| H-S3 selection-only | No | Yes |
| H-S3 end-to-end | Yes | Yes |

The selection-only condition can be evaluated on the same fresh candidate bank without another GPU
lease, provided the examples, filtering policy and decisions are independently pre-registered and
sealed before grading. Execution remains on the authorized isolated CPU worker.

The end-to-end condition requires fresh, matched generation.

### Preventing example overfitting

For H-S3:

- Author examples without inspecting candidate disagreements or known failures.
- Choose inputs using a fixed, task-independent authoring policy.
- Keep private acceptance cases and near-duplicates disjoint.
- Supply identical examples to every applicable arm.
- Use independent, stateless generation contexts; no cross-arm feedback or weight updates.
- Pre-register behavior when every candidate fails the examples. For a genuine hard filter, count
  abstention as failure rather than silently returning an example-violating greedy answer.

A frozen model does not learn across independent inference calls merely because an example
recurs. The actual risks are in-context answer copying, test-case leakage, and experimental
adaptation to observed failures.

Also rename `public_ok` to `interface_ok`, or report the two checks separately. A vacuous example
check should not appear as an independent verifier.

## 4. Is the same-bank selector comparison sufficient?

**Yes, for the conditional selection question.** Identical candidates are the correct control.
Independent resampling would introduce unnecessary generation variance into that comparison.

However, I strongly recommend sealing four selectors rather than two:

| Selector | H-S1 | H-S2 |
|---|---:|---:|
| S00 — original | Off | Off |
| S10 — agreement | On | Off |
| S01 — vetted declarations | Off | On |
| S11 — combined | On | On |

This is a 2×2 factorial ablation on identical candidates. It should require no additional
generation.

Designate **S11 versus S00** as the primary comparison. Treat the component contrasts and
interaction as secondary unless separately powered and pre-registered.

Otherwise, a positive result cannot tell you whether agreement ranking, removal of erroneous
properties, or their interaction caused the improvement.

### What I would pre-register as the decision rule

For each selector, report S − G = rescues − regressions in task counts, alongside opportunity
capture = (S − G)/(C − G) when C > G, assuming the greedy candidate is included in the candidate
bank and C is oracle coverage. Report gross rescues separately because net capture can conceal
destructive overrides.

For the primary comparison, report paired discordant outcomes, an exact paired test where its
assumptions apply, and uncertainty intervals. Preserve task-family pairing across arms rather than
treating correlated arm observations as independent tasks.

Require improvement over **both S00 and greedy** for a positive delivered-gain result. A tie is
not improvement.

One important qualification: fresh candidates on the same 100 families constitute prospective
replication of the selection policy on a development distribution. They do **not** erase the fact
that the hypotheses were informed by those families. This is not untouched-holdout validation.

### Resampling control

Not necessary for selector identification. If already authorized within the lease scope, a second
independently seeded K=14 bank would nevertheless be high-value for measuring:

- Selector stability across generation draws.
- Persistence of majority errors.
- Variability in oracle coverage.
- Whether apparently unrescuable families remain unrescuable.

Do not pool the two banks into K=28 for the primary result. That changes the experiment.

## 5. What comes next if H-S1/H-S2 validate?

The cached diagnostic gives a useful decomposition:

| Failure class | Tasks | Appropriate lever |
|---|---|---|
| Rescued by S1/S2 post-hoc | 3 | Confirm prospectively |
| Correct candidate exists but agreement fails | 2 | Independent semantic evidence |
| No correct candidate exists | 5 | Generation coverage |

For the **two agreement-resistant cases**, pursue discriminative, specification-derived
metamorphic checks. Candidate disagreement can identify useful probe inputs, but disagreement
itself cannot establish which candidate is correct. The deciding evidence must come from
legitimate public semantics.

For the **five coverage failures**, stop optimizing the selector. No selector can recover an
absent solution.

The next generation experiment should compare, at matched generation-token budget:

- Existing homogeneous resampling.
- Explicitly diversified algorithmic or decomposition strategies.
- Deterministic-verifier-guided repair, where permitted by the protocol.

Use oracle coverage C as the primary diagnostic endpoint for that experiment, followed by
delivered selection S. Keep all private grading feedback outside generation and repair.

If the diagnostic decomposition persists, **generation coverage is the larger remaining
bottleneck**. Further selector sophistication has a substantially smaller ceiling.

---

## Recommended pre-lease freeze

1. **H-S1:** unchanged; no margin or majority guard.
2. **H-S2:** retain with explicit reference-vetted metadata classification and independently
   verified authoring/grading separation.
3. **H-S3:** exclude from primary; separate pre-registered selection-only condition if desired.
4. **Selectors:** freeze S00, S10, S01 and S11 on identical candidate evidence.
5. **Primary endpoint:** paired S11 improvement over S00, with positive delivered gain over greedy
   and complete regression accounting.
6. **Replication:** independent K=14 draw if within authorized scope; never substitute it for the
   paired comparison.
7. **Promotion:** reserve untouched families for subsequent confirmation.

**Bottom line:** the strongest experiment here is not a cleverer voting rule. It is a clean
demonstration that correcting evidence binding and making existing agreement usable produces
genuine delivered gains without destroying correct greedy solutions.

This is methodological advice based solely on the supplied brief. No implementation, evidence
files, or declaration-input independence were independently verified.
