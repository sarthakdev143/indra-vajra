"""Prospective K=4 public-evidence trace. Not recovered historical selector code."""
import math
from protocol import need, save_new


def trace(path, task_id, anchors, synthetic, candidates):
    """Inputs are prompt anchors and small-model synthetic tests only, before grading."""
    need(len(candidates) == 4 and all(isinstance(s, str) and s.strip() for s in anchors+synthetic),
         "Expected four candidates and public test strings")
    fields = {"code", "anchor_pass", "synth_pass", "cluster", "seconds"}
    for x in candidates:
        need(set(x) == fields and isinstance(x["code"], str) and type(x["cluster"]) is int
             and type(x["seconds"]) in (int, float) and math.isfinite(x["seconds"]) and x["seconds"] >= 0,
             "Invalid candidate; do not include oracle labels")
        for k, tests in (("anchor_pass", anchors), ("synth_pass", synthetic)):
            need(len(x[k]) == len(tests) and all(type(y) is bool for y in x[k]), "Invalid pass matrix")
    records, scores = [], []
    for i, x in enumerate(candidates):
        size = sum(y["cluster"] == x["cluster"] for y in candidates)
        parts = [200*sum(x["anchor_pass"]), 100*sum(x["synth_pass"]), 35*(size-1)]
        scores.append(sum(parts))
        records.append(dict(x, index=i, cluster_size=size, components_cents=parts,
                            score_cents=scores[-1]))
    order = sorted(range(4), key=lambda i: -scores[i])
    first, second = order[:2]
    result = dict(schema="public-selector-v1", task_id=task_id, anchors=anchors, synthetic=synthetic,
                  candidates=records, best_b_idx=first, tie_break="greedy first, then lowest index",
                  tied=[i for i in order if scores[i] == scores[first]],
                  margin_cents=scores[first]-scores[second], over_greedy_cents=scores[first]-scores[0])
    save_new(path, result)
    return first
