"""Recompute label, exposure and selector diagnostics. Never execute a trajectory."""
import argparse
import ast
from collections import defaultdict
from itertools import combinations
import json
from pathlib import Path
import re

from audit import ROOT, SNAPSHOT, verify_data
from protocol import IDS, check_manifest, digest, exact_p, fingerprint, need, read, rows, save_new

TRAIN = ROOT / "datasets/009/stage1_verified_trajectories.jsonl"
HISTORY = ROOT / "experiments/009/evidence/stage1/stage1_humaneval_plus_report.json"


def definition(row, key):
    tree = ast.parse(row[key])
    defs = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == row["entry_point"]]
    need(len(defs) == 1, f"Missing or ambiguous function: {row['task_id']} {key}")
    return defs[0]


def words(text):
    return re.findall(r"[a-z0-9]+", text.lower().split(">>>")[0])


def shingles(text):
    w = words(text)
    return set(zip(w, w[1:], w[2:])) or {tuple(w)}


def similarity(left, right):
    return len(left & right) / len(left | right)


def descriptions(data):
    return {row["task_id"]:ast.get_docstring(definition(row, "prompt")) or row["prompt"]
            for row in data}


def screen_public(data, manifest):
    """A triage list, never a certificate of no semantic overlap."""
    check_manifest(manifest)
    docs = descriptions(data)
    found = []
    for task in manifest["prompts"]:
        public = shingles(task["prompt"])
        for x in data:
            k = x["task_id"]
            score = similarity(public, shingles(docs[k]))
            same = x["entry_point"] == task["entry_point"]
            if same or score >= 0.5:
                found.append(dict(humaneval=k, mbpp=task["task_id"], same_entry=same,
                                  trigram_jaccard=round(score, 3)))
    return found


def quality(data):
    docs = descriptions(data)
    entries = defaultdict(list)
    pairs = []
    signatures = []
    for x in data:
        k = x["task_id"]
        entries[x["entry_point"]].append(k)
        for field in ("prompt", "chosen_code"):
            need(not re.search(r"<\||</?think>|```|\b(?:canonical_solution|test_list|plus_input|base_input)\b",
                               x[field], re.I), f"Suspicious marker in {field} of {k}")
        f, g = (definition(x, field) for field in ("prompt", "chosen_code"))
        if [a.arg for a in f.args.args] != [a.arg for a in g.args.args]:
            signatures.append(k)
        neg = x.get("rejected_code")
        if neg and neg.strip() and neg.strip() != x["chosen_code"].strip():
            try:
                different = ast.dump(ast.parse(neg)) != ast.dump(ast.parse(x["chosen_code"]))
                definition(x, "rejected_code")
                status = "different_ast" if different else "same_ast"
            except (SyntaxError, ValueError):
                status = "invalid_or_missing_entry"
            pairs.append(dict(task_id=k, status=status, failure_verified=False))
    grams = {k:shingles(v) for k,v in docs.items()}
    near = [[a,b,round(similarity(grams[a], grams[b]),3)] for a,b in combinations(grams,2)
            if similarity(grams[a], grams[b]) >= 0.5]
    return dict(unique={k:len({x[k] for x in data}) for k in ("task_id","prompt","chosen_code","entry_point")},
                shared_entry_points={k:v for k,v in entries.items() if len(v)>1},
                positional_name_mismatch=signatures, negative_screen=pairs,
                description_trigram_jaccard_ge_05=near)


def diagnose():
    snap, hist, data = read(SNAPSHOT), read(HISTORY), rows(TRAIN)
    results = hist["results"]
    verified = verify_data(data, [x for x in results if x["pass_c"]])
    need(dict(verified, file_sha256=digest(TRAIN)) == snap["trajectories"], "Snapshot mismatch")
    need(snap["exp09"]["dev_ids"] == IDS, "Unexpected cohort")
    zero = [x for x in results if not x["anchor_tests"] and x["pass_a"] != x["pass_b"]]
    seen = sorted(int(x["task_id"].split("/")[1]) for x in results)
    return dict(
        evidence=dict(history_sha256=digest(HISTORY), train_sha256=digest(TRAIN)),
        exposure=dict(humaneval_seen=seen, humaneval_quarantined_other=sorted(set(range(164))-set(seen)),
                      mbpp_dev=IDS, mbpp_public_examples=[2,3,4], blind_opened=False),
        selector=dict(zero_anchor_flips=zero, all_non_greedy=sum(x["best_b_idx"] != 0 for x in results),
                      repairs=[x for x in results if x["repair_rounds_used"]],
                      full_candidate_traces_available=False),
        descriptive_exact_mcnemar_p=dict(stage1=exact_p(snap["stage1"]["a_vs_b"]),
                                       exp09=exact_p(snap["exp09"]["paired"])),
        quality=quality(data))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--manifest", type=Path, help="Reviewed dev40 public manifest only")
    args = ap.parse_args()
    result = diagnose()
    if args.manifest:
        manifest = read(args.manifest)
        result["public_screen"] = dict(manifest=fingerprint(manifest),
                                       flags=screen_public(rows(TRAIN), manifest))
    if args.out:
        save_new(args.out, result)
    else:
        print(json.dumps(result, indent=2))
