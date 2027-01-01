"""Tests for check_readme.py (run: python -m unittest discover -s sim -p 'test_*.py')."""

import copy
import io
import json
import os
import unittest
from contextlib import redirect_stdout
from unittest import mock

import check_readme

with open(os.path.join(check_readme.ROOT, "docs", "results.json"), encoding="utf-8") as f:
    RESULTS = json.load(f)


class ExpectedCellsTest(unittest.TestCase):
    def test_committed_readme_matches_results(self):
        self.assertEqual(check_readme.main(), 0)

    def test_negative_upper_limit_keeps_its_sign(self):
        r = copy.deepcopy(RESULTS)
        r["SeismoPulse_SCG_PTT/two_point"]["LoA_mmHg"] = [-4.25, -1.2]
        loa_row = [c for c in check_readme.expected_cells(r) if "mmHg |" in c and " to " in c][0]
        self.assertIn("−4.2 to −1.2 mmHg", loa_row)
        self.assertNotIn("+−", loa_row)

    def test_positive_upper_limit_gets_a_plus(self):
        r = copy.deepcopy(RESULTS)
        r["SeismoPulse_SCG_PTT/two_point"]["LoA_mmHg"] = [-3.0, 2.5]
        loa_row = [c for c in check_readme.expected_cells(r) if " to " in c][0]
        self.assertIn("−3.0 to +2.5 mmHg", loa_row)

    def test_changed_number_is_reported(self):
        r = copy.deepcopy(RESULTS)
        r["beats_detected"] = r["beats_detected"] - 1
        with open(os.path.join(check_readme.ROOT, "README.md"), encoding="utf-8") as f:
            readme = f.read()
        missing = [c for c in check_readme.expected_cells(r) if c not in readme]
        self.assertEqual(len(missing), 1)
        self.assertIn(str(r["beats_detected"]), missing[0])

    def test_true_map_range_is_checked(self):
        r = copy.deepcopy(RESULTS)
        r["MAP_range_true"] = [80.2, 120.0]
        cells = check_readme.expected_cells(r)
        self.assertIn("MAP ranges from 80 to 120 mmHg", cells)

    def test_halves_round_up_like_the_readme(self):
        # 114.5 ms is written "115" in the README; Python's format gives "114".
        self.assertEqual(check_readme.whole(114.5), "115")
        self.assertEqual(check_readme.whole(86.5), "87")
        self.assertEqual(check_readme.whole(-55.0), "-55")

    def test_pep_range_and_population_slope_are_checked(self):
        r = copy.deepcopy(RESULTS)
        r["PEP_range_ms"] = [70.0, 120.4]
        r["SeismoPulse_SCG_PTT/one_point"]["slope_b"] = -60.0
        cells = check_readme.expected_cells(r)
        self.assertIn("PEP that varies from 70 to 120 ms", cells)
        self.assertIn("population slope (−60)", cells)

    def test_missing_results_entry_is_reported_not_raised(self):
        r = copy.deepcopy(RESULTS)
        del r["ECG_style_PAT/one_point"]
        out = io.StringIO()
        with mock.patch("json.load", return_value=r), redirect_stdout(out):
            self.assertEqual(check_readme.main(), 1)
        self.assertIn("'ECG_style_PAT/one_point'", out.getvalue())
        self.assertIn("seismopulse_sim.py", out.getvalue())


if __name__ == "__main__":
    unittest.main()
