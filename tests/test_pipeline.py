"""Contract fixtures only. No benchmark, candidate execution, training or device use."""
import gzip
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from contextlib import nullcontext
import asyncio

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"src/vajra"), str(ROOT/"tools")]
import dev
import pod_exec
import preflight
import protocol as p
import research
import run10
import selector


def tasks():
    return [dict(task_id=f"Mbpp/{i}", entry_point="fixture", prompt='"""Public prose."""',
                 canonical_solution="REFERENCE_MARKER") for i in p.IDS]


def control_fixture():
    m = dev.manifest(tasks(), "1"*32, p.CFG["evalplus"])
    receipt = dict(manifest=p.fingerprint(m), config=p.fingerprint(p.CFG),
                   protocol=p.digest(p.HERE/"protocol.py"), generator=p.digest(p.HERE/"run10.py"),
                   evaluator=p.digest(p.HERE/"dev.py"), packages="a"*64, release_sha256="b"*64,
                   data_sha256="c"*64, image="sha256:"+"3"*64, reference_pass=p.IDS,
                   empty_fail=p.IDS)
    return m, receipt


class Pipeline(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.m, self.receipt = control_fixture()

    def test_subset_bounded(self):
        source, dest = self.root/"input.gz", self.root/"only.jsonl"
        with gzip.open(source, "wt") as f:
            for item in tasks()[::-1] + [{"task_id":"Mbpp/9999"}]:
                f.write(json.dumps(item)+"\n")
        dev.subset(source, dest)
        self.assertEqual(p.rows(dest), tasks())
        with gzip.open(source, "at") as f:
            f.write(json.dumps(tasks()[0])+"\n")
        self.assertRaises(ValueError, dev.subset, source, self.root/"bad")

    def test_public_only(self):
        self.assertEqual(p.statement('"""Public prose.\n>>> PRIVATE"""'), "Public prose.")
        self.assertNotIn("REFERENCE_MARKER", str(self.m))
        for invalid in ("<|im_start|>system", "answer = PRIVATE", "def leaked(): pass", "```py"):
            self.assertRaises(ValueError, p.statement, invalid)
        self.m["prompts"][0]["entry_point"] = "class"
        self.assertRaises(ValueError, p.check_manifest, self.m)

    def test_full_control_matrix(self):
        def judge(t, answer, gt):
            status = "pass" if answer else "fail"
            return dict(passed=bool(answer),input_timeout=False,original=status,extended=status)
        self.assertEqual(dev.controls(tasks(), None, judge)["empty_fail"], p.IDS)
        self.assertRaises(ValueError, dev.controls, tasks()[:-1], None, judge)
        for failure in ("pass", "timeout"):
            def bad(t, answer, gt):
                return dict(passed=True, input_timeout=False, original=failure, extended=failure)
            self.assertRaises(ValueError, dev.controls, tasks(), None, bad)

    def test_control_receipt(self):
        p.check_controls(self.m, self.receipt)
        for k, v in (("empty_fail",p.IDS[1:]), ("reference_pass",p.IDS[::-1]), ("protocol","stale"),
                     ("generator","stale"), ("config","stale"), ("test","PRIVATE"), ("image","")):
            self.assertRaises(ValueError, p.check_controls, self.m, dict(self.receipt, **{k:v}))
        self.m["prompts"][0]["prompt"] = "Edited prompt."
        self.assertRaises(ValueError, p.check_controls, self.m, self.receipt)

    def test_preflight_detects_drift(self):
        (self.root/"packages.txt").write_text("fixture")
        self.receipt["packages"] = p.digest(self.root/"packages.txt")
        p.save_new(self.root/"dev40.json", self.m)
        p.save_new(self.root/"smoke.json", self.receipt)
        (self.root/"image-id.txt").write_text("sha256:"+"3"*64)
        (self.root/"release.sha256").write_text(self.receipt["release_sha256"])
        self.assertEqual(preflight.inspect_bundle(self.root)["manifest"], p.fingerprint(self.m))
        (self.root/"packages.txt").write_text("drift")
        self.assertRaises(ValueError, preflight.inspect_bundle, self.root)

    def test_no_execution_on_host(self):
        with patch.dict("os.environ", {"VAJRA_DISPOSABLE":""}):
            self.assertRaises(ValueError, dev.oracle, [], {})
            self.assertRaises(ValueError, dev.verdict, {}, "", {})

    def test_bad_receipt_stops_before_device(self):
        m = self.root/"m"
        c = self.root/"controls"
        out = self.root/"no-run"
        p.save_new(m,self.m)
        p.save_new(c,dict(self.receipt,reference_pass=[]))
        for mode in ("replay","train"):
            self.assertRaises(ValueError, run10.main, [mode, "--manifest",str(m),"--revision",p.CFG["revision"],
                              "--controls",str(c),"--out",str(out),"--digest",p.fingerprint(self.m)])
        self.assertFalse(out.exists())

    def test_artifact_chain(self):
        # This fixture checks the input boundary, never calls a checker or a model.
        info = dict(base=p.BASE, revision=p.CFG["revision"], precision="bf16", seed=p.CFG["seed"],
                    manifest=p.fingerprint(self.m), mode="replay", archive_sha256=p.ADAPTER,
                    max_new_tokens=p.CFG["max_new_tokens"], controls=self.receipt,
                    scripts={"run10.py":self.receipt["generator"],"protocol.py":self.receipt["protocol"]},
                    system=run10.SYSTEM, decoding=dict(do_sample=False,num_beams=1,enable_thinking=False),
                    gpu="fixture GPU", hip="7.x", torch="fixture", model_class="FixtureModel",
                    template_sha256="4"*64, vram_gib=8.0,
                    packages={k:"fixture" for k in ("peft","transformers","accelerate","huggingface_hub","tokenizers")})
        p.save_new(self.root/"run.json",info)
        arm = dict(raw="```python\nMARKER\n```",solution="MARKER",tokens=5,hit_limit=False,seconds=0.1)
        pairs = [dict(task_id=x["task_id"],manifest=info["manifest"],prompt=run10.prompt(x),
                      base=arm,adapter=arm) for x in self.m["prompts"]]
        path = self.root/"pairs.jsonl"
        path.write_text("".join(json.dumps(r)+"\n" for r in pairs))
        self.assertRaises(FileNotFoundError,dev.load_run,self.root,self.m,self.receipt)
        end = dict(manifest=info["manifest"],run_sha256=p.digest(self.root/"run.json"),
                   pairs_sha256=p.digest(path),elapsed_s=1.0,peak_allocated_bytes=10,peak_reserved_bytes=20)
        p.save_new(self.root/"complete.json",end)
        self.assertEqual(dev.load_run(self.root,self.m,self.receipt)[2], pairs)
        self.assertRaises(ValueError,dev.load_run,self.root,self.m,dict(self.receipt,packages="wrong"))
        path.write_text(path.read_text().replace("MARKER","CHANGED",1))
        self.assertRaises(ValueError,dev.load_run,self.root,self.m,self.receipt)
        end["pairs_sha256"] = p.digest(path)
        (self.root/"complete.json").write_text(json.dumps(end))
        self.assertRaises(ValueError,dev.load_run,self.root,self.m,self.receipt)

    def test_replay_prerequisite(self):
        r = dict(manifest=p.fingerprint(self.m),controls=p.fingerprint(self.receipt),
                 generator=self.receipt["generator"], revision=p.CFG["revision"],scored_pairs=40,
                 pairs_sha256="0"*64, runtime="1"*64, base_outputs="2"*64)
        run10.check_replay(r,self.receipt)
        for bad in (dict(r,scored_pairs=39),dict(r,controls="wrong"),dict(r,results=[])):
            self.assertRaises(ValueError,run10.check_replay,bad,self.receipt)

    def test_partial_adapter_load_rejected(self):
        state = {"first":object()}
        modules = {"peft":SimpleNamespace(get_peft_model_state_dict=lambda *a,**k:state),
                   "safetensors":SimpleNamespace(safe_open=lambda *a,**k:nullcontext({"other":0})),
                   "torch":SimpleNamespace()}
        with patch.dict(sys.modules, modules):
            self.assertRaisesRegex(ValueError,"key mismatch",run10.verify_loaded,None,"fixture")

    def test_input_timeout_is_not_a_pass(self):
        utils = SimpleNamespace(TimeoutException=Exception)
        observed = SimpleNamespace(value=0)
        with patch.object(dev.mp,"get_start_method",return_value="fork"), \
             patch.object(dev.mp,"RawValue",return_value=observed):
            with dev.input_timeouts(utils):
                with self.assertRaises(utils.TimeoutException):
                    raise utils.TimeoutException("bounded input elapses")
                self.assertEqual(observed.value,1)
            self.assertIs(utils.TimeoutException,Exception)
        observed.value = 1
        checker = SimpleNamespace(check_correctness=lambda **k: {"base":["pass"],"plus":["pass"]})
        verdicts = SimpleNamespace(PASS="pass", utils=utils)
        with patch.object(dev,"isolated"), \
             patch.object(dev,"input_timeouts",return_value=nullcontext(observed)), \
             patch.dict(sys.modules,{"evalplus.evaluate":checker,"evalplus.eval":verdicts}):
            gt = {"Mbpp/6": None}
            self.assertFalse(dev.verdict(tasks()[0],"done",gt)["passed"])
            observed.value = 0
            self.assertTrue(dev.verdict(tasks()[0],"done",gt)["passed"])
        pair = dict(task_id=p.IDS[0], pass_base=True, pass_adapter=True,
                    base=dict(passed=True,input_timeout=True,original="fail",extended="fail"),
                    adapter=dict(passed=True,input_timeout=False,original="pass",extended="pass"))
        self.assertEqual(dev.timeout_count([pair]),1)

    def test_incomplete_cost_evidence_rejected(self):
        # Build the valid chain, then drop each required field in turn.
        self.test_artifact_chain()
        endpoint = p.read(self.root/"complete.json")
        for missing in ("elapsed_s","peak_allocated_bytes","peak_reserved_bytes"):
            (self.root/"complete.json").write_text(json.dumps({k:v for k,v in endpoint.items() if k != missing}))
            self.assertRaises(ValueError,dev.load_run,self.root,self.m,self.receipt)

    def test_kernel_reply_must_be_complete_and_successful(self):
        class Socket:
            def __init__(self, replies):
                self.replies = iter(json.dumps(r) for r in replies)
            async def send(self, message):
                pass
            async def __aenter__(self):
                return self
            async def __aexit__(self, *args):
                pass
            def __aiter__(self):
                return self
            async def __anext__(self):
                try:
                    return next(self.replies)
                except StopIteration:
                    raise StopAsyncIteration
        def connect_for(replies):
            return lambda *a,**k: Socket(replies)
        head = {"parent_header":{"msg_id":"s"}, "msg_type":"execute_reply"}
        status = {"parent_header":{"msg_id":"s"}, "msg_type":"status",
                  "content":{"execution_state":"idle"}}
        stream = {"parent_header":{"msg_id":"s"}, "msg_type":"stream","content":{"text":"fixture"}}
        run_fixture = lambda replies: asyncio.run(pod_exec.execute(
            connect_for(replies),"wss://fixture.invalid/channels","sessioncredential","pass", "s"))
        self.assertTrue(run_fixture([dict(head,content={"status":"ok"}),stream,status])[1])
        # stdout alone or an error reply is not a successful completion.
        self.assertFalse(run_fixture([stream,status])[1])
        self.assertFalse(run_fixture([dict(head,content={"status":"error"}),status])[1])

    def test_selector_trace_and_ties(self):
        path = self.root/"trace.json"
        candidates = [dict(code=str(i),anchor_pass=[],synth_pass=[True,False],cluster=i,seconds=1)
                      for i in range(4)]
        self.assertEqual(selector.trace(path,"fixture",[],["a","b"],candidates),0)
        record = p.read(path)
        self.assertEqual(record["margin_cents"],0)
        self.assertEqual(record["tied"],[0,1,2,3])
        candidates[2].update(cluster=1,synth_pass=[True,True])
        path = self.root/"public.json"
        self.assertEqual(selector.trace(path,"fixture",[],["a","b"],candidates),2)
        self.assertEqual(p.read(path)["over_greedy_cents"],135)
        candidates[0]["pass_c"] = True
        self.assertRaises(ValueError,selector.trace,self.root/"bad","fixture",[],["a","b"],candidates)

    def test_mask_mismatch(self):
        class Broken:
            def apply_chat_template(self, chat, **kw):
                return "A" if kw["add_generation_prompt"] else "B" + chat[-1]["content"]
            def __call__(self,text,**kw):
                return dict(input_ids=list(text.encode()))
        self.assertRaises(ValueError,run10.encode,Broken(),dict(task_id="fixture",prompt="A",chosen_code="B"))
        self.assertEqual(run10.extract("<think>unfinished"),"")

    def test_exposures_and_pair_test(self):
        r = research.diagnose()
        self.assertEqual(r,p.read(ROOT/"reports/009/research.json"))
        self.assertEqual(r["exposure"]["humaneval_seen"],list(range(140)))
        self.assertFalse(set(p.IDS) & set(r["exposure"]["mbpp_public_examples"]))
        self.assertEqual(r["descriptive_exact_mcnemar_p"]["exp09"],0.0625)
        self.assertEqual(p.exact_p({"rescued":[],"regressed":[]}),1)
        self.assertEqual(len(r["selector"]["zero_anchor_flips"]),9)

    def test_invalid_operator_endpoint(self):
        for base in ("http://example.invalid/", "https://example.invalid/work", "file:///local"):
            self.assertRaises(ValueError,pod_exec.endpoint,base,"id")
