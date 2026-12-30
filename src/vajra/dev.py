"""Exp 10 development manifest and isolated EvalPlus subset scoring. Never promotes."""
import argparse
from contextlib import contextmanager
import gzip
import importlib.metadata
import json
import math
import multiprocessing as mp
import os
from pathlib import Path
import re
from protocol import (ADAPTER, BASE, CFG, HERE, IDS, SCHEMA, check_controls, check_manifest,
                      digest, exact_p, extract, fingerprint, mbid, need, paired, read, rows,
                      save_new, statement)
from run10 import CONFIG, SYSTEM, check_replay, prompt, runtime


def fetch_subset():
    """Networked image build only. Download into tmpfs, never into a runtime layer."""
    from urllib.request import urlretrieve
    release = CFG["mbpp_release"]
    url = f"https://github.com/evalplus/mbppplus_release/releases/download/{release}/MbppPlus.jsonl.gz"
    source = Path("/tmp/MbppPlus.jsonl.gz")
    urlretrieve(url, source)
    subset(source, Path(os.environ["MBPP_OVERRIDE_PATH"]))
    with (HERE/"release.sha256").open("x", encoding="ascii") as f:
        f.write(digest(source) + "\n")


def subset(source, target):
    """Builder only. Never store other tasks in the evaluator image."""
    lines = {}
    with gzip.open(source, "rb") as f:
        for line in f:
            key = mbid(json.loads(line)["task_id"])
            if key in IDS:
                need(key not in lines, "Duplicate development ID")
                lines[key] = line.rstrip(b"\r\n") + b"\n"
    need(sorted(lines) == IDS, "Release lacks development IDs")
    with target.open("xb") as f:
        for i in IDS:
            f.write(lines[i])


def select(problems):
    subset = {}
    for tid, task in problems.items():
        i = mbid(tid)
        if i in IDS:
            need(i not in subset and task["task_id"] == tid, f"Ambiguous MBPP task {i}")
            subset[i] = task
    need(sorted(subset) == IDS, f"Missing Exp 09 IDs {set(IDS) - set(subset)}. Check dataset version.")
    return [subset[i] for i in IDS]


def manifest(tasks, dataset_hash, version):
    prompts = [dict(task_id=mbid(x["task_id"]), entry_point=x["entry_point"],
                    prompt=statement(x["prompt"])) for x in tasks]
    return dict(schema=SCHEMA, dataset_hash=dataset_hash, evalplus=version, prompts=prompts)


def data():
    from evalplus.data import get_mbpp_plus, get_mbpp_plus_hash
    version = importlib.metadata.version("evalplus")
    need(version == CFG["evalplus"], "Unexpected EvalPlus version")
    problems = get_mbpp_plus()
    need(len(problems) == len(IDS), "Evaluator must contain only the development cohort")
    tasks = select(problems)
    need(all(t["base_input"] and t["plus_input"] for t in tasks), "Empty test suite")
    m = manifest(tasks, get_mbpp_plus_hash(), version)
    return tasks, check_manifest(m)


def isolated():
    # Sanity checks only. The job launcher must supply the security boundary.
    net = Path("/sys/class/net")
    need(os.name == "posix" and os.geteuid() == 10001 and net.is_dir()
         and {p.name for p in net.iterdir()} == {"lo"}
         and os.statvfs("/").f_flag & os.ST_RDONLY
         and os.environ.get("VAJRA_DISPOSABLE") == "1",
         "Use a disposable, offline, non-root Linux worker. See README.")
    status = Path("/proc/self/status").read_text()
    need(re.search(r"(?m)^NoNewPrivs:\s+1$", status) and re.search(r"(?m)^CapEff:\s+0+$", status),
         "Require no-new-privileges and dropped capabilities")


def oracle(tasks, m):
    isolated()
    from evalplus.evaluate import get_groundtruth
    from evalplus.eval._special_oracle import MBPP_OUTPUT_NOT_NONE_TASKS
    import evalplus.evaluate as evaluator
    from tempfile import TemporaryDirectory
    # Never read a pickle from an existing ground-truth cache.
    old = evaluator.CACHE_DIR
    try:
        with TemporaryDirectory() as tmp:
            evaluator.CACHE_DIR = tmp
            index = {t["task_id"]:t for t in tasks}
            return get_groundtruth(index, fingerprint(m), MBPP_OUTPUT_NOT_NONE_TASKS)
    finally:
        evaluator.CACHE_DIR = old


@contextmanager
def input_timeouts(utils):
    # EvalPlus 0.3.1 turns an inner SIGALRM exception into FAIL. Observe it in
    # the forked checker without changing its timer, exception or grading logic.
    need(mp.get_start_method() == "fork", "Timeout observation requires the pinned Linux fork worker")
    fired = mp.RawValue("b", 0)
    original = utils.TimeoutException

    class ObservedTimeout(original):
        def __init__(self, *args):
            fired.value = 1
            super().__init__(*args)

    utils.TimeoutException = ObservedTimeout
    try:
        yield fired
    finally:
        utils.TimeoutException = original


def verdict(task, text, gt):
    isolated()
    from evalplus.evaluate import check_correctness
    from evalplus.eval import PASS, utils
    with input_timeouts(utils) as fired:
        result = check_correctness(dataset="mbpp", completion_id=0, problem=task,
                                   solution=text, expected_output=gt[task["task_id"]],
                                   base_only=False, fast_check=True)
    a, b = result["base"][0], result["plus"][0]
    need(a in ("pass","fail","timeout") and b in ("pass","fail","timeout"),
         "Incomplete verdict. Check the evaluator version and worker logs.")
    return {"original":a, "extended":b, "input_timeout":bool(fired.value),
            "passed":a == b == PASS and not fired.value}


def controls(tasks, gt, judge=verdict):
    passed, rejected = [], []
    for t in tasks:
        i = mbid(t["task_id"])
        ref = t["prompt"] + t["canonical_solution"]
        need(judge(t, ref, gt)["passed"], f"Reference failed for {i}")
        passed.append(i)
        empty = judge(t, "", gt)
        need(empty["original"] == empty["extended"] == "fail" and not empty["passed"]
             and not empty["input_timeout"],
             f"Invalid empty control for {i}")
        rejected.append(i)
    need(passed == rejected == IDS, "Incomplete controls")
    return dict(reference_pass=passed, empty_fail=rejected)


def validate_pairs(pairs, m):
    need(len(pairs) == len(IDS) and [r["task_id"] for r in pairs] == IDS,
         "Incomplete, reordered or duplicate pairs")
    tag = fingerprint(m)
    for row in pairs:
        need(row["manifest"] == tag and type(row["task_id"]) is int, "Wrong manifest")
        for arm in ("base","adapter"):
            need(isinstance(row[arm]["solution"], str), "Missing model output")


def provenance(m):
    return dict(manifest=fingerprint(m), config=fingerprint(CFG), protocol=digest(HERE/"protocol.py"),
                packages=digest(HERE/"packages.txt"), evaluator=digest(HERE/"dev.py"),
                data_sha256=digest(Path(os.environ["MBPP_OVERRIDE_PATH"])),
                release_sha256=(HERE/"release.sha256").read_text().strip(),
                image=os.environ["VAJRA_IMAGE_ID"],
                generator=digest(HERE/"run10.py"))


def positive(x):
    return type(x) in (int, float) and math.isfinite(x) and x > 0


def load_run(path, m, expected):
    end = read(path/"complete.json")
    info = read(path/"run.json")
    pair_file = path/"pairs.jsonl"
    need(end["manifest"] == info["manifest"] == fingerprint(m)
         and end["pairs_sha256"] == digest(pair_file)
         and end["run_sha256"] == digest(path/"run.json"), "Run incomplete or mismatched")
    need(positive(end.get("elapsed_s")) and type(end.get("peak_allocated_bytes")) is int
         and type(end.get("peak_reserved_bytes")) is int
         and end["peak_reserved_bytes"] >= end["peak_allocated_bytes"] > 0, "Invalid run cost")
    need(positive(info.get("vram_gib")) and re.fullmatch("[a-f0-9]{64}",info.get("template_sha256",""))
         and all(isinstance(info.get(k),str) and info[k].strip() for k in ("gpu","torch","hip","model_class"))
         and isinstance(info.get("packages"), dict)
         and all(isinstance(info["packages"].get(k),str) and info["packages"][k].strip()
                 for k in ("peft","transformers","accelerate","huggingface_hub","tokenizers")),
         "Incomplete runtime metadata")
    need(info["base"] == BASE and info["revision"] == CFG["revision"]
         and info["precision"] == "bf16" and info["seed"] == CFG["seed"]
         and info["max_new_tokens"] == CFG["max_new_tokens"] and info["mode"] in ("replay", "train"),
         "Wrong run protocol")
    check_controls(m, info["controls"])
    need(all(info["controls"][k] == v for k, v in expected.items()), "Different evaluator build")
    need(info["scripts"] == {"run10.py":expected["generator"], "protocol.py":expected["protocol"]}
         and info["system"] == SYSTEM and info["decoding"] ==
         dict(do_sample=False, num_beams=1, enable_thinking=False), "Different generation contract")
    if info["mode"] == "replay":
        need(info["archive_sha256"] == ADAPTER, "Not the rejected adapter")
    else:
        check_replay(info["replay_receipt"], info["controls"])
        t = info["training"]
        need(re.fullmatch("[a-f0-9]{64}", info.get("adapter_sha256",""))
             and positive(t.get("seconds")) and type(t.get("peak_allocated_bytes")) is int
             and 0 < t["peak_allocated_bytes"] <= end["peak_allocated_bytes"]
             and type(t.get("mean_example_loss")) in (int,float) and math.isfinite(t["mean_example_loss"])
             and t["mean_example_loss"] >= 0, "Missing adapter hash or invalid training evidence")
        need(info["trajectories_sha256"] == CFG["training_file_sha256"]
             and t["lora"] == CONFIG and info["replay_receipt"]["runtime"] == runtime(info)
             and t["encoding_sha256"] == CFG["encoding_sha256"] and t["final_window"] == 2 and
             (t["epochs"],t["examples"],t["steps"],t["lr"],t["accum"],t["rescue_weight"]) ==
             (1,126,32,CFG["lr"],CFG["accum"],1), "Wrong training recipe")
    pairs = rows(pair_file)
    validate_pairs(pairs, m)
    for row, public in zip(pairs, m["prompts"], strict=True):
        need(row["prompt"] == prompt(public), "Generation prompt drift")
        for arm in ("base", "adapter"):
            a = row[arm]
            need(positive(a.get("seconds")) and isinstance(a["raw"], str) and extract(a["raw"]) == a["solution"]
                 and type(a["tokens"]) is int and 0 < a["tokens"] <= CFG["max_new_tokens"]
                 and a["hit_limit"] is (a["tokens"] == CFG["max_new_tokens"]),
                 "Timing, raw response, extraction or token count inconsistent")
    return end, info, pairs


def compute(tasks, m, pairs, gt, judge=verdict):
    validate_pairs(pairs, m)
    details = []
    for t, row in zip(tasks, pairs, strict=True):
        need(mbid(t["task_id"]) == row["task_id"], "Task and generation differ")
        a, b = [judge(t, row[arm]["solution"], gt) for arm in ("base","adapter")]
        details.append(dict(task_id=row["task_id"], pass_base=a["passed"], pass_adapter=b["passed"],
                            base=a, adapter=b))
    stats = paired(details, "pass_base", "pass_adapter", mbid)
    return dict(protocol=SCHEMA, manifest=fingerprint(m), summary=stats, results=details,
                exact_mcnemar_p=exact_p(stats),
                promote_adapter=False, reason="Previously seen development tasks")


def timeout_count(details):
    return sum(d[arm].get("input_timeout", False) or "timeout" in (d[arm]["original"], d[arm]["extended"])
               for d in details for arm in ("base", "adapter"))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("action", choices=["prepare","smoke","score"])
    ap.add_argument("--manifest", type=Path, default=Path("dev40.json"))
    ap.add_argument("--run", type=Path)
    ap.add_argument("--out", type=Path)
    args = ap.parse_args()
    if args.action == "prepare":
        need(os.environ.get("VAJRA_BUILD") == "1", "Prepare only on the CPU image builder")
        _, m = data()
        save_new(args.manifest, m)
        print("Review the 40 public prompts. Manifest digest", fingerprint(m))
        return
    isolated()
    tasks, m = data()
    need(read(args.manifest) == m, "Scorer version, dataset, or public prompts differ")
    need(args.out and not args.out.exists(), "Supply --out NEW_FILE")
    identity = provenance(m)
    if args.action == "smoke":
        receipt = {**identity, **controls(tasks, oracle(tasks, m))}
        check_controls(m, receipt)
        save_new(args.out, receipt)
        print("Reference and empty controls passed; not a model score", fingerprint(m))
        return
    need(args.run, "Supply --run DIRECTORY")
    end, info, pairs = load_run(args.run, m, identity)
    out = compute(tasks, m, pairs, oracle(tasks, m))
    timeouts = timeout_count(out["results"])
    out.update(provenance=end, image=identity["image"], mode=info["mode"], timeouts=timeouts,
                hit_limits={arm:sum(r[arm]["hit_limit"] for r in pairs) for arm in ("base","adapter")})
    base_outputs = fingerprint([r["base"]["raw"] for r in pairs])
    if info["mode"] == "replay" and not timeouts:
        # No per-task outcomes, labels or answers are returned to the training host.
        out["replay_receipt"] = dict(manifest=fingerprint(m), controls=fingerprint(info["controls"]),
                                     revision=info["revision"], generator=info["scripts"]["run10.py"],
                                     pairs_sha256=end["pairs_sha256"], scored_pairs=len(pairs),
                                     runtime=runtime(info), base_outputs=base_outputs)
    if info["mode"] == "train":
        out["base_matches_replay"] = base_outputs == info["replay_receipt"]["base_outputs"]
    save_new(args.out, out)
    print(out["summary"], "Development only")


if __name__ == "__main__":
    main()
