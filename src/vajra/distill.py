"""Capability-distillation data pipeline (Exp 011). Deterministic; no model or benchmark execution.

Teacher traces are research inputs (owner-authorized 2026-12-31). Only execution-verified
traces on public/synthetic tasks become training targets. Benchmark oracles, numeric MBPP
ids and the development/blind cohorts are excluded; verdicts must come from isolated
execution, never from a benchmark grader.
"""
import math
import re
from protocol import need, save_new, fingerprint, statement, IDS

ORACLE_FIELDS = {"canonical_solution", "plus_input", "base_input", "test_list",
                 "grade", "expected", "answer", "oracle"}
TRACE_FIELDS = {"task_id", "prompt", "teacher", "code", "synth_pass", "anchor_pass", "seconds"}
DEV_IDS = {str(i) for i in IDS} | {f"mbpp/{i}" for i in IDS} | {f"task_{i}" for i in IDS}


def check_trace(x):
    need(isinstance(x, dict) and set(x) == TRACE_FIELDS,
         "Unexpected trace fields; oracle labels are forbidden")
    need(not (set(x) & ORACLE_FIELDS), "Oracle field in trace")
    tid = x["task_id"]
    need(type(tid) is str and tid.strip() and tid not in DEV_IDS,
         "Distillation tasks must be non-benchmark string ids outside the dev cohort")
    need(not re.fullmatch(r"(?:mbpp/|task_)?[0-9]+", tid.strip(), re.I),
         "Numeric MBPP ids are ineligible for distillation")
    need(type(x["teacher"]) is str and x["teacher"].strip(), "Missing teacher provenance")
    need(type(x["code"]) is str and x["code"].strip(), "Empty completion")
    need(statement(x["prompt"]) == x["prompt"], "Prompt must be public prose without oracle leakage")
    for k in ("synth_pass", "anchor_pass"):
        need(type(x[k]) is list and x[k] and all(type(y) is bool for y in x[k]),
             f"Invalid execution verdicts: {k}")
    need(type(x["seconds"]) in (int, float) and math.isfinite(x["seconds"]) and x["seconds"] >= 0,
         "Invalid runtime")
    return x


def verified(x):
    return all(x["synth_pass"])


def build_dataset(traces):
    """SFT targets from verified traces; preference pairs from verified-vs-rejected per task."""
    seen, by_task, excluded = set(), {}, 0
    for x in traces:
        check_trace(x)
        key = fingerprint([x["task_id"], x["code"]])
        if key in seen:
            excluded += 1
            continue
        seen.add(key)
        by_task.setdefault(x["task_id"], []).append(x)
    sft, pairs = [], []
    for tid in sorted(by_task):
        group = by_task[tid]
        good = [x for x in group if verified(x)]
        bad = [x for x in group if not verified(x)]
        good.sort(key=lambda x: (-sum(x["anchor_pass"]), x["seconds"], x["code"]))
        for x in good:
            sft.append(dict(task_id=tid, teacher=x["teacher"],
                            messages=[{"role": "user", "content": x["prompt"]},
                                      {"role": "assistant", "content": x["code"]}]))
        if good and bad:
            bad.sort(key=lambda x: (sum(x["synth_pass"]), x["code"]))
            pairs.append(dict(task_id=tid, prompt=good[0]["prompt"],
                              chosen=good[0]["code"], rejected=bad[0]["code"]))
    need(sft, "No execution-verified traces; nothing to distill")
    return dict(schema="distill-v1", sft=sft, pairs=pairs,
                n_traces=len(traces), n_sft=len(sft), n_pairs=len(pairs),
                excluded_duplicates=excluded, corpus_fingerprint=fingerprint([sft, pairs]))


def export(path, traces):
    data = build_dataset(traces)
    save_new(path, data)
    return data
