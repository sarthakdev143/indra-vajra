"""011-S freeze/grade aggregation fixtures. No model, benchmark, execution or device use."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src/vajra")]
import grade11


def cand(vector, unit=1):
    return dict(code="def f():\n    return 1\n", stop="eos", interface_ok=True, public_ok=True,
                vector=vector, unit_passed=unit, props_passed=1, props_total=1)


BANKS = {
    "A": [cand(["a"]), cand(["b"]), cand(["b"])],
    "B": [cand(["a"]), cand(["b"])],
    "C": [cand(["a"]), cand(["b"], unit=2)],
}
VERDICTS = {"A": [[True], [False], [False]], "B": [[False], [True]], "C": [[False], [True]]}
K = {"A": 3, "B": 2, "C": 2}


class Grade11(unittest.TestCase):
    def test_freeze_selects_and_aggregates(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "sel.json"
            sel = grade11.freeze(BANKS, p)
            self.assertEqual(sel["selections"], {"A": 1, "B": 0, "C": 1})
            m = grade11.aggregate(p, VERDICTS, K)
            self.assertEqual(m["false_vetoes"], 1)
            self.assertEqual(m["successful_overrides"], 1)
            self.assertEqual(m["C"], 100.0)
            self.assertEqual(m["G"], 33.33)
            self.assertEqual(m["S"], 33.33)

    def test_freeze_write_once(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "sel.json"
            grade11.freeze(BANKS, p)
            with self.assertRaises(FileExistsError):
                grade11.freeze(BANKS, p)

    def test_tampered_selections_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "sel.json"
            grade11.freeze(BANKS, p)
            obj = json.loads(p.read_text(encoding="utf-8"))
            obj["selections"]["A"] = 0
            p.write_text(json.dumps(obj), encoding="utf-8")
            with self.assertRaises(ValueError):
                grade11.aggregate(p, VERDICTS, K)

    def test_bool_form_verdicts(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "sel.json"
            grade11.freeze(BANKS, p)
            bools = {t: [all(v) for v in vs] for t, vs in VERDICTS.items()}
            m = grade11.aggregate(p, bools, K)
            self.assertEqual(m["false_vetoes"], 1)
            self.assertEqual(m["C"], 100.0)

    def test_task_set_mismatch_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "sel.json"
            grade11.freeze(BANKS, p)
            with self.assertRaises(ValueError):
                grade11.aggregate(p, {"A": VERDICTS["A"]}, {"A": 3})


if __name__ == "__main__":
    unittest.main()
