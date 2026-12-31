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
    dict(family="invert_dict", entry="invert", prompt="Invert a dict with unique string values to {value: key}.",
         ref=lambda d: {v: k for k, v in d.items()}, mut=[lambda d: dict(d), lambda d: {k: k for k in d}],
         boundary=[{}, {"a": "x"}, {"a": "x", "b": "y"}, {"x": "z"}], gen=lambda r: [{f"k{i}": f"v{i}" for i in range(r.randint(0, 6))} for _ in range(32)], props=[]),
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

FAMILIES += [
    dict(family="sort_desc", entry="sort_desc", prompt="Return the input list sorted in descending order.",
         ref=lambda x: sorted(x, reverse=True), mut=[lambda x: sorted(x), lambda x: x],
         boundary=[[], [1], [1, 2], [3, 1, 2]], gen=lambda r: [[r.randint(0, 9) for _ in range(r.randint(0, 9))] for _ in range(32)], props=[]),
    dict(family="sum_list", entry="sum_list", prompt="Return the sum of the input list (empty sum is 0).",
         ref=lambda x: sum(x), mut=[lambda x: __import__("math").prod(x), lambda x: len(x)],
         boundary=[[], [1], [1, 2], [-1, 1]], gen=lambda r: [[r.randint(-9, 9) for _ in range(r.randint(0, 9))] for _ in range(32)], props=[]),
    dict(family="product_list", entry="product_list", prompt="Return the product of the input list (empty product is 1).",
         ref=lambda x: __import__("math").prod(x), mut=[lambda x: sum(x), lambda x: 0],
         boundary=[[], [2], [2, 3], [0, 5]], gen=lambda r: [[r.randint(0, 5) for _ in range(r.randint(0, 6))] for _ in range(32)], props=[]),
    dict(family="max_list", entry="max_list", prompt="Return the maximum of a non-empty input list.",
         ref=lambda x: max(x), mut=[lambda x: min(x), lambda x: sum(x)],
         boundary=[[1], [1, 2], [2, 1], [-3, -1]], gen=lambda r: [[r.randint(-9, 9) for _ in range(r.randint(1, 9))] for _ in range(32)], props=[]),
    dict(family="min_list", entry="min_list", prompt="Return the minimum of a non-empty input list.",
         ref=lambda x: min(x), mut=[lambda x: max(x), lambda x: 0],
         boundary=[[1], [1, 2], [2, 1], [-3, -1]], gen=lambda r: [[r.randint(-9, 9) for _ in range(r.randint(1, 9))] for _ in range(32)], props=[]),
    dict(family="mean", entry="mean", prompt="Return the arithmetic mean of a non-empty input list.",
         ref=lambda x: sum(x) / len(x), mut=[lambda x: sorted(x)[len(x) // 2], lambda x: sum(x)],
         boundary=[[1], [1, 2], [1, 3], [2, 4, 6]], gen=lambda r: [[r.randint(0, 9) for _ in range(r.randint(1, 9))] for _ in range(32)], props=[]),
    dict(family="median", entry="median", prompt="Return the median of a non-empty list (average of the two middle values for even length).",
         ref=lambda x: (lambda s: (s[(len(s) - 1) // 2] + s[len(s) // 2]) / 2)(sorted(x)),
         mut=[lambda x: sum(x) / len(x), lambda x: sorted(x)[(len(x) - 1) // 2]],
         boundary=[[1], [1, 2], [3, 1, 2], [4, 1, 3, 2]], gen=lambda r: [[r.randint(0, 9) for _ in range(r.randint(1, 9))] for _ in range(32)], props=[]),
    dict(family="mode", entry="mode", prompt="Return the most frequent value of a non-empty list; on a tie return the smallest tied value.",
         ref=lambda x: min({v for v in x if x.count(v) == max(map(x.count, x))}),
         mut=[lambda x: x[0], lambda x: max(x)],
         boundary=[[1], [2, 1, 1, 2], [3, 3, 1], [5]], gen=lambda r: [[r.randint(0, 4) for _ in range(r.randint(1, 9))] for _ in range(32)], props=[]),
    dict(family="cumulative_sum", entry="cumsum", prompt="Return the running (prefix) sums of the input list.",
         ref=lambda x: [sum(x[:i + 1]) for i in range(len(x))], mut=[lambda x: [max(x[:i + 1]) for i in range(len(x))], lambda x: [sum(x[i:]) for i in range(len(x))]],
         boundary=[[], [1], [1, 2], [1, -1]], gen=lambda r: [[r.randint(-5, 5) for _ in range(r.randint(0, 9))] for _ in range(32)], props=[]),
    dict(family="differences", entry="diffs", prompt="Return consecutive differences x[i+1]-x[i] (empty or single input gives empty).",
         ref=lambda x: [x[i + 1] - x[i] for i in range(len(x) - 1)], mut=[lambda x: [x[i + 1] + x[i] for i in range(len(x) - 1)], lambda x: x],
         boundary=[[], [1], [1, 3], [3, 1]], gen=lambda r: [[r.randint(0, 9) for _ in range(r.randint(0, 9))] for _ in range(32)], props=[]),
    dict(family="zip_add", entry="zip_add", prompt="Element-wise sum of two equal-length lists.",
         ref=lambda x: [a + b for a, b in zip(x[0], x[1])], mut=[lambda x: x[0] + x[1], lambda x: [a * b for a, b in zip(x[0], x[1])]],
         boundary=[[[], []], [[1], [2]], [[1, 2], [3, 4]], [[0], [0]]],
         gen=lambda r: [(lambda n: [[r.randint(0, 9) for _ in range(n)], [r.randint(0, 9) for _ in range(n)]])(r.randint(0, 6)) for _ in range(32)], props=[]),
    dict(family="dot_product", entry="dot", prompt="Return the dot product of two equal-length lists.",
         ref=lambda x: sum(a * b for a, b in zip(x[0], x[1])), mut=[lambda x: sum(x[0]) + sum(x[1]), lambda x: len(x[0])],
         boundary=[[[], []], [[1], [2]], [[1, 2], [3, 4]], [[0, 1], [1, 0]]],
         gen=lambda r: [(lambda n: [[r.randint(0, 5) for _ in range(n)], [r.randint(0, 5) for _ in range(n)]])(r.randint(0, 6)) for _ in range(32)], props=[]),
    dict(family="clamp", entry="clamp", prompt="Clamp every element of the list into the inclusive range [lo, hi].",
         ref=lambda x: [min(max(v, x[1]), x[2]) for v in x[0]], mut=[lambda x: x[0], lambda x: [min(v, x[2]) for v in x[0]]],
         boundary=[[[1, 5, 9], 2, 8], [[], 0, 1], [[-5], 0, 1], [[5], 0, 1]],
         gen=lambda r: [[[r.randint(-9, 9) for _ in range(r.randint(0, 8))], r.randint(-3, 0), r.randint(1, 4)] for _ in range(32)], props=[]),
    dict(family="normalize_minmax", entry="normalize", prompt="Min-max normalize a non-empty list to [0,1]; a constant list maps to all zeros.",
         ref=lambda x: (lambda lo, hi: [0.0] * len(x) if hi == lo else [(v - lo) / (hi - lo) for v in x])(min(x), max(x)),
         mut=[lambda x: [v / max(x) for v in x], lambda x: x],
         boundary=[[1], [1, 1], [0, 2], [1, 3, 5]], gen=lambda r: [[r.randint(0, 9) for _ in range(r.randint(1, 8))] for _ in range(32)], props=[]),
    dict(family="filter_positive", entry="filter_pos", prompt="Keep only elements strictly greater than zero, in order.",
         ref=lambda x: [v for v in x if v > 0], mut=[lambda x: [v for v in x if v >= 0], lambda x: [v for v in x if v < 0]],
         boundary=[[], [0], [-1, 1], [0, 2]], gen=lambda r: [[r.randint(-5, 5) for _ in range(r.randint(0, 9))] for _ in range(32)], props=[]),
    dict(family="partition_parity", entry="partition", prompt="Return [evens, odds] as two lists preserving input order within each.",
         ref=lambda x: [[v for v in x if v % 2 == 0], [v for v in x if v % 2 == 1]],
         mut=[lambda x: [[v for v in x if v % 2 == 1], [v for v in x if v % 2 == 0]], lambda x: [sorted(v for v in x if v % 2 == 0), sorted(v for v in x if v % 2 == 1)]],
         boundary=[[], [1], [2], [3, 1, 2]], gen=lambda r: [[r.randint(0, 9) for _ in range(r.randint(0, 9))] for _ in range(32)], props=[]),
    dict(family="take_while_less", entry="take_while", prompt="Return the longest prefix of elements strictly less than t.",
         ref=lambda x: (lambda a, t: a[:next((i for i, v in enumerate(a) if v >= t), len(a))])(x[0], x[1]),
         mut=[lambda x: [v for v in x[0] if v < x[1]], lambda x: (lambda a, t: a[next((i for i, v in enumerate(a) if v >= t), len(a)):])(x[0], x[1])],
         boundary=[[[1, 2, 3], 2], [[3, 1], 2], [[], 1], [[1, 1], 1]],
         gen=lambda r: [[[r.randint(0, 5) for _ in range(r.randint(0, 8))], r.randint(0, 5)] for _ in range(32)], props=[]),
    dict(family="collapse_runs", entry="collapse", prompt="Collapse consecutive duplicate runs to a single occurrence (keep first of each run).",
         ref=lambda x: [v for i, v in enumerate(x) if i == 0 or v != x[i - 1]], mut=[lambda x: list(dict.fromkeys(x)), lambda x: x],
         boundary=[[], [1, 1], [1, 2, 1], [1, 1, 2, 2]], gen=lambda r: [[r.randint(0, 3) for _ in range(r.randint(0, 9))] for _ in range(32)], props=[]),
    dict(family="rle_encode", entry="rle", prompt="Run-length encode the list as [value, count] pairs for consecutive runs.",
         ref=lambda x: [[v, sum(1 for _ in g)] for v, g in __import__("itertools").groupby(x)],
         mut=[lambda x: [[v, 1] for v, _ in __import__("itertools").groupby(x)], lambda x: list(dict.fromkeys(x))],
         boundary=[[], [1], [1, 1], [1, 2, 2]], gen=lambda r: [[r.randint(0, 3) for _ in range(r.randint(0, 9))] for _ in range(32)], props=[]),
    dict(family="rle_decode", entry="rle_decode", prompt="Decode [value, count] run pairs back into the flat list.",
         ref=lambda x: [v for v, c in x for _ in range(c)], mut=[lambda x: [v for v, _ in x], lambda x: [v for v, c in x for _ in range(c + 1)]],
         boundary=[[], [[1, 1]], [[1, 2]], [[1, 2], [2, 1]]],
         gen=lambda r: [[[r.randint(0, 4), r.randint(1, 3)] for _ in range(r.randint(0, 5))] for _ in range(32)], props=[]),
    dict(family="window_sum", entry="window_sum", prompt="Return sums of every consecutive window of size k (empty if len<k).",
         ref=lambda x: [sum(x[0][i:i + x[1]]) for i in range(len(x[0]) - x[1] + 1)],
         mut=[lambda x: [sum(x[0][i:i + x[1] + 1]) for i in range(len(x[0]) - x[1])], lambda x: [sum(x[0][:i + 1]) for i in range(len(x[0]))]],
         boundary=[[[1, 2], 3], [[1, 2, 3], 2], [[1, 2, 3], 1], [[], 1]],
         gen=lambda r: [[[r.randint(0, 5) for _ in range(r.randint(0, 8))], r.randint(1, 3)] for _ in range(32)], props=[]),
    dict(family="moving_average", entry="moving_avg", prompt="Return means of every consecutive window of size k (empty if len<k).",
         ref=lambda x: [sum(x[0][i:i + x[1]]) / x[1] for i in range(len(x[0]) - x[1] + 1)],
         mut=[lambda x: [sum(x[0][i:i + x[1]]) for i in range(len(x[0]) - x[1] + 1)], lambda x: [sum(x[0][i:i + x[1] - 1]) / max(1, x[1] - 1) for i in range(len(x[0]) - x[1] + 2)]],
         boundary=[[[1, 2], 3], [[1, 2, 3], 2], [[2, 4], 2], [[], 1]],
         gen=lambda r: [[[r.randint(0, 6) for _ in range(r.randint(0, 8))], r.randint(1, 3)] for _ in range(32)], props=[]),
    dict(family="pad_left", entry="pad_left", prompt="Left-pad the list with value v to total length n (truncate from the right if already longer).",
         ref=lambda x: ([x[2]] * max(0, x[1] - len(x[0])) + x[0])[:x[1]], mut=[lambda x: (x[0] + [x[2]] * max(0, x[1] - len(x[0])))[:x[1]], lambda x: x[0][:x[1]]],
         boundary=[[[1], 3, 0], [[1, 2, 3], 2, 0], [[], 2, 9], [[1], 1, 0]],
         gen=lambda r: [[[r.randint(0, 5) for _ in range(r.randint(0, 5))], r.randint(0, 6), r.randint(0, 2)] for _ in range(32)], props=[]),
    dict(family="repeat_list", entry="repeat", prompt="Concatenate n copies of the list (n>=0).",
         ref=lambda x: x[0] * x[1], mut=[lambda x: x[0] * (x[1] + 1), lambda x: [v for v in x[0] for _ in range(x[1])]],
         boundary=[[[1], 0], [[1], 2], [[1, 2], 2], [[], 3]],
         gen=lambda r: [[[r.randint(0, 5) for _ in range(r.randint(0, 4))], r.randint(0, 3)] for _ in range(32)], props=[]),
    dict(family="cycle_take", entry="cycle_take", prompt="Return the first n elements of the list cycled infinitely (empty list gives empty).",
         ref=lambda x: [x[0][i % len(x[0])] for i in range(x[1])] if x[0] else [],
         mut=[lambda x: x[0] * x[1], lambda x: (x[0] * x[1])[::-1]],
         boundary=[[[1, 2], 5], [[1], 3], [[], 2], [[1, 2], 0]],
         gen=lambda r: [[[r.randint(0, 5) for _ in range(r.randint(1, 4))], r.randint(0, 8)] for _ in range(32)], props=[]),
    dict(family="enumerate_pairs", entry="enumerate_pairs", prompt="Return [index, value] pairs with 0-based indices.",
         ref=lambda x: [[i, v] for i, v in enumerate(x)], mut=[lambda x: [[v, i] for i, v in enumerate(x)], lambda x: [[i + 1, v] for i, v in enumerate(x)]],
         boundary=[[], [7], [7, 8], [0]], gen=lambda r: [[r.randint(0, 9) for _ in range(r.randint(0, 6))] for _ in range(32)], props=[]),
    dict(family="index_of_all", entry="indices", prompt="Return all indices where the value occurs, ascending (empty if absent).",
         ref=lambda x: [i for i, v in enumerate(x[0]) if v == x[1]], mut=[lambda x: ([x[0].index(x[1])] if x[1] in x[0] else []), lambda x: x[0].count(x[1])],
         boundary=[[[1, 2, 1], 1], [[1], 2], [[], 1], [[2, 2], 2]],
         gen=lambda r: [[[r.randint(0, 3) for _ in range(r.randint(0, 8))], r.randint(0, 3)] for _ in range(32)], props=[]),
    dict(family="replace_value", entry="replace", prompt="Replace every occurrence of a with b in the list.",
         ref=lambda x: [x[2] if v == x[1] else v for v in x[0]], mut=[lambda x: [x[1] if v == x[2] else v for v in x[0]], lambda x: x[0]],
         boundary=[[[1, 2, 1], 1, 9], [[], 1, 9], [[2], 1, 9], [[1], 1, 1]],
         gen=lambda r: [[[r.randint(0, 3) for _ in range(r.randint(0, 8))], r.randint(0, 3), r.randint(4, 6)] for _ in range(32)], props=[]),
    dict(family="remove_value", entry="remove", prompt="Remove every occurrence of the value from the list.",
         ref=lambda x: [v for v in x[0] if v != x[1]], mut=[lambda x: (lambda a: a[:a.index(x[1])] + a[a.index(x[1]) + 1:] if x[1] in a else a)(x[0]), lambda x: [v for v in x[0] if v == x[1]]],
         boundary=[[[1, 2, 1], 1], [[1], 2], [[], 1], [[2, 2], 2]],
         gen=lambda r: [[[r.randint(0, 3) for _ in range(r.randint(0, 8))], r.randint(0, 3)] for _ in range(32)], props=[]),
    dict(family="insert_at", entry="insert_at", prompt="Insert value v at index i (i within [0, len]).",
         ref=lambda x: x[0][:x[1]] + [x[2]] + x[0][x[1]:], mut=[lambda x: x[0] + [x[2]], lambda x: x[0][:x[1]] + [x[2]] + x[0][x[1] + 1:]],
         boundary=[[[1, 2], 1, 9], [[], 0, 9], [[1], 0, 9], [[1], 1, 9]],
         gen=lambda r: [(lambda a: [a, r.randint(0, len(a)), r.randint(0, 9)])([r.randint(0, 5) for _ in range(r.randint(0, 5))]) for _ in range(32)], props=[]),
    dict(family="swap_positions", entry="swap", prompt="Swap the elements at indices i and j.",
         ref=lambda x: (lambda a, i, j: a[:i] + [a[j]] + a[i + 1:j] + [a[i]] + a[j + 1:] if i < j else a)(x[0], x[1], x[2]),
         mut=[lambda x: x[0], lambda x: x[0][::-1]],
         boundary=[[[1, 2], 0, 1], [[1, 2, 3], 0, 2], [[1], 0, 0], [[1, 2, 3], 1, 1]],
         gen=lambda r: [(lambda a: [a, 0, len(a) - 1])([r.randint(0, 9) for _ in range(r.randint(2, 6))]) for _ in range(32)], props=[]),
    dict(family="split_at", entry="split_at", prompt="Split the list into [prefix, suffix] at index i.",
         ref=lambda x: [x[0][:x[1]], x[0][x[1]:]], mut=[lambda x: [x[0][:x[1] + 1], x[0][x[1] + 1:]], lambda x: [x[0][x[1]:], x[0][:x[1]]]],
         boundary=[[[1, 2, 3], 1], [[1], 0], [[1], 1], [[], 0]],
         gen=lambda r: [(lambda a: [a, r.randint(0, len(a))])([r.randint(0, 5) for _ in range(r.randint(0, 6))]) for _ in range(32)], props=[]),
    dict(family="concat_lists", entry="concat", prompt="Concatenate a list of lists into one flat list (one level).",
         ref=lambda x: [v for sub in x for v in sub], mut=[lambda x: x, lambda x: sum(x, [])[::-1]],
         boundary=[[], [[]], [[1], [2]], [[1, 2], [3]]], gen=lambda r: [[[r.randint(0, 5) for _ in range(r.randint(0, 3))] for _ in range(r.randint(0, 4))] for _ in range(32)], props=[]),
    dict(family="zip_longest_fill", entry="zip_fill", prompt="Zip two lists into pairs, filling missing positions with f (length = max).",
         ref=lambda x: [[x[0][i] if i < len(x[0]) else x[2], x[1][i] if i < len(x[1]) else x[2]] for i in range(max(len(x[0]), len(x[1])))],
         mut=[lambda x: [[a, b] for a, b in zip(x[0], x[1])], lambda x: x[0] + x[1]],
         boundary=[[[1], [2, 3], 0], [[], [], 0], [[1, 2], [3], 9], [[1], [2], 0]],
         gen=lambda r: [[[r.randint(0, 5) for _ in range(r.randint(0, 5))], [r.randint(0, 5) for _ in range(r.randint(0, 5))], r.randint(0, 2)] for _ in range(32)], props=[]),
    dict(family="dict_keys_sorted", entry="keys_sorted", prompt="Return the dict's keys sorted ascending.",
         ref=lambda d: sorted(d), mut=[lambda d: sorted(d.values()), lambda d: sorted(d, reverse=True)],
         boundary=[{}, {"b": 1, "a": 2}, {"a": 1}, {"z": 0, "a": 0}], gen=lambda r: [{k: r.randint(0, 5) for k in r.sample("abcd", r.randint(0, 4))} for _ in range(32)], props=[]),
    dict(family="dict_values_sum", entry="values_sum", prompt="Return the sum of the dict's values (empty is 0).",
         ref=lambda d: sum(d.values()), mut=[lambda d: len(d), lambda d: __import__("math").prod(d.values())],
         boundary=[{}, {"a": 1}, {"a": 1, "b": 2}, {"a": 0}], gen=lambda r: [{k: r.randint(0, 5) for k in r.sample("abcd", r.randint(0, 4))} for _ in range(32)], props=[]),
    dict(family="dict_filter_gt", entry="filter_gt", prompt="Keep only entries whose value is strictly greater than t.",
         ref=lambda x: {k: v for k, v in x[0].items() if v > x[1]}, mut=[lambda x: {k: v for k, v in x[0].items() if v >= x[1]}, lambda x: list(x[0])],
         boundary=[[{"a": 1, "b": 2}, 1], [{}, 0], [{"a": 1}, 1], [{"a": 2}, 1]],
         gen=lambda r: [[{k: r.randint(0, 5) for k in r.sample("abcd", r.randint(0, 4))}, r.randint(0, 5)] for _ in range(32)], props=[]),
    dict(family="dict_map_values", entry="map_values", prompt="Return a new dict with every value doubled.",
         ref=lambda d: {k: 2 * v for k, v in d.items()}, mut=[lambda d: dict(d), lambda d: {k: v * v for k, v in d.items()}],
         boundary=[{}, {"a": 1}, {"a": 0}, {"a": 1, "b": 2}], gen=lambda r: [{k: r.randint(0, 5) for k in r.sample("abcd", r.randint(0, 4))} for _ in range(32)], props=[]),
    dict(family="dict_from_lists", entry="from_lists", prompt="Build a dict zipping keys to values (equal length).",
         ref=lambda x: dict(zip(x[0], x[1])), mut=[lambda x: dict(zip(x[1], x[0])), lambda x: dict(zip(x[0], x[1][::-1]))],
         boundary=[[[], []], [["a"], [1]], [["a", "b"], [1, 2]], [["a"], [0]]],
         gen=lambda r: [(lambda ks: [ks, [r.randint(0, 5) for _ in ks]])(r.sample("abcd", r.randint(0, 4))) for _ in range(32)], props=[]),
    dict(family="char_counts", entry="char_counts", prompt="Return a dict of character counts for the string.",
         ref=lambda s: {c: s.count(c) for c in sorted(set(s))}, mut=[lambda s: {c: 1 for c in set(s)}, lambda s: {w: 1 for w in s.split()}],
         boundary=["", "a", "aab", "ab a"], gen=lambda r: ["".join(r.choice("ab c") for _ in range(r.randint(0, 8))) for _ in range(32)], props=[]),
    dict(family="group_lengths", entry="group_lengths", prompt="Group strings by length into [length, [strings]] pairs sorted by length, preserving order within each group.",
         ref=lambda x: [[L, [s for s in x if len(s) == L]] for L in sorted({len(s) for s in x})],
         mut=[lambda x: [[s[:1], [t for t in x if t[:1] == s[:1]]] for s in x], lambda x: [[L, sorted(s for s in x if len(s) == L)] for L in sorted({len(s) for s in x})]],
         boundary=[[], ["a"], ["a", "bb"], ["bb", "a", "c"]],
         gen=lambda r: [["".join(r.choice("ab") for _ in range(r.randint(0, 4))) for _ in range(r.randint(0, 6))] for _ in range(32)], props=[]),
    dict(family="set_union", entry="union", prompt="Return the sorted union of two lists (distinct).",
         ref=lambda x: sorted(set(x[0]) | set(x[1])), mut=[lambda x: sorted(set(x[0]) & set(x[1])), lambda x: sorted(x[0] + x[1])],
         boundary=[[[], []], [[1], [2]], [[1], [1]], [[2], [1]]],
         gen=lambda r: [[[r.randint(0, 5) for _ in range(r.randint(0, 5))], [r.randint(0, 5) for _ in range(r.randint(0, 5))]] for _ in range(32)], props=[]),
    dict(family="set_intersection", entry="intersection", prompt="Return the sorted intersection of two lists (distinct).",
         ref=lambda x: sorted(set(x[0]) & set(x[1])), mut=[lambda x: sorted(set(x[0]) | set(x[1])), lambda x: sorted(set(x[0]) - set(x[1]))],
         boundary=[[[], []], [[1], [2]], [[1, 2], [2, 3]], [[1], [1]]],
         gen=lambda r: [[[r.randint(0, 5) for _ in range(r.randint(0, 5))], [r.randint(0, 5) for _ in range(r.randint(0, 5))]] for _ in range(32)], props=[]),
    dict(family="set_difference", entry="difference", prompt="Return the sorted elements of the first list not in the second (distinct).",
         ref=lambda x: sorted(set(x[0]) - set(x[1])), mut=[lambda x: sorted(set(x[1]) - set(x[0])), lambda x: sorted(set(x[0]) ^ set(x[1]))],
         boundary=[[[], []], [[1], [2]], [[1, 2], [2]], [[2], [1]]],
         gen=lambda r: [[[r.randint(0, 5) for _ in range(r.randint(0, 5))], [r.randint(0, 5) for _ in range(r.randint(0, 5))]] for _ in range(32)], props=[]),
    dict(family="set_symdiff", entry="symdiff", prompt="Return the sorted symmetric difference of two lists (distinct).",
         ref=lambda x: sorted(set(x[0]) ^ set(x[1])), mut=[lambda x: sorted(set(x[0]) | set(x[1])), lambda x: sorted(set(x[0]) & set(x[1]))],
         boundary=[[[], []], [[1], [2]], [[1, 2], [2, 3]], [[1], [1]]],
         gen=lambda r: [[[r.randint(0, 5) for _ in range(r.randint(0, 5))], [r.randint(0, 5) for _ in range(r.randint(0, 5))]] for _ in range(32)], props=[]),
    dict(family="is_subset", entry="is_subset", prompt="Return True iff every element of the first list is in the second.",
         ref=lambda x: set(x[0]) <= set(x[1]), mut=[lambda x: set(x[0]) == set(x[1]), lambda x: set(x[0]) >= set(x[1])],
         boundary=[[[], []], [[1], [1, 2]], [[1, 2], [1]], [[1], []]],
         gen=lambda r: [[[r.randint(0, 4) for _ in range(r.randint(0, 4))], [r.randint(0, 4) for _ in range(r.randint(0, 5))]] for _ in range(32)], props=[]),
    dict(family="reverse_words", entry="reverse_words", prompt="Reverse the order of space-separated words (single spaces).",
         ref=lambda s: " ".join(s.split(" ")[::-1]), mut=[lambda s: s[::-1], lambda s: s],
         boundary=["", "a", "a b", "ab cd"], gen=lambda r: [" ".join("".join(r.choice("ab") for _ in range(r.randint(1, 3))) for _ in range(r.randint(1, 4))) for _ in range(32)], props=[]),
    dict(family="count_sub", entry="count_sub", prompt="Count non-overlapping occurrences of the substring in the string.",
         ref=lambda x: x[0].count(x[1]), mut=[lambda x: sum(x[0][i:i + len(x[1])] == x[1] for i in range(len(x[0]) - len(x[1]) + 1)), lambda x: x[0].count(x[1][:1])],
         boundary=[["aaa", "aa"], ["", "a"], ["abc", "d"], ["aaaa", "aa"]],
         gen=lambda r: [["".join(r.choice("ab") for _ in range(r.randint(0, 8))), "".join(r.choice("ab") for _ in range(r.randint(1, 2)))] for _ in range(32)], props=[]),
    dict(family="strip_chars", entry="strip_chars", prompt="Strip any of the given characters from both ends of the string.",
         ref=lambda x: x[0].strip(x[1]), mut=[lambda x: x[0].lstrip(x[1]), lambda x: x[0].replace(x[1], "")],
         boundary=[["xxaxx", "x"], ["", "x"], ["abc", ""], ["axa", "x"]],
         gen=lambda r: [["".join(r.choice("xab") for _ in range(r.randint(0, 8))), "x"] for _ in range(32)], props=[]),
    dict(family="split_join", entry="split_join", prompt="Split on separator a and rejoin with separator b.",
         ref=lambda x: x[2].join(x[0].split(x[1])), mut=[lambda x: x[1].join(x[0].split(x[1])), lambda x: x[2].join(x[0].split(x[1])[::-1])],
         boundary=[["a-b", "-", "+"], ["", "-", "+"], ["a", "-", "+"], ["a-b-c", "-", ""]],
         gen=lambda r: [["-".join("".join(r.choice("ab") for _ in range(r.randint(1, 3))) for _ in range(r.randint(1, 4))), "-", "+"] for _ in range(32)], props=[]),
    dict(family="is_numeric", entry="is_numeric", prompt="Return True iff the string is non-empty and all characters are digits.",
         ref=lambda s: bool(s) and s.isdigit(), mut=[lambda s: any(c.isdigit() for c in s), lambda s: s == "" or s.isdigit()],
         boundary=["", "1", "1a", "12"], gen=lambda r: ["".join(r.choice("012a") for _ in range(r.randint(0, 6))) for _ in range(32)], props=[]),
    dict(family="pad_center", entry="center", prompt="Center the string to width w with pad char p (extra pad on the right for odd gaps).",
         ref=lambda x: x[0].center(x[1], x[2]), mut=[lambda x: x[0].ljust(x[1], x[2]), lambda x: x[0].rjust(x[1], x[2])],
         boundary=[["a", 3, "-"], ["", 2, "-"], ["abc", 2, "-"], ["a", 1, "-"]],
         gen=lambda r: [["".join(r.choice("ab") for _ in range(r.randint(0, 4))), r.randint(0, 6), "-"] for _ in range(32)], props=[]),
    dict(family="swapcase", entry="swapcase", prompt="Swap the case of every ASCII letter; leave others unchanged.",
         ref=lambda s: s.swapcase(), mut=[lambda s: s.lower(), lambda s: s.upper()],
         boundary=["", "a", "A", "aB1"], gen=lambda r: ["".join(r.choice("aAbB1") for _ in range(r.randint(0, 8))) for _ in range(32)], props=[]),
    dict(family="rot13", entry="rot13", prompt="Apply ROT13 to ASCII letters, preserving case; leave others unchanged.",
         ref=lambda s: _caesar([s, 13]), mut=[lambda s: _caesar([s, 12]), lambda s: s[::-1]],
         boundary=["", "abc", "ABC", "xyz!"], gen=lambda r: ["".join(r.choice("abcXYZ!") for _ in range(r.randint(0, 8))) for _ in range(32)], props=[]),
    dict(family="compress_spaces", entry="compress_spaces", prompt="Collapse runs of whitespace to a single space and strip leading/trailing spaces.",
         ref=lambda s: " ".join(s.split()), mut=[lambda s: s.replace(" ", ""), lambda s: s],
         boundary=["", " a ", "a  b", "  "], gen=lambda r: [" ".join("".join(r.choice("ab") for _ in range(r.randint(1, 3))) for _ in range(r.randint(0, 4))) + " " for _ in range(32)], props=[]),
    dict(family="extract_digits", entry="extract_digits", prompt="Return only the digit characters of the string, in order.",
         ref=lambda s: "".join(c for c in s if c.isdigit()), mut=[lambda s: "".join(c for c in s if not c.isdigit()), lambda s: "".join(c for c in s if c.isdigit())[::-1]],
         boundary=["", "a1b2", "12", "ab"], gen=lambda r: ["".join(r.choice("a1b2") for _ in range(r.randint(0, 8))) for _ in range(32)], props=[]),
    dict(family="int_to_binary", entry="to_binary", prompt="Return the binary representation of n>=0 without a prefix (0 gives '0').",
         ref=lambda n: bin(n)[2:], mut=[lambda n: bin(n), lambda n: oct(n)[2:]],
         boundary=[0, 1, 5, 8], gen=lambda r: [r.randint(0, 255) for _ in range(32)], props=[]),
    dict(family="binary_to_int", entry="from_binary", prompt="Parse a binary string (no prefix) to an integer.",
         ref=lambda s: int(s, 2), mut=[lambda s: int(s), lambda s: int(s, 16) if set(s) <= set("0123456789abcdef") else 0],
         boundary=["0", "1", "101", "1111"], gen=lambda r: [bin(r.randint(0, 255))[2:] for _ in range(32)], props=[]),
]

_ROMAN = [(1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"),
          (50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")]


def _roman(n):
    out = []
    for v, s in _ROMAN:
        while n >= v:
            out.append(s)
            n -= v
    return "".join(out)


def _from_roman(s):
    vals = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100, "D": 500, "M": 1000}
    total = 0
    for i, c in enumerate(s):
        if i + 1 < len(s) and vals[c] < vals[s[i + 1]]:
            total -= vals[c]
        else:
            total += vals[c]
    return total


def _roman_additive(n):
    out = []
    for v, s in [(1000, "M"), (500, "D"), (100, "C"), (50, "L"), (10, "X"), (5, "V"), (1, "I")]:
        while n >= v:
            out.append(s)
            n -= v
    return "".join(out)


def _round_half_up(v):
    import math
    return int(math.copysign(math.floor(abs(v) + 0.5), v))


FAMILIES += [
    dict(family="int_to_roman", entry="to_roman", prompt="Convert an integer 1..3999 to standard subtractive Roman numerals.",
         ref=_roman, mut=[_roman_additive, lambda n: _roman(n + 1)],
         boundary=[1, 4, 9, 1994], gen=lambda r: [r.randint(1, 3999) for _ in range(32)], props=[]),
    dict(family="roman_to_int", entry="from_roman", prompt="Parse a standard Roman numeral string to an integer.",
         ref=_from_roman, mut=[lambda s: sum({"I": 1, "V": 5, "X": 10, "L": 50, "C": 100, "D": 500, "M": 1000}[c] for c in s), lambda s: _from_roman(s[::-1])],
         boundary=["I", "IV", "IX", "MCMXCIV"], gen=lambda r: [_roman(r.randint(1, 3999)) for _ in range(32)], props=[]),
    dict(family="is_power_two", entry="is_power_two", prompt="Return True iff n is a positive power of two.",
         ref=lambda n: n > 0 and (n & (n - 1)) == 0, mut=[lambda n: n % 2 == 0, lambda n: n >= 0],
         boundary=[0, 1, 2, 6], gen=lambda r: [r.randint(0, 64) for _ in range(32)], props=[]),
    dict(family="next_power_two", entry="next_power_two", prompt="Return the smallest power of two >= n (n>=1).",
         ref=lambda n: 1 if n <= 1 else 1 << (n - 1).bit_length(), mut=[lambda n: n, lambda n: 2 * n],
         boundary=[1, 2, 3, 5], gen=lambda r: [r.randint(1, 100) for _ in range(32)], props=[]),
    dict(family="factorial", entry="factorial", prompt="Return n! for n>=0 (0! = 1).",
         ref=lambda n: __import__("math").factorial(n), mut=[lambda n: __import__("math").factorial(n + 1), lambda n: _fib(n)],
         boundary=[0, 1, 5, 7], gen=lambda r: [r.randint(0, 10) for _ in range(32)], props=[]),
    dict(family="triangular", entry="triangular", prompt="Return the n-th triangular number n*(n+1)/2 for n>=0.",
         ref=lambda n: n * (n + 1) // 2, mut=[lambda n: n * n, lambda n: n * (n - 1) // 2],
         boundary=[0, 1, 3, 6], gen=lambda r: [r.randint(0, 40) for _ in range(32)], props=[]),
    dict(family="sum_squares", entry="sum_squares", prompt="Return the sum of i*i for i from 1 to n (0 gives 0).",
         ref=lambda n: sum(i * i for i in range(1, n + 1)), mut=[lambda n: sum(range(1, n + 1)), lambda n: sum(range(1, n + 1)) ** 2],
         boundary=[0, 1, 3, 5], gen=lambda r: [r.randint(0, 20) for _ in range(32)], props=[]),
    dict(family="count_bits", entry="popcount", prompt="Return the number of 1 bits in n>=0.",
         ref=lambda n: bin(n).count("1"), mut=[lambda n: n.bit_length(), lambda n: n.bit_length() - bin(n).count("1")],
         boundary=[0, 1, 7, 8], gen=lambda r: [r.randint(0, 255) for _ in range(32)], props=[]),
    dict(family="reverse_bits", entry="reverse_bits", prompt="Reverse the bits of n within a fixed width w (zero-padded).",
         ref=lambda x: int(bin(x[0])[2:].zfill(x[1])[::-1], 2), mut=[lambda x: x[0], lambda x: int(bin(x[0])[2:][::-1], 2)],
         boundary=[[0, 4], [1, 4], [5, 4], [8, 4]], gen=lambda r: [[r.randint(0, 15), 4] for _ in range(32)], props=[]),
    dict(family="gray_code", entry="gray", prompt="Return the Gray code of n>=0 (n xor n>>1).",
         ref=lambda n: n ^ (n >> 1), mut=[lambda n: n, lambda n: n >> 1],
         boundary=[0, 1, 3, 6], gen=lambda r: [r.randint(0, 64) for _ in range(32)], props=[]),
    dict(family="hamming", entry="hamming", prompt="Return the Hamming distance (differing bit count) of two non-negative ints.",
         ref=lambda x: bin(x[0] ^ x[1]).count("1"), mut=[lambda x: abs(x[0] - x[1]), lambda x: (x[0] ^ x[1]).bit_length()],
         boundary=[[0, 0], [1, 2], [7, 8], [5, 5]], gen=lambda r: [[r.randint(0, 31), r.randint(0, 31)] for _ in range(32)], props=[]),
    dict(family="is_leap", entry="is_leap", prompt="Return True iff the year is a Gregorian leap year.",
         ref=lambda y: (y % 4 == 0 and y % 100 != 0) or y % 400 == 0, mut=[lambda y: y % 4 == 0, lambda y: y % 100 != 0],
         boundary=[1900, 2000, 2024, 2023], gen=lambda r: [r.randint(1800, 2100) for _ in range(32)], props=[]),
    dict(family="days_in_month", entry="days_in_month", prompt="Return the number of days in month m (1-12) of the given year.",
         ref=lambda x: [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][x[0] - 1] + (1 if x[0] == 2 and ((x[1] % 4 == 0 and x[1] % 100 != 0) or x[1] % 400 == 0) else 0),
         mut=[lambda x: 29 if x[0] == 2 else [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][x[0] - 1], lambda x: 30],
         boundary=[[2, 2023], [2, 2024], [1, 2023], [4, 2023]], gen=lambda r: [[r.randint(1, 12), r.randint(1900, 2100)] for _ in range(32)], props=[]),
    dict(family="dow_offset", entry="dow_offset", prompt="Return (day + offset) mod 7 for day 0-6 and offset>=0.",
         ref=lambda x: (x[0] + x[1]) % 7, mut=[lambda x: (x[0] + x[1]) % 6, lambda x: x[0] + x[1]],
         boundary=[[0, 0], [6, 2], [3, 7], [5, 1]], gen=lambda r: [[r.randint(0, 6), r.randint(0, 20)] for _ in range(32)], props=[]),
    dict(family="c_to_f", entry="c_to_f", prompt="Convert Celsius to Fahrenheit (c*9/5+32).",
         ref=lambda c: c * 9 / 5 + 32, mut=[lambda c: c * 5 / 9 + 32, lambda c: c + 32],
         boundary=[0, 100, -40, 37], gen=lambda r: [r.randint(-50, 150) for _ in range(32)], props=[]),
    dict(family="f_to_c", entry="f_to_c", prompt="Convert Fahrenheit to Celsius ((f-32)*5/9).",
         ref=lambda f: (f - 32) * 5 / 9, mut=[lambda f: (f + 32) * 5 / 9, lambda f: (f - 32) * 9 / 5],
         boundary=[32, 212, -40, 98.6], gen=lambda r: [r.randint(-50, 250) for _ in range(32)], props=[]),
    dict(family="km_to_miles", entry="km_to_miles", prompt="Convert kilometers to miles rounded to 2 decimals (1 km = 0.621371 mi).",
         ref=lambda k: round(k * 0.621371, 2), mut=[lambda k: round(k * 1.609344, 2), lambda k: round(k / 0.621371, 2)],
         boundary=[0, 1, 10, 42.195], gen=lambda r: [r.randint(0, 500) for _ in range(32)], props=[]),
    dict(family="round_half_up", entry="round_half_up", prompt="Round to the nearest integer with halves away from zero.",
         ref=_round_half_up, mut=[lambda v: round(v), lambda v: __import__("math").floor(v)],
         boundary=[0.5, 1.5, -0.5, 2.4], gen=lambda r: [r.randint(-20, 20) / 2 for _ in range(32)], props=[]),
]


SIG = {
    "zip_add": "a list of two equal-length lists; unpack as a, b = x",
    "dot_product": "a list of two equal-length lists; unpack as a, b = x",
    "interleave": "a list of two lists; unpack as a, b = x",
    "anagram": "a list of two strings; unpack as a, b = x",
    "caesar": "a list of a string and an integer shift; unpack as s, k = x",
    "rotate_left": "a list of a list and an integer; unpack as lst, k = x",
    "chunk": "a list of a list and a positive integer; unpack as lst, n = x",
    "take_while_less": "a list of a list and a threshold; unpack as lst, t = x",
    "window_sum": "a list of a list and a positive window size; unpack as lst, k = x",
    "moving_average": "a list of a list and a positive window size; unpack as lst, k = x",
    "pad_left": "a list of a list, target length and pad value; unpack as lst, n, v = x",
    "repeat_list": "a list of a list and a non-negative count; unpack as lst, n = x",
    "cycle_take": "a list of a list and a count; unpack as lst, n = x",
    "insert_at": "a list of a list, index and value; unpack as lst, i, v = x",
    "swap_positions": "a list of a list and two indices; unpack as lst, i, j = x",
    "split_at": "a list of a list and an index; unpack as lst, i = x",
    "zip_longest_fill": "a list of two lists and a fill value; unpack as a, b, f = x",
    "dict_filter_gt": "a list of a dict and a threshold; unpack as d, t = x",
    "dict_from_lists": "a list of two equal-length lists (keys, values); unpack as keys, values = x",
    "merge_sum": "a list of two int-valued dicts; unpack as a, b = x",
    "is_subset": "a list of two lists; unpack as a, b = x",
    "set_union": "a list of two lists; unpack as a, b = x",
    "set_intersection": "a list of two lists; unpack as a, b = x",
    "set_difference": "a list of two lists; unpack as a, b = x",
    "set_symdiff": "a list of two lists; unpack as a, b = x",
    "count_sub": "a list of two strings; unpack as s, sub = x",
    "strip_chars": "a list of two strings; unpack as s, chars = x",
    "split_join": "a list of three strings; unpack as s, a, b = x",
    "pad_center": "a list of a string, width and pad character; unpack as s, w, p = x",
    "bsearch": "a list of a sorted list and a target; unpack as arr, t = x",
    "days_in_month": "a list of month number and year; unpack as m, year = x",
    "dow_offset": "a list of two integers; unpack as day, offset = x",
    "hamming": "a list of two non-negative integers; unpack as a, b = x",
    "reverse_bits": "a list of an integer and a bit width; unpack as n, w = x",
    "clamp": "a list of a list and two bounds; unpack as lst, lo, hi = x",
}
DEFAULT_SIG = "the input value described in the specification (a list, string, integer or dict); use x directly"


def build_task(fam, seed=41090):
    r = random.Random(seed)
    inputs = list(fam["boundary"]) + fam["gen"](r)
    checks = [dict(check_id=f"c{i:03d}", input=x, expected=fam["ref"](x)) for i, x in enumerate(inputs)]
    return dict(id=f"vajra/011/{fam['family']}", family=fam["family"], prompt=fam["prompt"],
                entry=fam["entry"], signature=SIG.get(fam["family"], DEFAULT_SIG),
                anchors=[], checks=checks,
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
        tasks.append({k: t[k] for k in ("id", "family", "prompt", "entry", "signature", "anchors")})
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
