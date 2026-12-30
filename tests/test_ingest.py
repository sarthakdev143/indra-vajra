"""Trace-v2 ingestion gate fixtures. No model, benchmark, sandbox or device use."""
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src/vajra")]
import ingest
from protocol import fingerprint

GOOD = "def add(a, b):\n    return a + b\n"
BAD = "def add(a, b):\n    return a - b\n"
CTRL = dict(image_h="a" * 64, environment_h="b" * 64, reference_pass=True, empty_fail=True,
            run_id="ctrl-1")
SUITES = dict(public_suite_h="c" * 64, independent_suite_h="d" * 64,
              public={"solve": ["p1", "p2"], "probe": ["ps1"], "repair": ["p1", "p2"]},
              independent={"solve": ["i1", "i2"], "probe": ["is1"], "repair": ["i1", "i2"]})


def task(prompt="Return the sum of two integers.", tid="synth/f1", **kw):
    t = dict(v=2, id=tid, family="fam1", split="train", origin="synthetic", source_revision="r1",
             rights_ref="rights", clearance_h="e" * 64, kind="function", entry="add",
             signature="add(a, b)", prompt=prompt, public_files_h=None, anchors=["assert add(1,2)==3"],
             environment_h=CTRL["environment_h"], public_suite_h=SUITES["public_suite_h"],
             independent_suite_h=SUITES["independent_suite_h"])
    t.update(kw)
    return t


def attempt(t, output=GOOD, out_tokens=20, render="1" * 64, action="solve", turn=0,
            episode="ep1", prior=None, stop="eos", extracted="3" * 64):
    return dict(v=2, task_h=fingerprint(t), episode=episode, turn=turn, prior_attempt_h=prior,
                observation_h=None, actor="teacher", model="gemini-4-neon", revision="rev",
                template_h="f" * 64, render_h=render, seed=41090, decode_h="2" * 64,
                input=[{"role": "user", "content": t["prompt"]}], action=action, output=output,
                extracted_h=extracted, stop=stop, in_tokens=10, out_tokens=out_tokens,
                elapsed_ms=100, cost_microusd=None)


def rec(a, phase, results=None, status="complete", **kw):
    ids = SUITES[phase][a["action"]]
    if results is None:
        results = [{"check_id": i, "passed": True} for i in ids]
    v = dict(v=2, task_h=a["task_h"], attempt_h=fingerprint(a), extracted_h=a["extracted_h"],
             environment_h=CTRL["environment_h"], image_h=CTRL["image_h"],
             controls_h=fingerprint(CTRL),
             suite_h=SUITES["public_suite_h"] if phase == "public" else SUITES["independent_suite_h"],
             phase=phase, sealed_batch_h=None if phase == "public" else "4" * 64, run_id="run1",
             status=status, results=results, observation_h=None, elapsed_ms=50, peak_bytes=1000)
    v.update(kw)
    return v


def pair_rec(a):
    return [rec(a, "public"), rec(a, "independent")]


class Ingest(unittest.TestCase):
    def run_admit(self, tasks, attempts, verdicts, control=CTRL, suites=SUITES):
        return ingest.admit(tasks, attempts, verdicts, control, suites)

    def test_direct_positive(self):
        t = task()
        a = attempt(t)
        d = self.run_admit([t], [a], pair_rec(a))
        self.assertEqual(len(d["windows"]), 1)
        self.assertEqual(d["windows"][0]["kind"], "direct")
        self.assertEqual(d["windows"][0]["mask"], "assistant_only")

    def test_zero_anchor_positive(self):
        t = task(anchors=[])
        a = attempt(t)
        self.assertEqual(len(self.run_admit([t], [a], pair_rec(a))["windows"]), 1)

    def test_failed_public_anchor_excluded(self):
        t = task()
        a = attempt(t)
        v = [rec(a, "public", results=[{"check_id": "p1", "passed": True},
                                       {"check_id": "p2", "passed": False}]), rec(a, "independent")]
        with self.assertRaises(ValueError):
            self.run_admit([t], [a], v)

    def test_pair_same_context_only(self):
        t1, t2 = task(), task(prompt="Return the product of two integers.")
        good, bad = attempt(t1), attempt(t1, output=BAD)
        other = attempt(t2, output=BAD)
        v = pair_rec(good) + [rec(bad, "public", results=[{"check_id": "p1", "passed": True},
                                                          {"check_id": "p2", "passed": False}]),
                              rec(bad, "independent")] + pair_rec(other)
        d = self.run_admit([t1, t2], [good, bad, other], v)
        self.assertEqual(len(d["pairs"]), 1)
        self.assertEqual(d["pairs"][0]["prompt"], t1["prompt"])
        self.assertEqual(d["pairs"][0]["rejected"], BAD)

    def test_contradictory_verdicts_quarantine(self):
        t = task()
        a = attempt(t)
        v = pair_rec(a) + [rec(a, "independent", results=[{"check_id": "i1", "passed": False},
                                                          {"check_id": "i2", "passed": True}])]
        with self.assertRaises(ValueError):
            self.run_admit([t], [a], v)

    def test_forged_receipt(self):
        t = task()
        a = attempt(t)
        v = pair_rec(a)
        v[0]["controls_h"] = "9" * 64
        with self.assertRaises(ValueError):
            self.run_admit([t], [a], v)

    def test_missing_control(self):
        t = task()
        a = attempt(t)
        bad_ctrl = dict(CTRL, reference_pass=False)
        with self.assertRaises(ValueError):
            self.run_admit([t], [a], pair_rec(a), control=bad_ctrl)

    def test_orphan_task_reference(self):
        t = task()
        a = attempt(t)
        a["task_h"] = "9" * 64
        with self.assertRaises(ValueError):
            self.run_admit([t], [a], pair_rec(a))

    def test_unapproved_split(self):
        t = task(split="eval")
        a = attempt(t)
        with self.assertRaises(ValueError):
            self.run_admit([t], [a], pair_rec(a))

    def test_swapped_artifact(self):
        t = task()
        a = attempt(t)
        v = pair_rec(a)
        v[0]["extracted_h"] = "9" * 64
        with self.assertRaises(ValueError):
            self.run_admit([t], [a], v)

    def test_wrong_suite(self):
        t = task()
        a = attempt(t)
        v = pair_rec(a)
        v[1]["suite_h"] = "9" * 64
        with self.assertRaises(ValueError):
            self.run_admit([t], [a], v)

    def test_partial_check_set_excluded(self):
        t = task()
        a = attempt(t)
        v = [rec(a, "public", results=[{"check_id": "p1", "passed": True}]), rec(a, "independent")]
        with self.assertRaises(ValueError):
            self.run_admit([t], [a], v)

    def test_pre_seal_grading_rejected(self):
        t = task()
        a = attempt(t)
        v = pair_rec(a)
        v[1]["sealed_batch_h"] = None
        with self.assertRaises(ValueError):
            self.run_admit([t], [a], v)

    def test_hidden_feedback_rejected(self):
        t = task()
        a = attempt(t)
        v = pair_rec(a)
        v[1]["observation_h"] = "5" * 64
        with self.assertRaises(ValueError):
            self.run_admit([t], [a], v)

    def test_unlinked_probe_rejected(self):
        t = task()
        p = attempt(t, action="probe", output="probe: boundary")
        with self.assertRaises(ValueError):
            self.run_admit([t], [p], pair_rec(p))

    def test_linked_probe_positive(self):
        t = task()
        p = attempt(t, action="probe", output="probe: boundary")
        s = attempt(t, turn=1, prior=fingerprint(p))
        d = self.run_admit([t], [p, s], pair_rec(p) + pair_rec(s))
        self.assertEqual(len(d["probes"]), 1)
        self.assertEqual(d["probes"][0]["solution_h"], fingerprint(s))

    def test_timeout_excluded(self):
        t = task()
        a = attempt(t)
        v = [rec(a, "public"), rec(a, "independent", status="timeout")]
        with self.assertRaises(ValueError):
            self.run_admit([t], [a], v)

    def test_truncation_excluded(self):
        t = task()
        a = attempt(t, stop="length")
        with self.assertRaises(ValueError):
            self.run_admit([t], [a], pair_rec(a))

    def test_empty_generation_recorded_excluded(self):
        t = task()
        good, empty = attempt(t), attempt(t, output="", extracted=None)
        d = self.run_admit([t], [good, empty], pair_rec(good))
        self.assertEqual(len(d["ledger"]), 2)
        self.assertEqual(d["exclusions"][0]["reason"], "empty_generation")
        self.assertEqual(len(d["windows"]), 1)

    def test_repair_positive(self):
        t = task()
        r = attempt(t, action="repair", turn=1)
        d = self.run_admit([t], [r], pair_rec(r))
        self.assertEqual(d["windows"][0]["kind"], "repair")

    def test_export_write_once(self):
        t = task()
        a = attempt(t)
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "corpus.json"
            ingest.export(path, [t], [a], pair_rec(a), CTRL, SUITES)
            with self.assertRaises(FileExistsError):
                ingest.export(path, [t], [a], pair_rec(a), CTRL, SUITES)


if __name__ == "__main__":
    unittest.main()
