# Experiment 009 — independent audit

The collaborator's [snapshot](audit09.json) matches the six local inputs after relocation. `python -B src/vajra/audit.py` verifies the report and ordered log pairs, regression diagnostics, C-pass training IDs, labels, definitions, hashes, adapter config and CRC (256 tensor entries). `python -B src/vajra/research.py` recomputes [additional diagnostics](research.json). No stored code was executed or regraded.

## Evaluation and training

The original notebook, `archive/009/Indra-Vajra-MI300X.ipynb`, cell 4 supplied `test_list[0]` when present and both arms were graded on `test_list` including that example. Cell 2 prepended `test_imports`, but the separate extended `test` field was unused. That is a custom example-visible comparison, not an official MBPP+ score. The new checker and public prompt change the estimand. Do not subtract new totals from 32 or 27 to claim a gain.

The recorded failures on MBPP 92, 100, 103, 630 and 752 were assertion failures. Diagnostics retain output **heads**, not complete paired replays. Loss 0.0661 → 0.0150 → 0.0051 is compatible with overfitting, not causal proof. Transfer from completion-style HumanEval to description-style MBPP, sampling weights, effective updates, extraction and protocol all remain possible contributors. Train time 182.43 s, evaluation 685.46 s, whole notebook 884.3 s. The two-sided exact paired sign/McNemar result for 0 vs 5 discordant pairs is 0.0625; rejection does not require proving population harm.

Cell 3 trained 126 unique examples including ten rescues copied twice more (146/epoch), LR 1.5e-4, 3 epochs, rank 16, alpha 32. It scheduled `ceil(438/4)=110` but flushed each epoch: `3 × ceil(146/4)=111` optimizer calls. The last two losses in each epoch were each divided by four, halving that group's mean gradient **before** clipping and AdamW; this does not imply a half-size parameter update. These counts are inferred from code and logged sample counts, not measured step telemetry. The old mask cut by prefix length without checking equality and allowed truncation. The static check found no evidence that these 126 examples actually overflowed.

010 uses the number of actual windows, 31 full groups + one pair, averages by actual group size, and logs LR, loss and pre-clip norm. It optimizes an example mean per update, not a global token mean. One epoch, LR 5e-5 and no duplication change together: test the recipe, not an isolated causal effect.

## Selector investigation

Anchored: 59→62/69, +3/−0. No anchors: 59→64/71, +7/−2. The nine zero-anchor flips below all had **zero repairs**. Index and `test_score_c` come from the stored report, not reconstructed margins.

| HumanEval ID | Entry | Best B index | C test score | A→B |
|---|---|---:|---:|---|
| 50 | decode_shift | 1 | 6/10 | loss |
| 74 | total_match | 2 | 9/10 | loss |
| 77 | iscube | 1 | 10/10 | rescue |
| 86 | anti_shuffle | 3 | 7/9 | rescue |
| 89 | encrypt | 1 | 5/10 | rescue |
| 108 | count_nums | 2 | 7/10 | rescue |
| 116 | sort_array | 1 | 5/10 | rescue |
| 118 | get_closest_vowel | 1 | 9/10 | rescue |
| 134 | check_if_last_char_is_a_letter | 1 | 7/10 | rescue |

Fallback to greedy on all zero-anchor tasks gives only 121/140. A 9/10 synthetic score coincides with both a loss and a rescue. Do not tune ID overrides or a threshold against these nine outcomes. Repair ran on 39 and 47 with no B→C flag changes across all 140 tasks. The descriptive exact paired p for 10 vs 2 is 0.03857; reused tasks, related prompts, incomplete coverage and differing inference budgets preclude a confirmatory claim.

The four candidates, pass matrices, cluster construction and margins are unrecoverable from these files. The next authorized harvester should call `selector.trace` **before grading**, one new file per task, supplying only public evidence, scores' inputs and timings. It records integer hundredths for deterministic ties, assumes candidate 0 is greedy and accepts externally derived public cluster IDs. It is not wired into the unrelated greedy paired replay. Keep subsequent grade/repair logs separate.

## Dataset and exposure

126 distinct IDs, prompt strings and chosen strings, matching C passes; 122 distinct entry names. All chosen definitions parse and positional names match. This does not prove the saved string was the exact graded string. Rejections: 116 null, 7 blank, 3 distinct ASTs (77, 86, 108). No independently linked failures; **zero approved preference pairs**. No DPO/GRPO from this pool.

Lowercased alphanumeric description trigrams before doctests, Jaccard ≥0.5, flag 7/29, 33/37, 40/43 and 56/61. The latter differ in bracket symbols discarded by normalization. Name collisions (`add`, `triangle_area`, `correct_bracketing`, `sort_array`) also need review. Flags indicate related families, not proof of duplicate solutions or leakage. Keep families together in splits. Training on benchmark-derived solutions retires those tasks as evidence for weight gains.

The exposure ledger in `research.json` records 0–139, quarantines the other HumanEval IDs (older pilot coverage incomplete), and bans the 40 MBPP development IDs plus public examples 2/3/4. No blind IDs were sampled. Cross-dataset checks require the exported **public-only** manifest; `tools/preflight.py` screens names and trigrams, not semantic equivalence or unknown pretraining overlap. Historical HF dataset and Exp 09 model revisions are unpinned. An older pilot's `training/worker.py` and the public model metadata agree on the proposed revision; this cannot establish what Exp 09 actually loaded.
