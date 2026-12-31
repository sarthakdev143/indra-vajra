"""011-S selector / metrics fixtures. No model, benchmark or device use."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src/vajra")]
import search


def cand(vector, unit=1, pp=1, pt=1, code="def f():\n    return 1\n", stop="eos",
         interface=True, public=True):
    return dict(code=code, stop=stop, interface_ok=interface, public_ok=public,
                vector=vector, unit_passed=unit, props_passed=pp, props_total=pt)


class Search(unittest.TestCase):
    def test_larger_cluster_wins(self):
        bank = [cand(["a"]), cand(["b"]), cand(["b"])]
        self.assertEqual(search.select(bank), 1)

    def test_unit_tests_weight(self):
        bank = [cand(["a"], unit=3), cand(["b"]), cand(["b"])]
        self.assertEqual(search.select(bank), 0)

    def test_property_violation_disqualifies(self):
        bank = [cand(["a"]), cand(["b"], pp=0), cand(["b"], pp=0)]
        self.assertEqual(search.select(bank), 0)

    def test_tie_prefers_greedy(self):
        bank = [cand(["a"]), cand(["b"])]
        self.assertEqual(search.select(bank), 0)

    def test_zero_property_tie_larger_cluster_wins(self):
        bank = [cand(["a"], unit=0, pp=0, pt=0), cand(["b"], unit=0, pp=0, pt=0),
                cand(["b"], unit=0, pp=0, pt=0)]
        self.assertEqual(search.select(bank), 1)

    def test_zero_property_equal_size_tie_prefers_greedy(self):
        bank = [cand(["a"], unit=0, pp=0, pt=0), cand(["b"], unit=0, pp=0, pt=0)]
        self.assertEqual(search.select(bank), 0)

    def test_property_score_dominates_size(self):
        bank = [cand(["a"], unit=1), cand(["b"], unit=0, pp=0, pt=0),
                cand(["b"], unit=0, pp=0, pt=0), cand(["b"], unit=0, pp=0, pt=0)]
        self.assertEqual(search.select(bank), 0)

    def test_trace_judge_tie_break(self):
        bank = [cand(["a"]), cand(["b"])]
        self.assertEqual(search.select(bank, trace_judge=lambda vecs: ["b"]), 1)

    def test_dict_vectors_cluster(self):
        bank = [cand([{"k": 1}]), cand([{"k": 2}]), cand([{"k": 2}])]
        self.assertEqual(search.select(bank), 1)

    def test_no_survivors_unsolved(self):
        bank = [cand(["a"], public=False), cand(["b"], interface=False)]
        self.assertIsNone(search.select(bank))

    def test_hard_filter_syntax(self):
        bank = [cand(["a"], code=""), cand(["b"])]
        self.assertEqual(search.select(bank), 1)

    def test_metrics_arithmetic(self):
        tasks = [dict(greedy=0, selected=1, grades=[False, True, False, False], k=4),
                 dict(greedy=0, selected=0, grades=[True, True, False, False], k=4),
                 dict(greedy=0, selected=None, grades=[False, False, False, False], k=4),
                 dict(greedy=0, selected=None, grades=[False, False, True, False], k=4)]
        m = search.metrics(tasks)
        self.assertEqual(m["G"], 25.0)
        self.assertEqual(m["C"], 75.0)
        self.assertEqual(m["S"], 50.0)
        self.assertEqual(m["headroom_pp"], 50.0)
        self.assertEqual(m["regret_pp"], 25.0)
        self.assertEqual(m["delivered_pp"], 25.0)


if __name__ == "__main__":
    unittest.main()
