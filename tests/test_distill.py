"""Distillation pipeline fixtures only. No model, benchmark or device use."""
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src/vajra")]
import distill
import protocol as p


def trace(tid="synth/sum-001", code="def add(a, b):\n    return a + b\n",
          synth=(True, True), anchor=(True,), teacher="gemini-4-neon"):
    return dict(task_id=tid, prompt="Return the sum of two integers.", teacher=teacher,
                code=code, synth_pass=list(synth), anchor_pass=list(anchor), seconds=0.5)


class Distill(unittest.TestCase):
    def test_valid_trace(self):
        distill.check_trace(trace())

    def test_oracle_field_rejected(self):
        x = trace()
        x["canonical_solution"] = "REFERENCE"
        with self.assertRaises(ValueError):
            distill.check_trace(x)

    def test_numeric_and_dev_ids_rejected(self):
        for tid in ("12", "mbpp/20", "task_57", str(p.IDS[0])):
            with self.assertRaises(ValueError):
                distill.check_trace(trace(tid=tid))

    def test_prompt_leakage_rejected(self):
        x = trace()
        x["prompt"] = "def add(a, b):\n    return a + b\n"
        with self.assertRaises(ValueError):
            distill.check_trace(x)

    def test_bad_verdicts_rejected(self):
        x = trace()
        x["synth_pass"] = [1, 0]
        with self.assertRaises(ValueError):
            distill.check_trace(x)

    def test_sft_and_pairs(self):
        good, bad = trace(), trace(code="def add(a, b):\n    return a - b\n", synth=(False, True))
        data = distill.build_dataset([good, bad])
        self.assertEqual(data["n_sft"], 1)
        self.assertEqual(data["n_pairs"], 1)
        self.assertEqual(data["pairs"][0]["chosen"], good["code"])
        self.assertEqual(data["pairs"][0]["rejected"], bad["code"])
        self.assertEqual(data["sft"][0]["messages"][0]["content"], good["prompt"])

    def test_unverified_only_raises(self):
        with self.assertRaises(ValueError):
            distill.build_dataset([trace(synth=(False, False))])

    def test_dedupe(self):
        data = distill.build_dataset([trace(), trace()])
        self.assertEqual(data["excluded_duplicates"], 1)
        self.assertEqual(data["n_sft"], 1)

    def test_export_fresh_only(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "distill.json"
            a = distill.export(path, [trace()])
            self.assertTrue(path.exists())
            with self.assertRaises(FileExistsError):
                distill.export(path, [trace()])
            self.assertEqual(a["corpus_fingerprint"], distill.build_dataset([trace()])["corpus_fingerprint"])


if __name__ == "__main__":
    unittest.main()
