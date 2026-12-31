# Follow-up consultation for gpt-6.3-astra · Exp 011-S (pre-lease)

Advice only — no run authorization, no fitted result. You advised this project before
(`experiments/011/consultation.md`); this brief asks three decision questions before the next
authorized MI300X lease. Answer directly and technically; flag anything you think is wrong.

## Verified state since your advice

- Base-only 4-arm diagnostic on the frozen 100-family anchor-free bank (Qwen3.5-4B pinned,
  MI300X, K=14, independent CPU-worker acceptance grading, selections sealed before grades).
- Grading 006: on the **65 unambiguous-interface tasks**, greedy 55/65, best-of-K 60/65,
  selected 55/65 — zero delivered gain, 0 false vetoes, 0 overrides. The other 35 multi-arg
  families were protocol-invalid under the old render (missing interface); all 17 overrides
  occurred there and are not capability evidence.
- Cached-bank study (diagnostic only): 44/65 tasks bind zero spec-derived properties, so every
  cluster score (`size × property-passes`) is 0 and greedy-preference wins every tie. A
  prose-keyword property (`preserv`, output-is-subsequence) mis-binds on 6/65 tasks via incidental
  "preserving …" wording and is semantically valid for none of them (sorting reorders elements).
  `public_ok` turned out to be identical to the interface check — **no public input/output examples
  exist anywhere in the pipeline**. All 10 wrong greedies survived every public gate.
- Of the 5 rescuable greedy misses: 3 lost on zero-score ties (correct clusters of 6/14 and 7/14
  and one singleton), 2 lost to the false property binding. Two rescues are agreement-resistant:
  a 3–3 tie between correct and wrong clusters, and a **wrong 8/14 majority** vs a correct
  singleton. Five further greedy misses have no correct candidate in the bank at all.
- Two hypotheses were pre-registered (committed before code) and implemented behind a 105-test
  gate: **H-S1** cluster ranking `(size × property-passes, size)` — agreement size breaks score
  ties; **H-S2** author-time property declarations: a prose-matched property binds only if its
  runtime-guarded form holds for the trusted reference on every boundary/seeded/probe input;
  declarations are public keyword lists, selection never sees references. 19 mis-bindings dropped.
  Post-hoc on the cached bank (explicitly NOT validation): S 55→58/65, 3 flips all wrong→right,
  0 false vetoes.
- One corrected-render full-bank lease is approved and staged: fresh candidates, public evidence
  → freeze BOTH the new and the old selector → seal → independent grades → G/C/S for each.

## Questions

1. **H-S1 safety.** We observed a wrong 8/14 majority on the diagnostic bank. The pre-registered
   rule is plain size-as-secondary-tie-break (property score stays primary; greedy preferred among
   full ties). Is that the right first rule, or is a margin guard (e.g. override only when the
   winning cluster exceeds the greedy cluster by ≥2, or exceeds K/2) principled rather than
   grade-fitting? Note the discipline: any revision must be justified a priori and pre-registered
   in writing before the lease, never tuned on the diagnostic counts. What would you pre-register?
2. **H-S2 legitimacy.** Declarations are derived by checking prose-matched properties against the
   trusted reference at authoring time, then exported as public keyword lists; at selection time
   only the lists are used. Is this anchor-free in the sense of your original advice, or does it
   leak specification information that could inflate selection? Is there a cleaner binding
   mechanism (e.g. properties derived from the declared type contract instead of prose)?
3. **Vacuous public gate / H-S3.** Your original rule was "prefer a valid interface satisfying all
   explicitly supplied examples" — but no examples were ever supplied, so the gate is empty.
   Should this lease add 1–2 author-provided public input/output examples per task as a hard
   filter (completing the original protocol), or does that contaminate the anchor-free design and
   deserve its own pre-registered lease? If added, what keeps them from becoming answer anchors
   that the model memorizes across the 4 arms?

Also welcome: whether new-vs-old selector on the same fresh bank is a sufficient first valid test
or needs a compute-matched resampling control inside this lease (~6 min generation at current
throughput, ~1 h lease), and what the next lever should be if H-S1/H-S2 validate (2
agreement-resistant rescues + 5 unrescuable misses remain).

Constraints unchanged: teachers never see blind/holdout tasks; no benchmark contamination; no
candidate execution on desktop or GPU; advice is recorded before anything is frozen.
