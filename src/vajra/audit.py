"""Read-only verification of the 30 December Exp 09 snapshot. Python 3.10+."""
import argparse
import ast
from collections import Counter
import json
from math import prod
from pathlib import Path
import re
import zipfile

from protocol import ADAPTER, BASE, CFG, HERE, IDS, digest, fingerprint, mbid, need, paired, read, rows

ROOT = HERE.parents[1]
SNAPSHOT = ROOT / "reports/009/audit09.json"


def verify_data(data, successful):
    expected = {x["task_id"]: x for x in successful}
    ids = {x["task_id"] for x in data}
    need(len(data) == len(ids) and ids == set(expected), "Training IDs differ from passing C tasks")
    counts = Counter()
    pairs = []
    for x in data:
        k = x["task_id"]
        s = expected[k]
        need(x["is_rescue"] is (not s["pass_a"]), f"Wrong rescue flag {k}")
        need(x["entry_point"] == s["entry_point"], f"Entry point mismatch {k}")
        for field in ("prompt", "chosen_code"):
            need(isinstance(x[field], str) and x[field].strip(), f"Empty {field} in {k}")
        tree = ast.parse(x["chosen_code"])
        need(any(isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
                 and n.name == s["entry_point"] for n in tree.body), f"Missing definition {k}")
        neg = x.get("rejected_code")
        need(neg is None or isinstance(neg, str), f"Invalid rejected field {k}")
        if neg is None:
            counts["null"] += 1
        elif not neg.strip():
            counts["blank"] += 1
        elif neg.strip() == x["chosen_code"].strip():
            counts["identical"] += 1
        else:
            counts["distinct_nonempty"] += 1
            pairs.append(k)
    return dict(n=len(data), rescues=sum(x["is_rescue"] for x in data), rejected=dict(counts),
                potential_pair_ids=sorted(pairs), canonical_sha256=fingerprint(data))


def check_archive(path):
    need(digest(path) == ADAPTER, "Different adapter archive. Preserve both and investigate.")
    with zipfile.ZipFile(path) as z:
        need(z.testzip() is None, "Bad adapter CRC")
        cfg = json.loads(z.read("adapter_config.json"))
        need((cfg["base_model_name_or_path"], cfg["r"], cfg["lora_alpha"]) == (BASE, 16, 32),
             "Unexpected adapter config")
        with z.open("adapter_model.safetensors") as f:
            size = int.from_bytes(f.read(8), "little")
            need(0 < size < 10**7, "Unexpected tensor header size")
            hdr = json.loads(f.read(size))
        hdr.pop("__metadata__", None)
        need(all(v["dtype"] == "F32" for v in hdr.values())
             and sum(prod(v["shape"]) for v in hdr.values()) == CFG["adapter_parameters"],
             "Adapter tensor layout changed")
        return dict(archive_sha256=ADAPTER, crc_ok=True, tensors=len(hdr),
                    base_revision=cfg.get("revision"))


def inspect(root=ROOT, trajectory_path=None):
    evidence = root / "experiments/009/evidence"
    out = evidence / "mi300x"
    hist = read(evidence / "stage1/stage1_humaneval_plus_report.json")
    r = hist["results"]
    ab = paired(r, "pass_a", "pass_b")
    bc = paired(r, "pass_b", "pass_c")
    ac = paired(r, "pass_a", "pass_c")
    expected = {f"HumanEval/{i}" for i in range(hist["n_tasks_target"])}
    actual = {x["task_id"] for x in r}
    need(actual <= expected and len(r) == hist["n_tasks_completed"], "Stage 1 task coverage")
    s = hist["scores"]
    need([ab["base"], ab["other"], ac["other"], len(ac["rescued"]), len(ac["regressed"])] ==
         [s[k] for k in ("arm_a_base_greedy", "arm_b_vajra_verify_k", "arm_c_vajra_repair",
                         "rescued_c_over_a", "broken_c_vs_a")], "Stage 1 totals differ")
    no = [x for x in r if x["anchor_tests"] == 0]
    anchors = [x for x in r if x["anchor_tests"] > 0]
    strat = paired(no, "pass_a", "pass_b")
    tpath = trajectory_path or root / "datasets/009/stage1_verified_trajectories.jsonl"
    t = verify_data(rows(tpath), [x for x in r if x["pass_c"]])
    t["file_sha256"] = digest(tpath)
    rep = read(out / "mi300x_exp09_report.json")
    tr = rep["stage2_training"]
    need((tr["unique_trajectories"], tr["rescued_trajectories"]) == (t["n"], t["rescues"]),
         "Training pool changed")
    ev = rep["results"]
    p = paired(ev, "pass_base", "pass_lora", mbid)
    key = rep["stage3_mbpp_holdout"]
    for name, value in dict(n_tasks=p["n"], base_pass=p["base"], lora_pass=p["other"],
                            delta_pp=p["delta_pp"], regressed_by_lora=len(p["regressed"]),
                            rescued_by_lora=len(p["rescued"])).items():
        need(key[name] == value, f"Exp 09 mismatch in {name}")
    need(key["promote_adapter"] is False and p["n"] == 40 and rep["base_model"] == BASE,
         "Unexpected Exp 09 report")
    diag = read(out / "diag_exp09_regressions.json")
    need(sorted(map(mbid, diag)) == p["regressed"] and all(
        x["base_ok"] is True and x["lora_ok"] is False and "AssertionError" in x["lora_stderr"]
        for x in diag.values()), "Diagnostics differ from the report")
    log = (out / "exp09_run.log").read_text(encoding="utf-8-sig")
    logs = re.findall(r"\[MBPP\+ \d+/\d+\] task_(\d+) \| Base:([01]) LoRA:([01])", log)
    need([(int(i), int(a), int(b)) for i,a,b in logs] ==
         [(mbid(x["task_id"]), int(x["pass_base"]), int(x["pass_lora"])) for x in ev],
         "Log pairs differ from report")
    samples = [int(x) for x in re.findall(r"Epoch \d+/\d+ .*?samples=(\d+)", log)]
    need(samples == [t["n"] + 2*t["rescues"]] * tr["epochs"], "Epoch samples differ")
    need(sorted(mbid(x["task_id"]) for x in ev) == IDS, "Development ID drift")
    need((t["file_sha256"], t["canonical_sha256"]) ==
         (CFG["training_file_sha256"], CFG["training_rows_sha256"]), "Training snapshot drift")
    return dict(stage1=dict(a_vs_b=ab, b_vs_c=bc,
                repair_tasks=[x["task_id"] for x in r if x["repair_rounds_used"]],
                missing=sorted(expected - actual), zero_anchor_a_vs_b=strat,
                anchored_a_vs_b=paired(anchors, "pass_a", "pass_b"),
                fallback_to_a_if_zero_anchors=strat["base"]+sum(x["pass_b"] for x in anchors)),
                trajectories=t, adapter=check_archive(root / "checkpoints/009/rejected/vajra_lora_rft_exp09.zip"),
                exp09=dict(protocol="test_list, first example visible", dev_ids=sorted(
                    mbid(x["task_id"]) for x in ev), paired=p, promoted=False,
                    scheduled_steps=(sum(samples)+3)//4, optimizer_steps=sum((n+3)//4 for n in samples)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--trajectories", type=Path)
    args = parser.parse_args()
    result = inspect(args.root, args.trajectories)
    print(json.dumps(result, indent=2))
    old = read(SNAPSHOT)
    if result != old:
        diff = [k for k in result if result[k] != old.get(k)]
        raise SystemExit(f"Snapshot differs in {diff}. Investigate and keep the newer local files.")
    print("Exp 09 snapshot verified. Development only. No GPU used.")
