"""011-S independent task-bank authoring (Exp 011). Trusted references only; no model/benchmark use.

Authors fresh, family-disjoint, anchor-free coding tasks with an independent acceptance suite
(seeded cases + boundary cases + metamorphic properties) and plausible mutants. References and
mutants here are trusted author code; untrusted candidate execution stays on the isolated worker.
Public export carries only the specification; suites/references stay private.
"""
import random
from hashlib import sha256
from protocol import need, save_new, fingerprint, IDS

DEV = {str(i) for i in IDS} | {f"mbpp/{i}" for i in IDS} | {f"task_{i}" for i in IDS}


def _primes(n):
    if n < 2:
        return []
    sieve = [True] * n
    sieve[0] = sieve[1] = False
    for i in range(2, int(n ** 0.5) + 1):
        if sieve[i]:
            for j in range(i * i, n, i):
                sieve[j] = False
    return [i for i in range(n) if sieve[i]]


def _fib(n):
    a, b = 0, 1
    for _ in range(n):
        a, b = b, a + b
    return a


def _collatz(n):
    steps = 0
    while n != 1:
        n = n // 2 if n % 2 == 0 else 3 * n + 1
        steps += 1
    return steps


def _caesar(x):
    s, k = x
    out = []
    for ch in s:
        if "a" <= ch <= "z":
            out.append(chr((ord(ch) - 97 + k) % 26 + 97))
        elif "A" <= ch <= "Z":
            out.append(chr((ord(ch) - 65 + k) % 26 + 65))
        else:
            out.append(ch)
    return "".join(out)


def _interleave(x):
    a, b = x
    out = []
    for i in range(max(len(a), len(b))):
        if i < len(a):
            out.append(a[i])
        if i < len(b):
            out.append(b[i])
    return out


def _merge(x):
    a, b = x
    out = dict(a)
    for k, v in b.items():
        out[k] = out.get(k, 0) + v
    return out


def _bsearch(x):
    arr, t = x
    lo, hi = 0, len(arr) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        if arr[mid] == t:
            return mid
        if arr[mid] < t:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1


def _group(x):
    return {"even": [v for v in x if v % 2 == 0], "odd": [v for v in x if v % 2 == 1]}


def _chunks(x):
    a, n = x
    return [a[i:i + n] for i in range(0, len(a), n)]


def _rotate(x):
    a, k = x
    k %= len(a) if a else 1
    return a[k:] + a[:k]


FAMILIES = [
    dict(family="dedup_order", entry="dedup", prompt="Return the distinct elements of the input list in first-occurrence order.",
         ref=lambda x: list(dict.fromkeys(x)), mut=[lambda x: sorted(set(x)), lambda x: list(dict.fromkeys(x))[::-1]],
         boundary=[[], [1], [1, 1], [2, 1, 2]], gen=lambda r: [[r.randint(0, 5) for _ in range(r.randint(0, 9))] for _ in range(32)],
         props=[("multiset", lambda x, o: sorted(o) == sorted(set(x))), ("order", lambda x, o: o == list(dict.fromkeys(x)))]),
    dict(family="dedup_sorted", entry="dedup_sorted", prompt="Return the distinct elements of the input list in ascending order.",
         ref=lambda x: sorted(set(x)), mut=[lambda x: list(dict.fromkeys(x)), lambda x: sorted(x)],
         boundary=[[], [3], [3, 3], [3, 1, 2]], gen=lambda r: [[r.randint(0, 6) for _ in range(r.randint(0, 9))] for _ in range(32)],
         props=[("sorted", lambda x, o: o == sorted(o))]),
    dict(family="stable_sort", entry="stable_sort", prompt="Stably sort a list of [key, value] pairs by key ascending, preserving input order for equal keys.",
         ref=lambda x: sorted(x, key=lambda p: p[0]), mut=[lambda x: sorted(x, key=lambda p: -p[0]), lambda x: sorted(x, key=lambda p: p[1])],
         boundary=[[], [[1, "a"]], [[1, "a"], [1, "b"]], [[2, "a"], [1, "b"]]],
         gen=lambda r: [[[r.randint(0, 3), i] for i in range(r.randint(0, 8))] for _ in range(32)], props=[]),
    dict(family="reverse", entry="reverse", prompt="Return the input list reversed.",
         ref=lambda x: x[::-1], mut=[lambda x: x, lambda x: sorted(x)],
         boundary=[[], [1], [1, 2], [1, 2, 3]], gen=lambda r: [[r.randint(0, 9) for _ in range(r.randint(0, 9))] for _ in range(32)],
         props=[("involution", lambda x, o: o[::-1] == x)]),
    dict(family="rotate_left", entry="rotate", prompt="Rotate the list left by k positions (k may exceed length; empty list stays empty).",
         ref=_rotate, mut=[lambda x: (x[0][-x[1] % len(x[0]):] + x[0][:-x[1] % len(x[0])]) if x[0] else [], lambda x: _rotate([x[0], x[1] + 1])],
         boundary=[[[1, 2, 3], 0], [[1, 2, 3], 3], [[1, 2, 3], 4], [[], 2]],
         gen=lambda r: [[[r.randint(0, 9) for _ in range(r.randint(1, 8))], r.randint(0, 12)] for _ in range(32)], props=[]),
    dict(family="chunk", entry="chunk", prompt="Split the list into consecutive chunks of size n (n>=1); keep a final partial chunk.",
         ref=_chunks, mut=[lambda x: [x[0][i:i + x[1]] for i in range(0, len(x[0]) - x[1] + 1, x[1])], lambda x: _chunks([x[0], x[1] + 1])],
         boundary=[[[1, 2, 3], 1], [[1, 2, 3], 2], [[1, 2, 3], 5], [[], 2]],
         gen=lambda r: [[[r.randint(0, 9) for _ in range(r.randint(0, 10))], r.randint(1, 4)] for _ in range(32)], props=[]),
    dict(family="flatten_one", entry="flatten", prompt="Flatten a list of lists by exactly one level.",
         ref=lambda x: [y for sub in x for y in sub], mut=[lambda x: x, lambda x: [y for sub in x for y in sub[::-1]]],
         boundary=[[], [[]], [[1], [2]], [[1, 2], [3]]], gen=lambda r: [[[r.randint(0, 9) for _ in range(r.randint(0, 3))] for _ in range(r.randint(0, 4))] for _ in range(32)],
         props=[("length", lambda x, o: len(o) == sum(len(s) for s in x))]),
    dict(family="interleave", entry="interleave", prompt="Interleave two lists alternating elements, appending any remainder of the longer list.",
         ref=_interleave, mut=[lambda x: x[0] + x[1], lambda x: [v for p in zip(x[0], x[1]) for v in p]],
         boundary=[[[], []], [[1], []], [[], [1]], [[1, 2], [3]]],
         gen=lambda r: [[[r.randint(0, 9) for _ in range(r.randint(0, 5))], [r.randint(0, 9) for _ in range(r.randint(0, 5))]] for _ in range(32)], props=[]),
    dict(family="palindrome", entry="is_palindrome", prompt="Return True iff the string reads the same forwards and backwards, case-sensitive.",
         ref=lambda s: s == s[::-1], mut=[lambda s: True, lambda s: s.lower() == s.lower()[::-1]],
         boundary=["", "a", "aa", "aA"], gen=lambda r: ["".join(r.choice("abAB") for _ in range(r.randint(0, 8))) for _ in range(32)], props=[]),
    dict(family="anagram", entry="is_anagram", prompt="Return True iff the two strings contain exactly the same characters with the same counts.",
         ref=lambda x: sorted(x[0]) == sorted(x[1]), mut=[lambda x: set(x[0]) == set(x[1]), lambda x: x[0] == x[1]],
         boundary=[["", ""], ["a", "a"], ["ab", "ba"], ["aab", "abb"]],
         gen=lambda r: [["".join(r.choice("abc") for _ in range(r.randint(0, 6))), "".join(r.choice("abc") for _ in range(r.randint(0, 6)))] for _ in range(32)], props=[]),
    dict(family="caesar", entry="caesar", prompt="Shift each ASCII letter forward by k with wraparound within its case; leave other characters unchanged.",
         ref=_caesar, mut=[lambda x: "".join(chr(ord(c) + x[1]) if c.isalpha() else c for c in x[0]), lambda x: _caesar([x[0], -x[1]])],
         boundary=[["abc", 0], ["xyz", 3], ["ABC", 1], ["a-z!", 2]],
         gen=lambda r: [["".join(r.choice("abcXYZz") for _ in range(r.randint(0, 8))), r.randint(0, 30)] for _ in range(32)], props=[]),
    dict(family="title_case", entry="title_case", prompt="Uppercase the first letter of each space-separated word and lowercase the rest; preserve single spaces.",
         ref=lambda s: " ".join(w[:1].upper() + w[1:].lower() for w in s.split(" ")), mut=[lambda s: s.upper(), lambda s: s.capitalize()],
         boundary=["", "a", "hello world", "hELLO wORLD"], gen=lambda r: [" ".join("".join(r.choice("abAB") for _ in range(r.randint(1, 5))) for _ in range(r.randint(1, 4))) for _ in range(32)], props=[]),
    dict(family="gcd", entry="gcd", prompt="Return the greatest common divisor of two non-negative integers (gcd(0,0)=0).",
         ref=lambda x: __import__("math").gcd(x[0], x[1]), mut=[lambda x: min(x), lambda x: x[0] * x[1] // max(1, __import__("math").gcd(x[0], x[1]))],
         boundary=[[0, 0], [0, 5], [6, 9], [7, 13]], gen=lambda r: [[r.randint(0, 60), r.randint(0, 60)] for _ in range(32)], props=[]),
    dict(family="primes_below", entry="primes_below", prompt="Return the ascending list of primes strictly less than n.",
         ref=_primes, mut=[lambda n: _primes(n + 1), lambda n: [p for p in _primes(n) if p != 2]],
         boundary=[0, 2, 3, 10], gen=lambda r: [r.randint(0, 60) for _ in range(32)], props=[]),
    dict(family="fib", entry="fib", prompt="Return the n-th Fibonacci number with fib(0)=0 and fib(1)=1.",
         ref=_fib, mut=[lambda n: _fib(n + 1), lambda n: _fib(n) + (1 if n == 0 else 0)],
         boundary=[0, 1, 2, 10], gen=lambda r: [r.randint(0, 25) for _ in range(32)], props=[]),
    dict(family="collatz", entry="collatz_steps", prompt="Return the number of Collatz steps to reach 1 from n>=1 (even: n/2, odd: 3n+1).",
         ref=_collatz, mut=[lambda n: _collatz(n) + 1, lambda n: _collatz(n + 1)],
         boundary=[1, 2, 3, 27], gen=lambda r: [r.randint(1, 60) for _ in range(32)], props=[]),
    dict(family="digit_sum", entry="digit_sum", prompt="Return the sum of the decimal digits of the absolute value of n.",
         ref=lambda n: sum(int(c) for c in str(abs(n))), mut=[lambda n: sum(int(c) for c in str(n)) if n >= 0 else 0, lambda n: abs(n)],
         boundary=[0, 7, -12, 101], gen=lambda r: [r.randint(-999, 999) for _ in range(32)], props=[]),
    dict(family="invert_dict", entry="invert", prompt="Invert a dict with unique values to {value: key}.",
         ref=lambda d: {v: k for k, v in d.items()}, mut=[lambda d: dict(d), lambda d: {k: k for k in d}],
         boundary=[{}, {"a": 1}, {"a": 1, "b": 2}, {"x": 0}], gen=lambda r: [{f"k{i}": i for i in range(r.randint(0, 6))} for _ in range(32)], props=[]),
    dict(family="merge_sum", entry="merge_sum", prompt="Merge two int-valued dicts, summing values for shared keys.",
         ref=_merge, mut=[lambda x: dict(x[0], **x[1]), lambda x: dict(x[0])],
         boundary=[[{}, {}], [{"a": 1}, {}], [{"a": 1}, {"a": 2}], [{"a": 1}, {"b": 2}]],
         gen=lambda r: [[{k: r.randint(0, 5) for k in "abc"[:r.randint(0, 3)]}, {k: r.randint(0, 5) for k in "abc"[:r.randint(0, 3)]}] for _ in range(32)], props=[]),
    dict(family="group_parity", entry="group_parity", prompt="Group integers into {'even': [...], 'odd': [...]} preserving input order within each group.",
         ref=_group, mut=[lambda x: {"even": sorted(v for v in x if v % 2 == 0), "odd": sorted(v for v in x if v % 2 == 1)}, lambda x: {"even": _group(x)["odd"], "odd": _group(x)["even"]}],
         boundary=[[], [1], [2], [3, 1, 2]], gen=lambda r: [[r.randint(0, 9) for _ in range(r.randint(0, 9))] for _ in range(32)], props=[]),
    dict(family="count_vowels", entry="count_vowels", prompt="Count vowels (a,e,i,o,u) in the string, case-insensitive.",
         ref=lambda s: sum(c in "aeiou" for c in s.lower()), mut=[lambda s: sum(c in "aeiou" for c in s), lambda s: sum(c not in "aeiou" for c in s.lower())],
         boundary=["", "a", "AEIOU", "xyz"], gen=lambda r: ["".join(r.choice("aeiouxyzAB") for _ in range(r.randint(0, 10))) for _ in range(32)], props=[]),
    dict(family="running_max", entry="running_max", prompt="Return the running maximum of the input list (empty in, empty out).",
         ref=lambda x: [max(x[:i + 1]) for i in range(len(x))], mut=[lambda x: [min(x[:i + 1]) for i in range(len(x))], lambda x: [sum(x[:i + 1]) for i in range(len(x))]],
         boundary=[[], [1], [2, 1], [1, 3, 2]], gen=lambda r: [[r.randint(0, 9) for _ in range(r.randint(0, 9))] for _ in range(32)], props=[]),
    dict(family="bsearch", entry="bsearch", prompt="Return the index of target in the ascending sorted list, or -1 if absent.",
         ref=_bsearch, mut=[lambda x: x[0].index(x[1]) if x[1] in x[0] else len(x[0]), lambda x: 0],
         boundary=[[[], 1], [[1], 1], [[1, 3], 2], [[1, 3, 5], 5]],
         gen=lambda r: [(lambda a: [a, r.choice(a + [99])])(sorted(r.sample(range(20), r.randint(0, 8)))) for _ in range(32)], props=[]),
    dict(family="transpose", entry="transpose", prompt="Transpose a non-empty rectangular matrix (list of equal-length rows).",
         ref=lambda m: [list(r) for r in zip(*m)], mut=[lambda m: m, lambda m: [r[::-1] for r in m]],
         boundary=[[[1]], [[1, 2]], [[1], [2]], [[1, 2], [3, 4]]],
         gen=lambda r: [[[r.randint(0, 9) for _ in range(r.randint(1, 4))] for _ in range(r.randint(1, 4))] for _ in range(32)], props=[]),
]


def build_task(fam, seed=41090):
    r = random.Random(seed)
    inputs = list(fam["boundary"]) + fam["gen"](r)
    checks = [dict(check_id=f"c{i:03d}", input=x, expected=fam["ref"](x)) for i, x in enumerate(inputs)]
    return dict(id=f"vajra/011/{fam['family']}", family=fam["family"], prompt=fam["prompt"],
                entry=fam["entry"], anchors=[], checks=checks,
                props=[name for name, _ in fam["props"]])


def validate(fam, seed=41090):
    t = build_task(fam, seed)
    need(len(t["checks"]) >= 36, "Need >=4 boundary + >=32 seeded cases")
    for c in t["checks"]:
        need(fam["ref"](c["input"]) == c["expected"], "Reference fails own suite")
    for m in fam["mut"]:
        caught = any(m(c["input"]) != c["expected"] for c in t["checks"])
        need(caught, f"Mutant not caught in {fam['family']}")
    need(all(m is not fam["ref"] for m in fam["mut"]), "Mutant equals reference")
    return t


def build_bank(seed=41090):
    fams = [f["family"] for f in FAMILIES]
    need(len(fams) == len(set(fams)), "Duplicate families")
    tasks, suites = [], {}
    for fam in FAMILIES:
        t = validate(fam, seed)
        need(t["id"] not in DEV and not t["id"].split("/")[-1].isdigit(), "Contaminated id")
        tasks.append({k: t[k] for k in ("id", "family", "prompt", "entry", "anchors")})
        suites[t["id"]] = dict(checks=t["checks"], props=t["props"],
                               reference_h=sha256(fam["ref"].__code__.co_code).hexdigest(),
                               suite_h=fingerprint(t["checks"]))
    return dict(schema="bank-011s-v1", tasks=tasks, suites=suites,
                bank_fingerprint=fingerprint(tasks))


def export(tasks_path, suites_path, seed=41090):
    bank = build_bank(seed)
    save_new(tasks_path, bank["tasks"])
    save_new(suites_path, bank["suites"])
    return bank


def lease_budget(decode_tps, train_tps, n_tasks=100):
    """Pure budget math for the 4-arm diagnostic + conditional SFT (per reconciled design)."""
    arms = {"G-nothink": 1024, "G-think": 4096, "K8-nothink": 8 * 1024, "K4-think": 4 * 4096}
    gen_tokens = n_tasks * sum(arms.values())
    gen_min = gen_tokens / max(1, decode_tps) / 60
    train_tokens = 153600
    train_ok = train_tps >= 1500
    return dict(gen_tokens=gen_tokens, gen_minutes=round(gen_min, 1),
                fits_lease=gen_min <= 40, train_tokens_at_200tps=train_tokens,
                train_viable=train_ok, abort_training_below_tps=500)
