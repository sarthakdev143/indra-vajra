"""011-S search / selection measurement (Exp 011). Deterministic; no model or benchmark execution.

Selection uses ONLY public evidence: interface/syntax, supplied public examples, spec-derived
probes and properties, and execution agreement (CodeT-style dual consensus). Independent
correctness grades are applied AFTER selections are frozen, solely to measure G/C/S; they never
feed selection. The optional differential-trace judge is a model call and is injected, not run here.
"""
from protocol import need, fingerprint


def survives(c):
    return c["stop"] in ("eos", "stop") and bool(c["code"].strip()) \
        and c["interface_ok"] and c["public_ok"]


def select(cands, trace_judge=None):
    """Return the chosen candidate index, or None (unsolved). Greedy is index 0."""
    need(cands and all(set(c) == {"code", "stop", "interface_ok", "public_ok", "vector",
                                 "unit_passed", "props_passed", "props_total"} for c in cands),
         "Invalid candidate bank")
    live = [i for i, c in enumerate(cands) if survives(c)]
    if not live:
        return None
    clusters = {}
    for i in live:
        v = cands[i]["vector"]
        if v is None:
            continue
        clusters.setdefault(fingerprint(v), []).append(i)
    scored = []
    for key, members in clusters.items():
        rep = members[0]
        c = cands[rep]
        if c["props_passed"] < c["props_total"]:
            continue
        # (score, size): agreement size breaks score ties; on zero-property tasks every score
        # is 0, so size is the only ranking signal (H-S1).
        scored.append(((len(members) * c["unit_passed"], len(members)), key, members, c["vector"]))
    if not scored:
        return 0 if survives(cands[0]) else None
    best = max(s[0] for s in scored)
    tied = [s for s in scored if s[0] == best]
    if len(tied) > 1 and trace_judge is not None:
        pick = trace_judge([s[3] for s in tied])
        if pick is not None:
            tied = [s for s in tied if s[1] == fingerprint(pick)] or tied
    greedy_vec = cands[0]["vector"]
    chosen = next((s for s in tied if greedy_vec is not None
                   and fingerprint(greedy_vec) == s[1]), tied[0])
    members = chosen[2]
    return 0 if 0 in members else min(members)


def metrics(tasks):
    """tasks: [{greedy: idx, selected: idx|None, grades: [bool per candidate], k: int}]."""
    need(tasks, "No tasks")
    n = len(tasks)
    G = C = S = 0
    for t in tasks:
        g = t["grades"]
        need(len(g) >= t["k"] and all(type(x) is bool for x in g), "Invalid grades")
        G += g[t["greedy"]]
        C += any(g[:t["k"]])
        S += (t["selected"] is not None and g[t["selected"]])
    return dict(n=n, G=round(100 * G / n, 2), C=round(100 * C / n, 2), S=round(100 * S / n, 2),
                headroom_pp=round(100 * (C - G) / n, 2), regret_pp=round(100 * (C - S) / n, 2),
                delivered_pp=round(100 * (S - G) / n, 2))
