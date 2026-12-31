"""011-S preflight: bind the frozen bank, verify suite integrity and public/private separation.

Deterministic; no model, benchmark or device use. Recomputes the trusted bank fingerprint and
requires it to match both the freeze record and the run config, so a tampered or drifted bank
cannot reach generation. Suites must stay private; public tasks carry no answers.
"""
import json
from pathlib import Path
from protocol import need, fingerprint, read, save_new, IDS
import bank

DEV = {str(i) for i in IDS} | {f"mbpp/{i}" for i in IDS} | {f"task_{i}" for i in IDS}


def check(tasks_path, suites_path, freeze_path, config_path):
    tasks, suites = read(tasks_path), read(suites_path)
    freeze, cfg = read(freeze_path), read(config_path)
    rebuilt = bank.build_bank(freeze["seed"])
    need(rebuilt["bank_fingerprint"] == freeze["bank_fingerprint"] == cfg["bank_fingerprint"],
         "Bank fingerprint drift between rebuild, freeze and config")
    need(cfg["n_tasks"] == freeze["n_families"] == len(tasks) == len(rebuilt["tasks"]),
         "Task count mismatch")
    need([t["family"] for t in tasks] == freeze["families"], "Family list mismatch")
    need(len({t["family"] for t in tasks}) == len(tasks), "Duplicate families")
    need(set(suites) == {t["id"] for t in tasks}, "Suite/task key mismatch")
    for t in tasks:
        need(t["anchors"] == [], "011-S bank must be anchor-free")
        need(t["id"] not in DEV and not t["id"].split("/")[-1].isdigit(), "Contaminated id")
        need(set(t) == {"id", "family", "prompt", "entry", "signature", "anchors"},
             "Public task leaks answers")
        s = suites[t["id"]]
        need(len(s["checks"]) >= 36, "Insufficient checks")
        need(s["suite_h"] == fingerprint(s["checks"]), "Suite hash mismatch")
        need(len(s["reference_h"]) == 64, "Missing reference hash")
        need(freeze["checks_per_task"][t["id"]] == len(s["checks"]), "Freeze check-count mismatch")
    return dict(schema="preflight-011s-v1", bank_fingerprint=freeze["bank_fingerprint"],
                n_tasks=len(tasks), anchor_free=True, separation_ok=True,
                checks_total=sum(len(s["checks"]) for s in suites.values()))


def main(tasks_path, suites_path, freeze_path, config_path, out_path):
    receipt = check(tasks_path, suites_path, freeze_path, config_path)
    save_new(out_path, receipt)
    return receipt
