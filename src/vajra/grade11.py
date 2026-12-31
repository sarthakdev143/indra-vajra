"""011-S selection freeze + post-hoc grading aggregation. Deterministic; no execution here.

Selections are frozen from PUBLIC evidence only (search.select) and written once. Independent
per-candidate check verdicts arrive from the isolated worker AFTER the freeze; this module only
aggregates them into G/C/S and veto/override counts. Untrusted candidate execution never runs here.
"""
from protocol import need, save_new, fingerprint, read
import search


def freeze(cands_by_task, out_path):
    need(cands_by_task, "No candidate bank")
    selections = {tid: search.select(bank) for tid, bank in cands_by_task.items()}
    payload = dict(schema="selections-011s-v1", selections=selections,
                   selections_fingerprint=fingerprint(selections))
    save_new(out_path, payload)
    return payload


def aggregate(selections_path, verdicts, k_by_task):
    sel = read(selections_path)
    need(sel["schema"] == "selections-011s-v1", "Unknown selections schema")
    need(sel["selections_fingerprint"] == fingerprint(sel["selections"]), "Selections tampered")
    need(set(verdicts) == set(sel["selections"]) == set(k_by_task), "Task set mismatch")
    tasks, veto, override = [], 0, 0
    for tid in sorted(sel["selections"]):
        grades = [(v if type(v) is bool else all(v)) for v in verdicts[tid]]
        s = sel["selections"][tid]
        need(len(grades) >= k_by_task[tid], "Verdicts shorter than K")
        tasks.append(dict(greedy=0, selected=s, grades=grades, k=k_by_task[tid]))
        if s is not None and s != 0:
            if grades[0] and not grades[s]:
                veto += 1
            if grades[s] and not grades[0]:
                override += 1
    m = search.metrics(tasks)
    m.update(false_vetoes=veto, successful_overrides=override)
    return m
