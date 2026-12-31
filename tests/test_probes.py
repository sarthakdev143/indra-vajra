"""011-S probe/property fixtures. No model, benchmark, execution or device use."""
from pathlib import Path
import random
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src/vajra")]
import probes
import search
import bank


def task(family="dedup_sorted"):
    return next(t for t in bank.build_bank()["tasks"] if t["family"] == family)


class Probes(unittest.TestCase):
    def test_properties_bound_to_spec(self):
        kws = [kw for kw, _ in probes.properties_for(task("dedup_sorted"))]
        self.assertIn("distinct", kws)
        self.assertIn("ascending", kws)

    def test_properties_type_guarded(self):
        for kw, fn in probes.properties_for(task("sum_list")):
            self.assertFalse(fn(5, 14))
        rev = dict(probes.properties_for(task("reverse")))["reversed"]
        self.assertTrue(rev([1, 2], [2, 1]))

    def test_spec_props_match_derivation(self):
        self.assertEqual(probes.SPEC_PROPS, probes.derive_spec_props())

    def test_preserv_dropped_where_semantically_invalid(self):
        for fam in ("rot13", "title_case", "group_lengths", "group_parity",
                    "partition_parity", "stable_sort"):
            kws = [kw for kw, _ in probes.properties_for(task(fam))]
            self.assertNotIn("preserv", kws)

    def test_declarations_hold_on_reference(self):
        # Semantic validity gate (not the binding decision): declared properties must hold for
        # the reference on suite inputs too. Binding decisions use only independent authoring
        # inputs + public probes (derive_spec_props), never acceptance inputs.
        for fam in bank.FAMILIES:
            t = task(fam["family"])
            inputs = list(fam["boundary"]) + fam["gen"](random.Random(41090)) \
                + probes.probe_inputs(t)
            for kw, fn in probes.properties_for(t):
                for i in inputs:
                    self.assertTrue(fn(i, fam["ref"](i)), (fam["family"], kw))

    def test_authoring_inputs_disjoint_from_suite(self):
        for fam in bank.FAMILIES:
            authoring = fam["gen"](random.Random(431090))
            suite = fam["gen"](random.Random(41090))
            self.assertNotEqual(authoring, suite, fam["family"])

    def test_unknown_family_keeps_prose_binding(self):
        t = dict(prompt="Return the input list reversed.", family="synthetic_unknown")
        self.assertIn("reversed", [kw for kw, _ in probes.properties_for(t)])

    def test_properties_total_over_all_families(self):
        for fam in bank.FAMILIES:
            t = next(x for x in bank.build_bank()["tasks"] if x["family"] == fam["family"])
            inputs = probes.probe_inputs(t)
            for kw, fn in probes.properties_for(t):
                for i in inputs:
                    fn(i, fam["ref"](i))

    def test_probe_inputs_distinct_from_suite(self):
        t = task("dedup_order")
        pi = probes.probe_inputs(t)
        self.assertEqual(len(pi), 12)
        self.assertEqual(pi, probes.probe_inputs(t))
        suite_inputs = [c["input"] for c in bank.build_task(
            next(f for f in bank.FAMILIES if f["family"] == "dedup_order"))["checks"]]
        self.assertNotEqual(pi, suite_inputs[:12])

    def test_candidate_records_feed_selector(self):
        meta = [dict(code="c0", stop="eos", interface_ok=True, public_ok=True),
                dict(code="c1", stop="eos", interface_ok=True, public_ok=True),
                dict(code="c2", stop="eos", interface_ok=True, public_ok=True)]
        vectors = [["a"], ["b"], ["b"]]
        pp = [[False], [True], [True]]
        recs = probes.candidate_records(meta, vectors, pp)
        self.assertEqual(search.select(recs), 1)

    def test_count_mismatch_rejected(self):
        with self.assertRaises(ValueError):
            probes.candidate_records([dict(code="c", stop="eos", interface_ok=True, public_ok=True)],
                                     [], [])


if __name__ == "__main__":
    unittest.main()
