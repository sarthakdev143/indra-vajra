"""011-S isolated candidate grading (disposable Linux CPU worker only).

Two stages, seal-before-independent-grading:
  public      - execute candidates on spec-derived probe INPUTS (no answers) -> output vectors
                + metamorphic property verdicts + interface checks. Feeds selection only.
  independent - execute candidates on the private acceptance suite -> per-candidate pass bools.
                Requires the frozen selections fingerprint; never feeds selection.
Untrusted candidate code runs in a fresh offline, non-root, read-only, capability-dropped,
resource-limited container per batch; never on the desktop or the GPU pod.
"""
import ast
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src/vajra")]
import bank
import probes

HARNESS = r"""
import json, signal, sys
req = json.load(sys.stdin)
ns = {}
try:
    exec(req["code"], ns)
    fn = ns[req["entry"]]
except Exception:
    print(json.dumps({"outputs": [None] * len(req["inputs"])})); sys.exit(0)
def handler(s, f): raise TimeoutError()
signal.signal(signal.SIGALRM, handler)
outs = []
for x in req["inputs"]:
    signal.alarm(2)
    try:
        outs.append(fn(x))
    except Exception:
        outs.append(None)
    finally:
        signal.alarm(0)
print(json.dumps({"outputs": outs}, default=lambda o: {"__nonjson__": type(o).__name__}))
"""


def sandbox(code, entry, inputs):
    p = subprocess.run(["docker", "run", "--rm", "-i", "--network", "none", "--read-only",
                        "--cap-drop", "ALL", "--memory", "512m", "--pids-limit", "64",
                        "--user", "65534:65534", "--tmpfs", "/tmp:rw,size=64m",
                        "python:3.12-slim", "python", "-c", HARNESS],
                       input=json.dumps({"code": code, "entry": entry, "inputs": inputs}),
                       capture_output=True, text=True, timeout=120)
    if p.returncode != 0:
        raise SystemExit(f"FAILED sandbox rc={p.returncode}: {p.stderr[:300]}")
    try:
        return json.loads(p.stdout)["outputs"]
    except Exception:
        return [None] * len(inputs)


def interface_ok(code, entry):
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return False
    return any(isinstance(n, ast.FunctionDef) and n.name == entry for n in ast.walk(tree))


def load_rows(path):
    return [json.loads(s) for s in Path(path).read_text(encoding="utf-8").splitlines() if s.strip()]


def public(candidates_path, out_path):
    tasks = {t["id"]: t for t in bank.build_bank()["tasks"]}
    rows = load_rows(candidates_path)
    ev = {}
    for r in rows:
        t = tasks[r["task_id"]]
        inputs = probes.probe_inputs(t)
        props = probes.properties_for(t)
        ok = r["stop"] in ("eos", "stop") and bool(r["code"].strip()) \
            and interface_ok(r["code"], t["entry"])
        outs = sandbox(r["code"], t["entry"], inputs) if ok else [None] * len(inputs)
        vec = outs if ok and all(o is not None for o in outs) else None
        pp = [bool(fn(i, o)) if o is not None else False for (kw, fn), i, o in zip(props, inputs, outs)] \
            if vec else [False] * len(props)
        ev.setdefault(r["task_id"], []).append(
            dict(meta=dict(code=r["code"], stop=r["stop"], interface_ok=ok, public_ok=ok),
                 vector=vec, prop_pass=pp))
    Path(out_path).write_text(json.dumps(ev, sort_keys=True) + "\n", encoding="utf-8")
    return ev


def independent(candidates_path, suites_path, selections_path, seal_fp, out_path):
    sel = json.loads(Path(selections_path).read_text(encoding="utf-8"))
    from protocol import fingerprint
    if fingerprint(sel["selections"]) != seal_fp:
        raise SystemExit("FAILED seal fingerprint mismatch")
    suites = json.loads(Path(suites_path).read_text(encoding="utf-8"))
    tasks = {t["id"]: t for t in bank.build_bank()["tasks"]}
    rows = load_rows(candidates_path)
    grades = {}
    for r in rows:
        t = tasks[r["task_id"]]
        checks = suites[r["task_id"]]["checks"]
        ok = r["stop"] in ("eos", "stop") and bool(r["code"].strip())
        outs = sandbox(r["code"], t["entry"], [c["input"] for c in checks]) if ok else []
        passed = ok and len(outs) == len(checks) and all(o == c["expected"] for o, c in zip(outs, checks))
        grades.setdefault(r["task_id"], []).append(bool(passed))
    Path(out_path).write_text(json.dumps(grades, sort_keys=True) + "\n", encoding="utf-8")
    return grades


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "public":
        public(sys.argv[2], sys.argv[3])
    elif mode == "independent":
        independent(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5], sys.argv[6])
    else:
        raise SystemExit("unknown mode")
    print("=== GRADE DONE", mode)
