import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import covariance_test
import measurement_error


class MeasurementErrorTests(unittest.TestCase):
    def test_confusion_matrix_columns_are_probabilities(self):
        matrix = measurement_error.confusion(0.82, 0.93)
        self.assertTrue(np.allclose(matrix.sum(axis=0), 1.0))
        self.assertTrue(np.all(matrix >= 0))

    def test_exact_channel_leaves_joint_table_unchanged(self):
        x = np.array([0, 0, 1, 1] * 50)
        y = np.array([0, 1, 0, 1] * 50)
        observed = measurement_error.joint_tensor([x, y])
        recovered = measurement_error.reconstruct_latent(
            observed, [measurement_error.confusion(1, 1)] * 2)
        self.assertTrue(np.allclose(observed, recovered))

    def test_covariance_test_recognizes_independent_balanced_table(self):
        x = np.array([0, 0, 1, 1] * 250)
        y = np.array([0, 1, 0, 1] * 250)
        result = covariance_test.ci_test([x, y], [(1.0, 1.0)] * 2)
        self.assertTrue(result["feasible"])
        self.assertGreater(result["p_value"], 0.99)


if __name__ == "__main__":
    unittest.main()
