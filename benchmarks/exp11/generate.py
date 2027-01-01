"""In-pod 011 batched generation (runs ONLY on the authorized MI300X pod).

Self-contained: reads tasks.json + exp011c.json (preferred) or exp011s.json next to it in
/workspace. Uses vLLM continuous batching, native thinking as an arm, equal per-candidate
budgets. Calibrates decode throughput first and aborts below the configured floor.

Two config shapes:
- exp011s-v1 (legacy): primary_seed + optional replication_seed, same 4 arms per bank.
- exp011c-v1 (coverage): explicit "banks" with per-bank seed/arms/role; arms may carry
  "strategies" (task-independent prompt prefixes, samples split evenly across them).
Banks are written to separate files and never pooled. No training, no benchmark data, no
teacher calls.
"""
import ast
import hashlib
import json
import re
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
_cfg_path = HERE / ("exp011c.json" if (HERE / "exp011c.json").exists() else "exp011s.json")
CFG = json.loads(_cfg_path.read_text(encoding="utf-8")) if _cfg_path.exists() else {}
TASKS = json.loads((HERE / "tasks.json").read_text(encoding="utf-8")) \
    if (HERE / "tasks.json").exists() else []
ARMS = ["G-nothink", "K8-nothink", "G-think", "K4-think"]


def extract(raw):
    s = re.sub(r"<think>.*?</think>", "", raw, flags=re.S).strip()
    if "<think>" in s:
        s = s.split("<think>")[0].strip()
    blocks = re.findall(r"```(?:python|py)?\s*\n(.*?)```", s, re.I | re.S)
    return (blocks[-1] if blocks else s).strip()


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def render(t, strategy=None, tpl=None, strategies=None):
    body = (tpl or CFG["render"]).format(prompt=t["prompt"], entry=t["entry"],
                                         signature=t["signature"])
    if strategy is not None:
        return (strategies if strategies is not None else CFG["strategies"])[strategy] + "\n\n" + body
    return body


def arm_requests(a):
    """Split an arm into (strategy_index_or_None, n) sub-requests."""
    strats = a.get("strategies")
    if not strats:
        return [(None, a["samples"])]
    n, rem = divmod(a["samples"], len(strats))
    if rem:
        raise ValueError("samples must divide evenly across strategies")
    return [(s, n) for s in strats]


def bank_file(tag):
    return HERE / ("candidates.jsonl" if tag == "a" else f"candidates_{tag}.jsonl")


def run_bank(llm, SamplingParams, tag, seed, deadline, tps_est, means, arms):
    rows, arm_stats, skipped = [], {}, []
    for arm in arms:
        a = CFG["arms"][arm]
        est = len(TASKS) * a["samples"] * means[a["thinking"]]
        if deadline is not None and time.time() + est / tps_est > deadline:
            skipped.append(arm)
            print(f"SKIP bank={tag} {arm} est_tokens={est:.0f} tps_est={tps_est:.0f} "
                  "would exceed lease", flush=True)
            continue
        ta = time.time()
        ntok = 0
        si0 = 0
        for strat, n in arm_requests(a):
            sp = SamplingParams(temperature=a["temperature"], max_tokens=a["max_tokens"], n=n,
                                top_p=a.get("top_p", 1.0), top_k=a.get("top_k", -1), seed=seed)
            chats = [[{"role": "user", "content": render(t, strat)}] for t in TASKS]
            outs = llm.chat(chats, sp, chat_template_kwargs={"enable_thinking": a["thinking"]},
                            use_tqdm=False)
            for t, o in zip(TASKS, outs):
                for k, cand in enumerate(o.outputs):
                    ntok += len(cand.token_ids)
                    rows.append(dict(task_id=t["id"], bank=tag, arm=arm, sample=si0 + k,
                                     strategy=strat, raw=cand.text, code=extract(cand.text),
                                     stop="eos" if cand.finish_reason == "stop" else cand.finish_reason,
                                     out_tokens=len(cand.token_ids)))
            si0 += n
        dt = time.time() - ta
        arm_stats[arm] = dict(seconds=round(dt, 1), tokens=ntok, tps=round(ntok / max(1e-6, dt), 1))
        means[a["thinking"]] = ntok / max(1, len(TASKS) * a["samples"])
        tps_est = arm_stats[arm]["tps"]
        print(f"ARM bank={tag} {arm} {arm_stats[arm]}", flush=True)
        if tps_est < CFG["calibration"]["decode_tokens_per_s_min"]:
            raise SystemExit(f"FAILED bank={tag} arm decode {tps_est:.1f} below floor")
    with bank_file(tag).open("w", encoding="utf-8", newline="\n") as f:
        for r in rows:
            f.write(json.dumps(r, sort_keys=True) + "\n")
    return rows, arm_stats, skipped, tps_est, means


def main():
    import torch
    import vllm
    from vllm import LLM, SamplingParams
    t0 = time.time()
    llm = LLM(model=CFG["base"], revision=CFG["base_revision"], dtype="bfloat16",
              max_model_len=8192, gpu_memory_utilization=0.90, trust_remote_code=True)
    deadline = None
    if (HERE / "deadline.json").exists():
        deadline = json.loads((HERE / "deadline.json").read_text(encoding="utf-8"))["deadline"]
    warm = [{"role": "user", "content": render(t)} for t in TASKS[:8]]
    llm.chat(warm, SamplingParams(temperature=0.0, max_tokens=64),
             chat_template_kwargs={"enable_thinking": False}, use_tqdm=False)
    probe = [{"role": "user", "content": render(t)} for t in TASKS]
    tw = time.time()
    wo = llm.chat(probe, SamplingParams(temperature=0.0, max_tokens=128, ignore_eos=True),
                  chat_template_kwargs={"enable_thinking": False}, use_tqdm=False)
    warm_tokens = sum(len(o.outputs[0].token_ids) for o in wo)
    warm_tps = warm_tokens / max(1e-6, time.time() - tw)
    print(f"CALIB warm_tokens={warm_tokens} warm_tps={warm_tps:.1f} (informational only)", flush=True)

    sm = llm.chat([[{"role": "user", "content": render(t)}] for t in TASKS[:3]],
                  SamplingParams(temperature=0.0, max_tokens=512),
                  chat_template_kwargs={"enable_thinking": False}, use_tqdm=False)
    okc = 0
    for t, o in zip(TASKS[:3], sm):
        try:
            tree = ast.parse(extract(o.outputs[0].text))
            okc += any(isinstance(n, ast.FunctionDef) and n.name == t["entry"]
                       for n in ast.walk(tree))
        except SyntaxError:
            pass
    print(f"SMOKE interface_ok={okc}/3", flush=True)
    if okc < 2:
        raise SystemExit("FAILED interface smoke; render contract rejected by model")

    if "banks" in CFG:
        bank_defs = [(tag, b["seed"], b["arms"], b.get("role", tag))
                     for tag, b in CFG["banks"].items()]
        schema, cschema = "run-011c-v1", "complete-011c-v1"
    else:
        bank_defs = [("a", CFG.get("primary_seed", 41090), ARMS, "primary")]
        if CFG.get("replication_seed") is not None:
            bank_defs.append(("b", CFG["replication_seed"], ARMS, "replication"))
        schema, cschema = "run-011s-v2", "complete-011s-v2"
    means = {False: 250.0, True: 1200.0}
    tps_est = warm_tps
    bank_rows, bank_stats, bank_skipped, seeds, roles = {}, {}, {}, {}, {}
    for tag, seed, arms, role in bank_defs:
        seeds[tag], roles[tag] = seed, role
        rows, stats, skipped, tps_est, means = run_bank(
            llm, SamplingParams, tag, seed, deadline, tps_est, means, arms)
        bank_rows[tag], bank_stats[tag], bank_skipped[tag] = rows, stats, skipped
        print(f"BANK {tag} role={role} candidates={len(rows)} skipped={skipped}", flush=True)

    run = dict(schema=schema, base=CFG["base"], revision=CFG["base_revision"],
               vllm=vllm.__version__, torch=torch.__version__, hip=getattr(torch.version, "hip", None),
               n_tasks=len(TASKS), n_candidates=sum(len(r) for r in bank_rows.values()),
               warm_tps=round(warm_tps, 1), seeds=seeds, roles=roles, banks=bank_stats,
               strategies=CFG.get("strategies"), config_sha256=sha(_cfg_path),
               skipped_arms=bank_skipped, deadline=deadline,
               elapsed_s=round(time.time() - t0, 1),
               candidates_sha256=sha(bank_file("a")))
    if "b" in bank_rows:
        run["candidates_b_sha256"] = sha(bank_file("b"))
    (HERE / "run.json").write_text(json.dumps(run, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    complete = dict(schema=cschema, run_sha256=sha(HERE / "run.json"),
                    candidates_sha256=run["candidates_sha256"],
                    n_candidates=run["n_candidates"])
    if "candidates_b_sha256" in run:
        complete["candidates_b_sha256"] = run["candidates_b_sha256"]
    (HERE / "complete.json").write_text(json.dumps(complete, indent=2, sort_keys=True) + "\n",
                                       encoding="utf-8")
    print("=== DONE", flush=True)


if __name__ == "__main__":
    main()
