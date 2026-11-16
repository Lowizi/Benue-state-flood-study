"""Synthetic ward fixtures; no real neighbourhood figures are fabricated."""
import unittest

import numpy as np
from rasterio.transform import from_origin
from shapely.geometry import box

from src.makurdi_exposure import partition_ward_grid, summarize_ward_levels


class MakurdiExposureTests(unittest.TestCase):
    def test_gap_overlap_and_outside_scope_are_not_assigned_to_wards(self):
        scope = np.array([[True, True, True, True, False]])
        transform = from_origin(0, 1, 1, 1)
        wards = [box(0, 0, 2, 1), box(1, 0, 3, 1), box(4, 0, 5, 1)]
        zones, coverage = partition_ward_grid(scope, wards, transform)
        np.testing.assert_array_equal(coverage, [[1, 2, 1, 0, 1]])
        np.testing.assert_array_equal(zones, [[1, 5, 2, 4, 0]])

    def test_population_reconciles_without_neighbouring_lga_counts(self):
        zones = np.array([[1, 2, 3, 4, 0]], dtype="uint16")
        population = np.array([[10., 20., 3., 4., 9999.]])
        hand = np.array([[0., 1., 2., 3., 0.]])
        result = summarize_ward_levels(hand, population, zones, np.ones_like(hand, dtype=bool), 2, [0, 1, 2, 3])
        self.assertEqual(float(result[3.]["population"].sum()), 37.)
        np.testing.assert_allclose(result[3.]["population"], [0., 10., 20., 3., 4.])
        self.assertEqual(float(result[0.]["population"].sum()), 10.)
        self.assertEqual(int(result[3.]["cells"].sum()), 4)


if __name__ == "__main__":
    unittest.main()
