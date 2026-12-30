"""Portable public contract shared by the generator and the isolated evaluator."""
import ast
from hashlib import sha256
import json
import keyword
from math import comb
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
CONFIG_PATH = HERE / "exp10.json"
if not CONFIG_PATH.exists():
    CONFIG_PATH = HERE.parents[1] / "configs/exp10.json"


def need(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    with path.open("rb") as f:
        h = sha256()
        for block in iter(lambda: f.read(1024**2), b""):
            h.update(block)
    return h.hexdigest()


def fingerprint(data):
    payload = json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return sha256(payload.encode()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def save_new(path, data):
    payload = json.dumps(data, indent=2, sort_keys=True, allow_nan=False) + "\n"
    with path.open("x", encoding="utf-8", newline="\n") as f:
        f.write(payload)


def rows(path):
    return [json.loads(s) for s in path.read_text(encoding="utf-8-sig").splitlines() if s.strip()]


CFG = read(CONFIG_PATH)
BASE = CFG["base"]
ADAPTER = CFG["adapter09_sha256"]
IDS = CFG["dev_ids"]
SCHEMA = CFG["schema"]
need(len(IDS) == 40 and sorted(set(IDS)) == IDS and all(type(i) is int for i in IDS),
     "Invalid development cohort")


def mbid(x):
    if type(x) == int and x >= 0:
        return x
    if isinstance(x, str):
        m = re.fullmatch(r"(?:mbpp/|task_)?([0-9]+)", x.strip(), re.I)
        if m:
            return int(m[1])
    raise ValueError(f"Not an MBPP id: {x!r}")


def paired(items, first, second, normalize=str):
    need(items, "No task pairs")
    ids, gains, losses = set(), [], []
    base = other = 0
    for row in items:
        tid = normalize(row["task_id"])
        need(tid not in ids, f"Duplicate task {tid}")
        ids.add(tid)
        a, b = row[first], row[second]
        need(type(a) is bool and type(b) is bool, f"Missing or invalid verdict {tid}")
        base += a
        other += b
        if a != b:
            (gains if b else losses).append(tid)
    return dict(n=len(ids), base=base, other=other, rescued=sorted(gains),
                regressed=sorted(losses), delta_pp=round(100*(other-base)/len(ids), 2),
                strict_win=other > base)


def exact_p(summary):
    """Two-sided exact McNemar test; descriptive on reused development tasks."""
    a, b = len(summary["rescued"]), len(summary["regressed"])
    return min(1.0, 2 * sum(comb(a+b, i) for i in range(min(a, b)+1)) / 2**(a+b))


def statement(public_prompt):
    """Only public prose. Strip examples; reject code, answers and chat delimiters."""
    s = public_prompt.strip()
    try:
        tree = ast.parse(s)
        s = ast.get_docstring(tree) or next(
            (ast.get_docstring(n) for n in tree.body if isinstance(n, ast.FunctionDef)
             and ast.get_docstring(n)), s)
    except SyntaxError:
        pass
    s = re.split(r"(?i)\bassert\b|>>>|\b(?:for example|examples?|sample (?:input|output))\b\s*[:,]?", s, 1)[0]
    s = s.strip().strip("'\"").strip()
    need(s and not re.search(r"(?im)^\s*(?:from \w+ import |import \w+|def \w+|class \w+|@|#|"
                             r"(?:input|output)\s*:|\w+\s*=(?!=))|==|>>>|```|<\||</?think>|"
                             r"\b(?:test_list|canonical_solution|plus_input|base_input)\b", s),
         "Unexpected public prompt. Review the parser.")
    return s


def check_manifest(m):
    need(set(m) == {"schema", "dataset_hash", "evalplus", "prompts"} and m["schema"] == SCHEMA,
         "Unknown manifest")
    need(m["dataset_hash"] and m["evalplus"], "Missing EvalPlus metadata")
    need([x["task_id"] for x in m["prompts"]] == IDS, "Expected the exact 40 development IDs")
    for x in m["prompts"]:
        need(set(x) == {"task_id", "entry_point", "prompt"}, "Unexpected task fields")
        need(type(x["task_id"]) is int and x["entry_point"].isidentifier()
             and not keyword.iskeyword(x["entry_point"]), "Invalid public metadata")
        need(statement(x["prompt"]) == x["prompt"], f"Review prompt {x['task_id']}")
    return m


def extract(raw):
    s = re.sub(r"<think>.*?</think>", "", raw, flags=re.S).strip()
    if "<think>" in s:
        s = s.split("<think>")[0].strip()
    blocks = re.findall(r"```(?:python|py)?\s*\n(.*?)```", s, re.I | re.S)
    return (blocks[-1] if blocks else s).strip()


def check_controls(m, receipt):
    """Require evidence bound to the reviewed protocol, not just a user-supplied digest."""
    check_manifest(m)
    need(set(receipt) == {"manifest", "config", "protocol", "generator", "packages", "evaluator",
                          "data_sha256", "release_sha256", "image", "reference_pass", "empty_fail"},
         "Unexpected receipt fields")
    need(re.fullmatch(r"sha256:[a-f0-9]{64}", receipt["image"]), "Missing immutable worker image")
    need(m["evalplus"] == CFG["evalplus"] and re.fullmatch(r"[0-9a-f]{32}", m["dataset_hash"]),
         "Wrong evaluation package or dataset identifier")
    need(receipt["manifest"] == fingerprint(m) and receipt["config"] == fingerprint(CFG)
         and receipt["protocol"] == digest(HERE/"protocol.py")
         and receipt["generator"] == digest(HERE/"run10.py"), "Controls differ from generation contract")
    need(receipt["reference_pass"] == IDS and receipt["empty_fail"] == IDS,
         "Incomplete positive or negative controls")
    for key in ("packages", "evaluator", "data_sha256", "release_sha256"):
        need(re.fullmatch(r"[a-f0-9]{64}", receipt[key]), f"Missing fingerprint: {key}")
