"""Synthetic presentation-geometry checks; these are not flood observations."""
import unittest

import matplotlib.pyplot as plt
import numpy as np
from mpl_toolkits.mplot3d import proj3d
from rasterio.transform import from_origin

from src.make_3d_gif import cell_vertices, projected_north_direction


class PresentationTests(unittest.TestCase):
    def test_water_cells_use_exact_grid_corners(self):
        transform = from_origin(1000, 2000, 90, 90)
        vertices = cell_vertices(transform, np.array([1]), np.array([2]), 1, 1,
                                 np.array([123.]), 1000, 1000)
        np.testing.assert_allclose(vertices[0, :, :2],
                                   [[0.18, 0.91], [0.27, 0.91], [0.27, 0.82], [0.18, 0.82]])
        np.testing.assert_allclose(vertices[0, :, 2], 123.)

    def test_north_arrow_matches_camera_projection(self):
        fig = plt.figure(figsize=(8, 4))
        try:
            ax = fig.add_subplot(projection="3d")
            ax.set_xlim(0, 60)
            ax.set_ylim(0, 50)
            ax.set_zlim(0, 500)
            ax.set_proj_type("ortho")
            ax.view_init(elev=45, azim=-58)
            origin = np.array([30., 25., 100.])
            vector = np.array([0.001, 1.1])
            got = projected_north_direction(ax, origin, vector)
            expected_points = np.array([origin, origin + [vector[0], vector[1], 0.]])
            x, y, _ = proj3d.proj_transform(*expected_points.T, ax.get_proj())
            pixels = ax.transData.transform(np.column_stack([x, y]))
            expected = pixels[1] - pixels[0]
            expected /= np.linalg.norm(expected)
            np.testing.assert_allclose(got, expected)
            self.assertAlmostEqual(float(np.linalg.norm(got)), 1.)
            ax.view_init(elev=45, azim=-53)
            changed = projected_north_direction(ax, origin, vector)
            self.assertGreater(float(np.linalg.norm(changed - got)), 0.01)
        finally:
            plt.close(fig)


if __name__ == "__main__":
    unittest.main()
