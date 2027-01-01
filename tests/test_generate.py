"""011 coverage-generation pure helpers. No model, GPU, execution or device use."""
import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("generate", ROOT / "benchmarks/exp11/generate.py")
gen = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gen)

TPL = "{prompt}\n\ndef {entry}(x): # {signature}"
TASK = dict(prompt="Do the thing.", entry="solve", signature="a list")
STRATS = ["Contract-first.", "Decompose.", "Simple-correct.", "Boundary-check."]


class Generate(unittest.TestCase):
    def test_extract_strips_think_and_fences(self):
        raw = "<think>reasoning</think>\n```python\ndef solve(x):\n    return x\n```"
        self.assertEqual(gen.extract(raw), "def solve(x):\n    return x")

    def test_extract_unclosed_think(self):
        self.assertEqual(gen.extract("before<think>never ends"), "before")

    def test_render_plain(self):
        self.assertEqual(gen.render(TASK, tpl=TPL), "Do the thing.\n\ndef solve(x): # a list")

    def test_render_strategy_prefix(self):
        out = gen.render(TASK, strategy=2, tpl=TPL, strategies=STRATS)
        self.assertTrue(out.startswith("Simple-correct.\n\n"))
        self.assertIn("def solve(x):", out)

    def test_arm_requests_plain(self):
        self.assertEqual(gen.arm_requests(dict(samples=8)), [(None, 8)])

    def test_arm_requests_strategies_split_evenly(self):
        a = dict(samples=8, strategies=[0, 1, 2, 3])
        self.assertEqual(gen.arm_requests(a), [(0, 2), (1, 2), (2, 2), (3, 2)])
        b = dict(samples=4, strategies=[0, 1, 2, 3])
        self.assertEqual(gen.arm_requests(b), [(0, 1), (1, 1), (2, 1), (3, 1)])

    def test_arm_requests_uneven_rejected(self):
        with self.assertRaises(ValueError):
            gen.arm_requests(dict(samples=7, strategies=[0, 1, 2, 3]))


if __name__ == "__main__":
    unittest.main()
