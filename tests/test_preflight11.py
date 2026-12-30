"""011-S preflight fixtures. No model, benchmark or device use."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src/vajra")]
import preflight11

TASKS = ROOT / "experiments/011/bank/tasks.json"
SUITES = ROOT / "experiments/011/bank/private/suites.json"
FREEZE = ROOT / "experiments/011/bank/freeze.json"
CONFIG = ROOT / "configs/exp011s.json"


class Preflight11(unittest.TestCase):
    def test_positive(self):
        r = preflight11.check(TASKS, SUITES, FREEZE, CONFIG)
        self.assertEqual(r["n_tasks"], 100)
        self.assertTrue(r["anchor_free"])
        self.assertGreaterEqual(r["checks_total"], 3600)

    def _tmp(self, mutate):
        d = Path(tempfile.mkdtemp())
        t, s, f, c = (json.loads(p.read_text(encoding="utf-8")) for p in (TASKS, SUITES, FREEZE, CONFIG))
        mutate(t, s, f, c)
        paths = []
        for name, obj in (("t", t), ("s", s), ("f", f), ("c", c)):
            p = d / f"{name}.json"
            p.write_text(json.dumps(obj), encoding="utf-8")
            paths.append(p)
        return paths

    def test_anchor_leak_rejected(self):
        p = self._tmp(lambda t, s, f, c: t[0].update(anchors=["assert f(1)==2"]))
        with self.assertRaises(ValueError):
            preflight11.check(*p)

    def test_config_drift_rejected(self):
        p = self._tmp(lambda t, s, f, c: c.update(bank_fingerprint="0" * 64))
        with self.assertRaises(ValueError):
            preflight11.check(*p)

    def test_suite_hash_rejected(self):
        p = self._tmp(lambda t, s, f, c: s[t[0]["id"]].update(suite_h="0" * 64))
        with self.assertRaises(ValueError):
            preflight11.check(*p)

    def test_public_answer_leak_rejected(self):
        p = self._tmp(lambda t, s, f, c: t[0].update(expected="REFERENCE"))
        with self.assertRaises(ValueError):
            preflight11.check(*p)

    def test_family_dup_rejected(self):
        p = self._tmp(lambda t, s, f, c: t[1].update(family=t[0]["family"]))
        with self.assertRaises(ValueError):
            preflight11.check(*p)


if __name__ == "__main__":
    unittest.main()
