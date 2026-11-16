"""Synthetic evidence combinations; these fixtures are not observations."""
import unittest

import numpy as np

from src.surfacewater import count_subcells, evidence_classes


class SurfacewaterTests(unittest.TestCase):
    def test_small_water_fraction_is_preserved(self):
        fine = np.zeros((6, 6), dtype=bool)
        fine[0, 0] = True
        np.testing.assert_array_equal(count_subcells(fine, 3), [[1, 0], [0, 0]])

    def test_subgrid_must_align(self):
        with self.assertRaises(ValueError):
            count_subcells(np.ones((4, 3), dtype=bool), 3)

    def test_evidence_disagreement_and_unknown_are_retained(self):
        terrain = np.array([[False, True, False, True, False, True, True]])
        water = np.array([[0, 0, 1, 1, 0, 0, 1]])
        coverage = np.array([[9, 9, 9, 9, 0, 8, 8]])
        state = np.ones(terrain.shape, dtype=bool)
        got = evidence_classes(terrain, water, coverage, state, 9)
        np.testing.assert_array_equal(got, [[0, 1, 2, 3, 4, 5, 3]])

    def test_outside_state_is_not_an_evidence_class(self):
        got = evidence_classes(np.array([[True]]), np.array([[255]]),
                               np.array([[255]]), np.array([[False]]), 9)
        self.assertEqual(int(got[0, 0]), 255)

    def test_water_cannot_exceed_valid_coverage(self):
        with self.assertRaises(ValueError):
            evidence_classes(np.array([[True]]), np.array([[2]]),
                             np.array([[1]]), np.array([[True]]), 9)


if __name__ == "__main__":
    unittest.main()
