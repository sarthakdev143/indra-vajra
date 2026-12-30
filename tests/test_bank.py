"""011-S task-bank authoring fixtures. Trusted references only; no model/benchmark/device use."""
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src/vajra")]
import bank


class Bank(unittest.TestCase):
    def test_all_families_validate(self):
        for fam in bank.FAMILIES:
            bank.validate(fam)

    def test_bank_shape_and_decontamination(self):
        b = bank.build_bank()
        self.assertEqual(len(b["tasks"]), len(bank.FAMILIES))
        fams = [t["family"] for t in b["tasks"]]
        self.assertEqual(len(fams), len(set(fams)))
        for t in b["tasks"]:
            self.assertEqual(t["anchors"], [])
            self.assertTrue(t["id"].startswith("vajra/011/"))
            self.assertNotIn(t["id"], bank.DEV)
            self.assertGreaterEqual(len(b["suites"][t["id"]]["checks"]), 36)

    def test_suite_hashes_stable(self):
        a, b = bank.build_bank(), bank.build_bank()
        self.assertEqual(a["bank_fingerprint"], b["bank_fingerprint"])

    def test_export_write_once(self):
        with tempfile.TemporaryDirectory() as d:
            tp, sp = Path(d) / "tasks.json", Path(d) / "suites.json"
            bank.export(tp, sp)
            with self.assertRaises(FileExistsError):
                bank.export(tp, sp)

    def test_lease_budget(self):
        fast = bank.lease_budget(1500, 200)
        self.assertEqual(fast["gen_tokens"], 2969600)
        self.assertTrue(fast["fits_lease"])
        self.assertFalse(fast["train_viable"])
        slow = bank.lease_budget(25, 200)
        self.assertFalse(slow["fits_lease"])
        viable = bank.lease_budget(1500, 12000)
        self.assertTrue(viable["train_viable"])


if __name__ == "__main__":
    unittest.main()
