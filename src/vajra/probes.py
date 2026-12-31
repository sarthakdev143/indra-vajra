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


# H-S2 spec-level binding: anchor-free, reference-vetted public specification metadata.
# Author-time declarations validated against the trusted reference on independently drawn
# authoring inputs (seed 431090, disjoint from the acceptance suite) plus public probe inputs
# (derive_spec_props). A prose keyword alone never binds a property for a bank family; selection
# sees only this public declaration, never references or acceptance inputs.
SPEC_PROPS = {
    "anagram": [],
    "binary_to_int": [],
    "bsearch": [],
    "c_to_f": [],
    "caesar": [],
    "char_counts": [],
    "chunk": ['chunks'],
    "clamp": [],
    "collapse_runs": [],
    "collatz": [],
    "compress_spaces": [],
    "concat_lists": [],
    "count_bits": [],
    "count_sub": [],
    "count_vowels": [],
    "cumulative_sum": [],
    "cycle_take": [],
    "days_in_month": [],
    "dedup_order": ['distinct', 'first-occurrence'],
    "dedup_sorted": ['distinct', 'ascending'],
    "dict_filter_gt": [],
    "dict_from_lists": [],
    "dict_keys_sorted": [],
    "dict_map_values": [],
    "dict_values_sum": [],
    "differences": [],
    "digit_sum": [],
    "dot_product": [],
    "dow_offset": [],
    "enumerate_pairs": [],
    "extract_digits": [],
    "f_to_c": [],
    "factorial": [],
    "fib": [],
    "filter_positive": [],
    "flatten_one": [],
    "gcd": [],
    "gray_code": [],
    "group_lengths": [],
    "group_parity": [],
    "hamming": [],
    "index_of_all": ['ascending'],
    "insert_at": [],
    "int_to_binary": [],
    "int_to_roman": [],
    "interleave": [],
    "invert_dict": [],
    "is_leap": [],
    "is_numeric": [],
    "is_power_two": [],
    "is_subset": [],
    "km_to_miles": [],
    "max_list": ['maximum'],
    "mean": [],
    "median": [],
    "merge_sum": [],
    "min_list": ['minimum'],
    "mode": [],
    "moving_average": [],
    "next_power_two": [],
    "normalize_minmax": [],
    "pad_center": [],
    "pad_left": [],
    "palindrome": [],
    "partition_parity": [],
    "primes_below": [],
    "product_list": ['product of'],
    "remove_value": [],
    "repeat_list": [],
    "replace_value": [],
    "reverse": ['reversed'],
    "reverse_bits": [],
    "reverse_words": [],
    "rle_decode": [],
    "rle_encode": [],
    "roman_to_int": [],
    "rot13": [],
    "rotate_left": [],
    "round_half_up": [],
    "running_max": [],
    "set_difference": [],
    "set_intersection": [],
    "set_symdiff": [],
    "set_union": [],
    "sort_desc": ['descending'],
    "split_at": [],
    "split_join": [],
    "stable_sort": ['ascending'],
    "strip_chars": [],
    "sum_list": ['sum of'],
    "sum_squares": [],
    "swap_positions": [],
    "swapcase": [],
    "take_while_less": [],
    "title_case": [],
    "transpose": [],
    "triangular": [],
    "window_sum": [],
    "zip_add": [],
    "zip_longest_fill": [],
}


def _guarded(kw, fn):
    kind = KINDS[kw]

    def safe(i, o):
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
    return safe


def properties_for(task):
    prompt = task["prompt"].lower()
    declared = SPEC_PROPS.get(task.get("family"))
    out = []
    for kw, fn in RULES:
        if kw not in prompt:
            continue
        if declared is not None and kw not in declared:
            continue
        out.append((kw, _guarded(kw, fn)))
    return out


def probe_inputs(task, seed=41090, n=12):
    fam = next(f for f in bank.FAMILIES if f["family"] == task["family"])
    r = random.Random(seed + 1000)
    return fam["gen"](r)[:n]


def derive_spec_props(authoring_seed=431090, probe_seed=41090):
    """Trusted author-time derivation of SPEC_PROPS; never called at selection time.

    A prose-matched property is declared only if its runtime-guarded form holds for the reference
    on every independently drawn authoring input plus the public probe inputs. The authoring seed
    is disjoint from the private acceptance suite seed (41090) and suite boundary constants, so
    binding decisions never see acceptance inputs (Astra pre-lease condition, 2027-01-01). The
    gate test re-derives and compares against the frozen declaration.
    """
    decl = {}
    for fam in bank.FAMILIES:
        inputs = fam["gen"](random.Random(authoring_seed)) + probe_inputs(fam, probe_seed)
        kws = []
        for kw, fn in RULES:
            if kw not in fam["prompt"].lower():
                continue
            guarded = _guarded(kw, fn)
            if all(guarded(x, fam["ref"](x)) for x in inputs):
                kws.append(kw)
        decl[fam["family"]] = kws
    return decl


def candidate_records(meta, vectors, prop_pass):
    """Assemble search.select inputs from worker execution vectors + property verdicts."""
    need(len(meta) == len(vectors) == len(prop_pass), "Candidate/verdict count mismatch")
    recs = []
    for m, vec, pp in zip(meta, vectors, prop_pass):
        need(set(m) == {"code", "stop", "interface_ok", "public_ok"}, "Invalid candidate meta")
        recs.append(dict(m, vector=vec, unit_passed=sum(pp), props_passed=sum(pp),
                         props_total=len(pp)))
    return recs
