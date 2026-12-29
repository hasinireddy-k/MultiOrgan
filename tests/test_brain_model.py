import unittest
from unittest.mock import patch

from models.brain_model import predict_brain_tumor


class PredictBrainTumorTests(unittest.TestCase):
    def test_reuses_precomputed_tumor_burden_without_reloading_volume(self):
        with patch("models.brain_model._load_model", return_value=None):
            with patch(
                "models.brain_model.load_brain_volume",
                side_effect=AssertionError("volume should be reused"),
            ):
                result = predict_brain_tumor("unused", tumor_percent=1.0)

        self.assertEqual(result[:2], ("Tumor Detected", 63.0))
        self.assertIn("heuristic", result[2].lower())


if __name__ == "__main__":
    unittest.main()
