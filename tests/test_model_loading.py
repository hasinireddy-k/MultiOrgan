import unittest
from unittest.mock import patch

from models import brain_model, liver_model, lung_model


class ModelLoadingTests(unittest.TestCase):
    def _assert_missing_checkpoint_skips_tensorflow_import(self, module_name, loader):
        loader.cache_clear()
        with patch(f"{module_name}.os.path.exists", return_value=False):
            with patch(
                "builtins.__import__",
                side_effect=AssertionError("TensorFlow should not load without weights"),
            ):
                model = loader()
        loader.cache_clear()
        self.assertIsNone(model)

    def test_brain_loader_skips_tensorflow_without_checkpoint(self):
        self._assert_missing_checkpoint_skips_tensorflow_import(
            "models.brain_model", brain_model._load_model
        )

    def test_lung_loader_skips_tensorflow_without_checkpoint(self):
        self._assert_missing_checkpoint_skips_tensorflow_import(
            "models.lung_model", lung_model._load_custom_model
        )

    def test_liver_loader_skips_tensorflow_without_checkpoint(self):
        self._assert_missing_checkpoint_skips_tensorflow_import(
            "models.liver_model", liver_model._load_custom_model
        )


if __name__ == "__main__":
    unittest.main()
