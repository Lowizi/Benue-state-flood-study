"""Synthetic fixtures check processing rules; none are project observations."""
import unittest

import numpy as np
import pandas as pd

from src.hydroclimate import check_discharge_calendar, deaccumulate_era5, weighted_mean
from src.landcover_exposure import subcell_counts


class HydroclimateTests(unittest.TestCase):
    def test_era5_reset_and_midnight(self):
        times = pd.date_range("2022-01-01 23:00", periods=4, freq="h")
        raw = np.array([[[.012]], [[.014]], [[.001]], [[.004]]])
        got = deaccumulate_era5(raw, times)
        self.assertTrue(np.isnan(got[0, 0, 0]))
        np.testing.assert_allclose(got[1:, 0, 0], [.002, .001, .003])

    def test_era5_month_boundary_predecessor(self):
        raw = np.array([[[.019]], [[.002]]])
        times = pd.date_range("2022-02-01", periods=2, freq="h")
        got = deaccumulate_era5(raw, times, np.array([[.018]]), pd.Timestamp("2022-01-31 23:00"))
        np.testing.assert_allclose(got[:, 0, 0], [.001, .002])

    def test_missing_hour_is_not_differenced_across_gap(self):
        raw = np.array([[[.002]], [[.006]]])
        times = pd.to_datetime(["2022-01-01 02:00", "2022-01-01 04:00"])
        self.assertTrue(np.isnan(deaccumulate_era5(raw, times)).all())

    def test_area_mean_uses_fractional_area(self):
        got = weighted_mean(np.array([[[10., 20.], [999., 999.]]]), np.array([[3., 1.], [0., 0.]]))
        np.testing.assert_allclose(got, [12.5])

    def test_missing_positive_weight_not_silently_renormalized(self):
        got = weighted_mean(np.array([[10., np.nan]]), np.array([[1., 1.]]))
        self.assertTrue(np.isnan(got))

    def test_missing_zero_weight_is_ignored(self):
        got = weighted_mean(np.array([[10., np.nan]]), np.array([[1., 0.]]))
        self.assertEqual(float(got), 10.)

    def test_minority_landcover_preserved(self):
        grid = np.full((6, 6), 40, dtype="uint8")
        grid[0, 0] = 90
        built = subcell_counts(grid, 90, 3)
        crops = subcell_counts(grid, 40, 3)
        self.assertEqual(int(built[0, 0]), 1)
        np.testing.assert_array_equal(built + crops, np.full((2, 2), 9))

    def test_only_documented_discharge_gap_is_accepted(self):
        expected = pd.date_range("2024-12-29", "2024-12-31")
        available = expected[:-1]
        missing = check_discharge_calendar(available, expected, ["2024-12-31"])
        self.assertEqual(missing.strftime("%Y-%m-%d").tolist(), ["2024-12-31"])
        with self.assertRaises(ValueError):
            check_discharge_calendar(available, expected)

    def test_duplicate_discharge_dates_are_rejected(self):
        expected = pd.date_range("2022-01-01", periods=2)
        with self.assertRaises(ValueError):
            check_discharge_calendar([expected[0], expected[0], expected[1]], expected)


if __name__ == "__main__":
    unittest.main()
