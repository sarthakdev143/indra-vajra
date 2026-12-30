"""No model, network, benchmark execution or GPU required."""
import tempfile
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"src/vajra"))
import audit
import dev
import run10
from protocol import save_new


def tasks():
    return [dict(task_id="Mbpp/"+str(i), entry_point="sample", prompt='"""Public statement."""')
            for i in dev.IDS]


def fixtures():
    batch = tasks()
    m = dev.manifest(batch, "dataset", "version")
    pairs = [dict(task_id=i, manifest=audit.fingerprint(m),
                  base={"solution":"A"}, adapter={"solution":"B"}) for i in dev.IDS]
    return batch, m, pairs


class DummyTokenizer:
    def apply_chat_template(self, chat, **kwargs):
        text = chat[1]["content"] + "|"
        return text if kwargs["add_generation_prompt"] else text + chat[-1]["content"]
    def __call__(self, text, **kwargs):
        return {"input_ids":list(text.encode())}


class Local(unittest.TestCase):
    def test_ids(self):
        self.assertEqual([audit.mbid(x) for x in (6, "6","task_6","Mbpp/06","MBPP/6")], [6]*5)
        for x in (True, -1, 6.0, "HumanEval/6", None):
            self.assertRaises(ValueError,audit.mbid,x)

    def test_audit(self):
        d = audit.read(audit.SNAPSHOT)
        self.assertEqual(len(set(dev.IDS)),40)
        self.assertEqual(d["stage1"]["fallback_to_a_if_zero_anchors"],121)
        self.assertEqual(d["trajectories"]["rejected"]["distinct_nonempty"],3)

    def test_bad_verdicts(self):
        sample = dict(task_id=6,a=True,b=False)
        for rows in ([],[sample,dict(sample,task_id="Mbpp/6")],[dict(sample,a=1)]):
            self.assertRaises(ValueError,audit.paired,rows,"a","b",audit.mbid)

    def test_tie_with_swaps(self):
        p = audit.paired([dict(task_id=1,a=True,b=False),dict(task_id=2,a=False,b=True)],"a","b")
        self.assertFalse(p["strict_win"])

    def test_previously_seen_only(self):
        d = {x["task_id"]:x for x in tasks()}
        d["Mbpp/9999"] = {"task_id":"Mbpp/9999"}
        self.assertEqual(dev.select(d),tasks())
        d.pop("Mbpp/6")
        self.assertRaises(ValueError,dev.select,d)

    def test_prompt_boundary(self):
        batch = tasks()
        batch[0].update(prompt='"""Public statement.\nassert HIDDEN"""',test="PRIVATE",
                        canonical_solution="PRIVATE", test_list=["PRIVATE"])
        m = dev.check_manifest(dev.manifest(batch,"hash","version"))
        self.assertNotIn("PRIVATE", str(m))
        self.assertNotIn("HIDDEN", str(m))
        m["prompts"][0]["test"] = "PRIVATE"
        self.assertRaises(ValueError, dev.check_manifest, m)

    def test_wrong_manifest(self):
        batch, m, p = fixtures()
        p[-1]["manifest"] = "modified"
        self.assertRaises(ValueError, dev.validate_pairs, p, m)

    def test_partial_run(self):
        batch, m, p = fixtures()
        for pair in (p[:-1], p[::-1], p[:-1]+[p[0]]):
            self.assertRaises(ValueError,dev.validate_pairs,pair,m)

    def test_never_promote_dev(self):
        batch, m, p = fixtures()
        out = dev.compute(batch,m,p,None,lambda task,txt,gt: {"passed":txt=="B"})
        self.assertTrue(out["summary"]["strict_win"])
        self.assertFalse(out["promote_adapter"])

    def test_extended_required(self):
        from contextlib import nullcontext
        checker = SimpleNamespace(check_correctness=lambda **k: {"base":["pass"],"plus":["fail"]})
        ev = SimpleNamespace(PASS="pass", utils=SimpleNamespace(TimeoutException=Exception))
        with patch.object(dev,"isolated"), patch.object(dev,"input_timeouts",return_value=nullcontext(SimpleNamespace(value=0))), \
             patch.dict("sys.modules", {"evalplus.evaluate":checker,"evalplus.eval":ev}):
            result = dev.verdict(tasks()[0],"",{"Mbpp/6":None})
            self.assertFalse(result["passed"])

    def test_no_host_scoring(self):
        with patch.dict("os.environ",{"VAJRA_DISPOSABLE":""}):
            self.assertRaises(ValueError,dev.isolated)

    def test_batch_windows(self):
        groups = list(run10.windows(list(range(126))))
        self.assertEqual((len(groups),len(groups[-1])),(32,2))
        self.assertEqual(sum(len(list(run10.windows(list(range(146))))) for _ in range(3)),111)

    def test_mask(self):
        ex = {"task_id":"fixture", "prompt":"INPUT", "chosen_code":"OUTPUT"}
        ids, labels = run10.encode(DummyTokenizer(),ex)
        cut = labels.count(-100)
        self.assertTrue(bytes(ids[:cut]).endswith(b"|"))
        self.assertIn(b"OUTPUT",bytes(labels[cut:]))
        self.assertNotIn(b"INPUT",bytes(labels[cut:]))
        self.assertRaises(ValueError, run10.encode, DummyTokenizer(),ex,5)

    def test_no_overwrite(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root)/"out.json"
            save_new(path,{"old":True})
            self.assertRaises(FileExistsError,save_new,path,{})
            self.assertEqual(audit.read(path),{"old":True})


if __name__ == "__main__":
    unittest.main()
