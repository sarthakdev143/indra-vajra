"""Trusted trace-v2 ingestion (Exp 011). Implements experiments/011/trace-v2.md admission boundary.

Deterministic join / admission / export only: no model, benchmark or sandbox execution here.
Verdicts are accepted only from the trusted isolated-worker channel bound to a pre-run control
receipt; a teacher cannot supply verdicts. `distill.py` (v1) is a fixture, never training evidence.
Worker-side isolation, family clustering and the exposure custodian live outside this module.
"""
from protocol import need, save_new, fingerprint

HEX = set("0123456789abcdef")
TASK = {"v", "id", "family", "split", "origin", "source_revision", "rights_ref", "clearance_h",
        "kind", "entry", "signature", "prompt", "public_files_h", "anchors", "environment_h",
        "public_suite_h", "independent_suite_h"}
ATTEMPT = {"v", "task_h", "episode", "turn", "prior_attempt_h", "observation_h", "actor", "model",
           "revision", "template_h", "render_h", "seed", "decode_h", "input", "action", "output",
           "extracted_h", "stop", "in_tokens", "out_tokens", "elapsed_ms", "cost_microusd"}
VERDICT = {"v", "task_h", "attempt_h", "extracted_h", "environment_h", "image_h", "controls_h",
           "suite_h", "phase", "sealed_batch_h", "run_id", "status", "results", "observation_h",
           "elapsed_ms", "peak_bytes"}
ACTIONS = {"solve", "probe", "patch", "repair", "respond"}


def h(x):
    return type(x) is str and len(x) == 64 and set(x) <= HEX


def u(x):
    return type(x) is int and x >= 0


def closed(x, fields, label):
    need(type(x) is dict and set(x) == fields, f"Unexpected {label} fields")
    need(x["v"] == 2, f"Wrong {label} version")


def check_task(t):
    closed(t, TASK, "task")
    need(t["split"] == "train" and t["kind"] in {"function", "patch", "cli", "instruction"},
         "Only cleared training tasks")
    for k in ("id", "family", "origin", "source_revision", "rights_ref", "prompt"):
        need(type(t[k]) is str and t[k].strip(), f"Missing task {k}")
    for k in ("clearance_h", "environment_h", "public_suite_h", "independent_suite_h"):
        need(h(t[k]), f"Missing task hash {k}")
    need(type(t["anchors"]) is list and all(type(a) is str for a in t["anchors"]), "Invalid anchors")
    return t


def check_attempt(a):
    closed(a, ATTEMPT, "attempt")
    need(h(a["task_h"]) and h(a["render_h"]) and h(a["template_h"]) and h(a["decode_h"]),
         "Missing attempt hashes")
    need(a["actor"] in {"teacher", "student", "frozen_replay"} and a["action"] in ACTIONS,
         "Invalid actor/action")
    need(type(a["episode"]) is str and a["episode"].strip() and u(a["turn"]), "Invalid episode/turn")
    if a["turn"] == 0:
        need(a["prior_attempt_h"] is None and a["observation_h"] is None,
             "Turn 0 must carry no prior attempt or observation")
    need(type(a["model"]) is str and a["model"].strip() and type(a["revision"]) is str
         and a["revision"].strip(), "Unknown model provenance")
    need(a["stop"] in {"eos", "length", "error"}, "Invalid stop")
    for k in ("in_tokens", "out_tokens", "elapsed_ms"):
        need(u(a[k]), f"Invalid {k}")
    need(type(a["input"]) is list and a["input"] and all(
        set(m) == {"role", "content"} and m["role"] in {"system", "user", "assistant", "tool"}
        and type(m["content"]) is str for m in a["input"]), "Invalid input messages")
    need(type(a["output"]) is str, "Invalid output")
    return a


def check_verdict(v):
    closed(v, VERDICT, "verdict")
    for k in ("task_h", "attempt_h", "environment_h", "image_h", "controls_h", "suite_h"):
        need(h(v[k]), f"Missing verdict hash {k}")
    need(v["phase"] in {"public", "independent"} and v["status"] in
         {"complete", "timeout", "infra", "invalid"}, "Invalid phase/status")
    need(type(v["run_id"]) is str and v["run_id"].strip(), "Missing run id")
    need(type(v["results"]) is list and all(set(r) == {"check_id", "passed"}
         and type(r["check_id"]) is str and type(r["passed"]) is bool for r in v["results"]),
         "Invalid results")
    need(u(v["elapsed_ms"]) and u(v["peak_bytes"]), "Invalid resource fields")
    return v


def _passes(v, allow_empty=False):
    return v["status"] == "complete" and (bool(v["results"]) or allow_empty) \
        and all(r["passed"] for r in v["results"])


def _ancestors(a, A):
    chain, cur = [], a
    while cur["prior_attempt_h"] is not None:
        cur = A.get(cur["prior_attempt_h"])
        if cur is None:
            break
        chain.append(fingerprint(cur))
    return chain


def admit(tasks, attempts, verdicts, control, suites):
    """Join by identity, bind to the trusted control, admit strictly, quarantine conflicts."""
    need(set(control) == {"image_h", "environment_h", "reference_pass", "empty_fail", "run_id"}
         and h(control["image_h"]) and h(control["environment_h"])
         and control["reference_pass"] is True and control["empty_fail"] is True,
         "Missing or failed pre-run worker controls")
    controls_h = fingerprint(control)
    need(set(suites) == {"public_suite_h", "independent_suite_h", "public", "independent"}
         and h(suites["public_suite_h"]) and h(suites["independent_suite_h"]), "Invalid suite manifest")
    T, A, V = {}, {}, {}
    for t in tasks:
        check_task(t)
        need(t["public_suite_h"] == suites["public_suite_h"]
             and t["independent_suite_h"] == suites["independent_suite_h"], "Unapproved suite")
        T[fingerprint(t)] = t
    for a in attempts:
        check_attempt(a)
        need(a["task_h"] in T, "Orphan attempt task reference")
        A[fingerprint(a)] = a
    for a in A.values():
        if a["turn"] > 0:
            need(a["prior_attempt_h"] in A
                 and A[a["prior_attempt_h"]]["episode"] == a["episode"],
                 "Orphan turn history; prior attempt must exist in the same episode")
    for v in verdicts:
        check_verdict(v)
        need(v["controls_h"] == controls_h and v["image_h"] == control["image_h"]
             and v["environment_h"] == control["environment_h"], "Untrusted or forged receipt")
        need(v["attempt_h"] in A, "Orphan verdict attempt reference")
        a = A[v["attempt_h"]]
        need(v["task_h"] == a["task_h"], "Verdict/task mismatch")
        need(v["extracted_h"] == a["extracted_h"], "Swapped artifact")
        t = T[a["task_h"]]
        need(v["suite_h"] == (t["public_suite_h"] if v["phase"] == "public"
                              else t["independent_suite_h"]), "Wrong suite")
        if v["phase"] == "public":
            need(v["sealed_batch_h"] is None, "Public receipt must be pre-seal")
        else:
            need(h(v["sealed_batch_h"]) and v["observation_h"] is None,
                 "Independent verdict must be sealed and feedback-free")
        key = (v["attempt_h"], v["phase"])
        if key in V:
            need(V[key]["results"] == v["results"], "Conflicting verdicts; quarantine")
            continue
        V[key] = v
    exclusions, ledger = [], []
    admitted = {}
    for aid, a in A.items():
        t = T[a["task_h"]]
        ledger.append(aid)
        reason = None
        if not a["output"].strip():
            reason = "empty_generation"
        elif a["stop"] != "eos":
            reason = "truncated_or_error"
        elif a["extracted_h"] is None:
            reason = "no_extraction"
        else:
            pub, ind = V.get((aid, "public")), V.get((aid, "independent"))
            if pub is None or ind is None:
                reason = "missing_receipt"
            elif pub["status"] != "complete" or ind["status"] != "complete":
                reason = "timeout_or_infra"
            else:
                want_p = suites["public"].get(a["action"], [])
                want_i = suites["independent"].get(a["action"], [])
                got_p = [r["check_id"] for r in pub["results"]]
                got_i = [r["check_id"] for r in ind["results"]]
                if sorted(got_p) != sorted(want_p) or sorted(got_i) != sorted(want_i) \
                        or len(got_p) != len(set(got_p)) or len(got_i) != len(set(got_i)):
                    reason = "partial_or_empty_check_set"
                elif not (_passes(pub, allow_empty=not want_p) and _passes(ind)):
                    reason = "failed_check"
        if reason:
            exclusions.append(dict(attempt_h=aid, reason=reason))
        else:
            admitted[aid] = a
    windows, pairs, probes = [], [], []
    by_task = {}
    for aid, a in A.items():
        by_task.setdefault(a["task_h"], []).append(a)
    for th in sorted(by_task):
        group = by_task[th]
        t = T[th]
        ok = [a for a in group if fingerprint(a) in admitted]
        direct = [a for a in ok if a["action"] == "solve"]
        succ0 = [a for a in direct if a["turn"] == 0]
        repair = [a for a in ok if a["action"] == "repair"]
        pick = sorted(direct, key=lambda x: (x["turn"], x["out_tokens"]))[:1] or \
            sorted(repair, key=lambda x: x["out_tokens"])[:1]
        if pick:
            a = pick[0]
            windows.append(dict(task_id=t["id"], kind="direct" if a["action"] == "solve" else "repair",
                                teacher=a["model"],
                                messages=a["input"] + [{"role": "assistant", "content": a["output"]}],
                                mask="assistant_only", attempt_h=fingerprint(a)))
        for a in ok:
            if a["action"] != "probe":
                continue
            ph = fingerprint(a)
            desc = [b for b in ok if b["action"] == "solve" and b["episode"] == a["episode"]
                    and ph in _ancestors(b, A)]
            if not desc:
                exclusions.append(dict(attempt_h=ph, reason="unlinked_probe"))
                continue
            probes.append(dict(probe_h=ph, solution_h=fingerprint(desc[0])))
            windows.append(dict(task_id=t["id"], kind="probe", teacher=a["model"],
                                messages=a["input"] + [{"role": "assistant", "content": a["output"]}],
                                mask="assistant_only", attempt_h=ph))
        for c in succ0:
            for r in group:
                rid = fingerprint(r)
                if r is c or r["action"] != "solve" or r["turn"] != 0 or rid in admitted:
                    continue
                if not r["output"].strip() or r["stop"] != "eos" or r["extracted_h"] is None:
                    continue
                if (r["render_h"], r["decode_h"], r["template_h"]) != \
                        (c["render_h"], c["decode_h"], c["template_h"]):
                    continue
                rv, ri = V.get((rid, "public")), V.get((rid, "independent"))
                if rv is None or rv["status"] != "complete":
                    continue
                pub_fail = not all(x["passed"] for x in rv["results"])
                ind_fail = ri is not None and ri["status"] == "complete" \
                    and not all(x["passed"] for x in ri["results"])
                if not (pub_fail or ind_fail):
                    continue
                ratio = r["out_tokens"] / max(1, c["out_tokens"])
                if not 0.67 <= ratio <= 1.5:
                    continue
                pairs.append(dict(task_id=t["id"], prompt=t["prompt"], chosen=c["output"],
                                  rejected=r["output"], chosen_h=fingerprint(c),
                                  rejected_h=rid))
                break
    need(windows, "No admissible training windows")
    return dict(schema="distill-v2", windows=windows, pairs=pairs, probes=probes,
                ledger=ledger, exclusions=exclusions,
                controls_h=controls_h, corpus_fingerprint=fingerprint([windows, pairs, probes]))


def export(path, tasks, attempts, verdicts, control, suites):
    data = admit(tasks, attempts, verdicts, control, suites)
    save_new(path, data)
    return data
