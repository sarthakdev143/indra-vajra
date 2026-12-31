"""011-S spec-derived probes and metamorphic properties for anchor-free selection.

Probes are INPUTS only (no expected answers); candidate output vectors come from isolated-worker
execution. Properties are bound to explicit requirements in the public specification and are
answer-free where possible. Probe inputs use a different seed than the acceptance suite so
selection evidence never reuses the independent grading cases.
"""
import random
from protocol import need
import bank

RULES = [
    ("distinct", lambda i, o: sorted(o) == sorted(set(i))),
    ("ascending", lambda i, o: o == sorted(o)),
    ("descending", lambda i, o: o == sorted(o, reverse=True)),
    ("reversed", lambda i, o: o == i[::-1]),
    ("first-occurrence", lambda i, o: o == list(dict.fromkeys(i))),
    ("preserv", lambda i, o: _subseq(o, i)),
    ("sum of", lambda i, o: o == sum(i)),
    ("product of", lambda i, o: o == _prod(i)),
    ("maximum", lambda i, o: o == max(i)),
    ("minimum", lambda i, o: o == min(i)),
    ("chunks", lambda i, o: sum(len(c) for c in o) == len(i[0])),
    ("palindrome", lambda i, o: o == (i == i[::-1])),
]


def _subseq(sub, seq):
    it = iter(seq)
    return all(any(x == y for y in it) for x in sub)


def _prod(x):
    p = 1
    for v in x:
        p *= v
    return p


KINDS = {"distinct": list, "ascending": list, "descending": list, "reversed": (list, str),
         "first-occurrence": list, "preserv": list, "sum of": list, "product of": list,
         "maximum": list, "minimum": list, "chunks": list, "palindrome": str}


NUMERIC = {"sum of", "product of", "maximum", "minimum"}


def properties_for(task):
    prompt = task["prompt"].lower()
    out = []
    for kw, fn in RULES:
        if kw not in prompt:
            continue
        kind = KINDS[kw]

        def safe(i, o, fn=fn, kind=kind, kw=kw):
            if not isinstance(i, kind):
                return False
            if kw in NUMERIC and not all(isinstance(v, (int, float)) for v in i):
                return False
            if kw == "chunks" and not (len(i) == 2 and isinstance(i[0], list)):
                return False
            try:
                return bool(fn(i, o))
            except Exception:
                return False
        out.append((kw, safe))
    return out


def probe_inputs(task, seed=41090, n=12):
    fam = next(f for f in bank.FAMILIES if f["family"] == task["family"])
    r = random.Random(seed + 1000)
    return fam["gen"](r)[:n]


def candidate_records(meta, vectors, prop_pass):
    """Assemble search.select inputs from worker execution vectors + property verdicts."""
    need(len(meta) == len(vectors) == len(prop_pass), "Candidate/verdict count mismatch")
    recs = []
    for m, vec, pp in zip(meta, vectors, prop_pass):
        need(set(m) == {"code", "stop", "interface_ok", "public_ok"}, "Invalid candidate meta")
        recs.append(dict(m, vector=vec, unit_passed=sum(pp), props_passed=sum(pp),
                         props_total=len(pp)))
    return recs
