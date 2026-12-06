import unittest

import numpy as np

from aerodynamics.flow2d.mapping import map_side_mask


class SideMappingTests(unittest.TestCase):
    def setUp(self):
        self.mask = np.zeros((40, 60), bool)
        self.mask[8:28, 10:42] = True
        self.mask[12:24, 14:36] = False
        self.options = dict(facing="LEFT", h_m=.02, upstream_m=.06,
                            downstream_m=.10, transverse_m=.04)

    def mapped(self, mask=None, **changes):
        return map_side_mask(self.mask if mask is None else mask, .01,
                             **(self.options | changes))

    def test_holes_isotropic_padding_and_inverse(self):
        result = self.mapped()
        self.assertEqual(result.solid.shape, (14, 24))
        self.assertEqual(result.transform.padding_cells, (3, 5, 2))
        self.assertEqual(result.h_m, .02)
        self.assertEqual(result.diagnostics.source_holes, 1)
        self.assertEqual(result.diagnostics.grid_holes, 1)
        self.assertFalse(result.diagnostics.topology_changed)
        self.assertAlmostEqual(result.diagnostics.changed_solid_area_m2, 0)
        self.assertFalse(result.solid[:2].any())
        self.assertFalse(result.solid[-2:].any())
        self.assertFalse(result.solid[:, :3].any())
        self.assertFalse(result.solid[:, -5:].any())
        p = np.array([[10., 8.], [14., 12.], [36.5, 25.5]])
        grid = result.transform.image_to_grid(p)
        np.testing.assert_allclose(result.transform.grid_to_image(grid), p)
        delta = result.transform.image_to_grid(np.array([[12., 8.], [10., 10.]])) - grid[0]
        np.testing.assert_allclose(delta, [[1, 0], [0, 1]])

    def test_facing_right_matches_normalized_left(self):
        self.mask[6:8, 10:14] = True
        left = self.mapped()
        right = self.mapped(self.mask[:, ::-1], facing="RIGHT")
        np.testing.assert_array_equal(left.solid, right.solid)
        self.assertTrue(right.transform.mirrored)
        points = np.array([[49., 8.], [45., 12.]])
        np.testing.assert_allclose(right.transform.grid_to_image(
            right.transform.image_to_grid(points)), points)
        self.assertLess(right.transform.image_to_grid(points)[0, 0],
                        right.transform.image_to_grid(points)[1, 0])

    def test_thin_solid_retained_and_loss_of_subcell_hole_reported(self):
        mask = np.zeros((40, 60), bool)
        mask[10:30, 10:40] = True
        mask[13, 13] = False
        mask[8:10, 10] = True  # one-pixel tube survives occupancy
        result = self.mapped(mask, h_m=.04)
        self.assertTrue(result.solid[result.transform.padding_cells[2],
                                     result.transform.padding_cells[0]])
        self.assertEqual(result.diagnostics.source_holes, 1)
        self.assertEqual(result.diagnostics.grid_holes, 0)
        self.assertTrue(result.diagnostics.topology_changed)
        self.assertGreater(result.diagnostics.changed_solid_area_m2, 0)
        self.assertIn("topology_changed_refine_grid", result.diagnostics.warnings)

    def test_disconnected_parts_merge_reported(self):
        mask = np.zeros((40, 60), bool)
        mask[10:20, 10] = True
        mask[10:20, 12] = True
        result = self.mapped(mask, h_m=.04)
        self.assertEqual(result.diagnostics.source_components, 2)
        self.assertEqual(result.diagnostics.grid_components, 1)
        self.assertTrue(result.diagnostics.topology_changed)

    def test_requested_spacing_and_padding_round_up_without_distortion(self):
        result = self.mapped(h_m=.021, upstream_m=.061, downstream_m=.101)
        self.assertEqual(result.h_m, .03)
        self.assertEqual(result.transform.pixels_per_cell, 3)
        self.assertEqual(result.transform.padding_cells, (3, 4, 2))
        self.assertFalse(result.solid[0].any())
        self.assertFalse(result.solid[-1].any())
        self.assertFalse(result.solid[:, 0].any())
        self.assertFalse(result.solid[:, -1].any())
        self.assertAlmostEqual(result.domain_xy_m[1], result.solid.shape[1]*.03)
        self.assertAlmostEqual(result.domain_xy_m[2], -result.solid.shape[0]*.03)

    def test_invalid_and_clipped_rejected_not_padded_away(self):
        for changes in (dict(clipped=True), dict(facing="UNKNOWN"),
                        dict(view_mode="FRONT"), dict(h_m=0),
                        dict(h_m=float("nan")), dict(upstream_m=0),
                        dict(downstream_m=-1), dict(transverse_m=float("inf")),
                        dict(h_m=True), dict(upstream_m=1e300)):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.mapped(**changes)
        for scale in (0, float("nan"), 1e200, 1e-200, 10**500, 1j, "0.01", True):
            with self.subTest(scale=scale), self.assertRaises(ValueError):
                map_side_mask(self.mask, scale, **self.options)
        for mask in (np.zeros((4, 60), bool), np.zeros((40, 60), bool),
                     self.mask.astype(np.uint8), np.zeros((40, 60, 1), bool)):
            with self.subTest(shape=mask.shape), self.assertRaises(ValueError):
                self.mapped(mask)
        for y, x in ((0, 20), (39, 20), (20, 0), (20, 59)):
            mask = self.mask.copy()
            mask[y, x] = True
            with self.assertRaises(ValueError):
                self.mapped(mask)
        with self.assertRaises(ValueError):
            self.mapped(h_m=.01, upstream_m=10, downstream_m=10, transverse_m=10)


if __name__ == "__main__":
    unittest.main()
