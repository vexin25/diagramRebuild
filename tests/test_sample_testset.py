"""S02.2 sampling helpers.   .venv/bin/python -m unittest discover -s tests -t ."""
import unittest

from data_pipeline.sample_testset import excluded_by, ir_size, largest_remainder, stratum_of, tertile_cuts
from src.common.config import load_config

STRATA = load_config("configs/testset.yaml")["testset"]["strata"]


class TestSampling(unittest.TestCase):
    def test_quota_sums_to_1000(self):
        cfg = load_config("configs/testset.yaml")
        self.assertEqual(sum(cfg["testset"]["quota"].values()), 1000)
        self.assertEqual(cfg["seed"], 2026)  # inherited from default.yaml

    def test_largest_remainder(self):
        self.assertEqual(largest_remainder(130, [0.4, 0.4, 0.2]), [52, 52, 26])
        self.assertEqual(largest_remainder(21, [0.4, 0.4, 0.2]), [9, 8, 4])
        self.assertEqual(sum(largest_remainder(33, [44, 44, 22])), 33)

    def test_strata(self):
        self.assertEqual([stratum_of(n, STRATA) for n in (1, 5, 6, 10, 11, 40)],
                         ["small", "small", "medium", "medium", "large", "large"])

    def test_size_measures(self):
        bar = {"categories": ["a", "b", "c"], "series": [{"values": [1, 2, 3]}, {"values": [1, 2, 3]}]}
        self.assertEqual(ir_size(bar, "bars"), 6)
        arch = {"groups": [{}, {}], "components": [{}, {}, {}]}
        self.assertEqual(ir_size(arch, "groups+components"), 5)
        line = {"series": [{"points": [{"x": "1"}, {"x": "2"}]}, {"points": [{"x": "2"}, {"x": "3"}]}]}
        self.assertEqual(ir_size(line, "points"), 3)

    def test_tertile_cuts(self):
        self.assertEqual(tertile_cuts(list(range(1, 10))), [3, 6])
        self.assertEqual(tertile_cuts([4] * 8 + [9]), [4, 4])  # ties: medium cannot exist
        self.assertIsNone(tertile_cuts([1, 2]))
        self.assertEqual([stratum_of(n, STRATA, [3, 6]) for n in (3, 4, 6, 7)], ["small", "medium", "medium", "large"])

    def test_architecture_component_rule(self):
        rule = {"max_components": 30}
        self.assertEqual(excluded_by({"components": [{}] * 30}, rule), "")
        self.assertIn("31 > 30", excluded_by({"components": [{}] * 31}, rule))

    def test_config_override(self):
        cfg = load_config("configs/testset.yaml", ["seed=7", "testset.per_course_max=4"])
        self.assertEqual((cfg["seed"], cfg["testset"]["per_course_max"]), (7, 4))


if __name__ == "__main__":
    unittest.main()
