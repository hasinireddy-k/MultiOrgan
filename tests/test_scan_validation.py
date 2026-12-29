import os
import tempfile
import unittest
from unittest.mock import patch

import cv2
import numpy as np

from scan_processing.scan_validation import validate_scan_folder


class ValidateScanFolderTests(unittest.TestCase):
    def test_rejects_missing_folder(self):
        with tempfile.TemporaryDirectory() as parent:
            missing_folder = os.path.join(parent, "missing")
            is_valid, message = validate_scan_folder(missing_folder, "heart")

        self.assertFalse(is_valid)
        self.assertIn("does not exist", message)

    def test_rejects_unsupported_organ(self):
        with tempfile.TemporaryDirectory() as folder:
            is_valid, message = validate_scan_folder(folder, "kidney")

        self.assertFalse(is_valid)
        self.assertIn("Unsupported scan type", message)

    def test_rejects_folder_without_scan_images(self):
        with tempfile.TemporaryDirectory() as folder:
            is_valid, message = validate_scan_folder(folder, "heart")

        self.assertFalse(is_valid)
        self.assertIn("No PNG or JPG", message)

    def test_rejects_corrupt_scan_images(self):
        with tempfile.TemporaryDirectory() as folder:
            with open(os.path.join(folder, "corrupt.png"), "wb") as image_file:
                image_file.write(b"not an image")

            is_valid, message = validate_scan_folder(folder, "heart")

        self.assertFalse(is_valid)
        self.assertIn("No readable scan images", message)

    def test_accepts_readable_scans_without_pixel_shape_organ_detection(self):
        with tempfile.TemporaryDirectory() as folder:
            image_path = os.path.join(folder, "scan.png")
            cv2.imwrite(image_path, np.zeros((32, 32), dtype=np.uint8))
            is_valid, message = validate_scan_folder(folder, "heart")

        self.assertTrue(is_valid)
        self.assertEqual(message, "")

    def test_allows_ambiguous_scan_type(self):
        with tempfile.TemporaryDirectory() as folder:
            image_path = os.path.join(folder, "scan.png")
            cv2.imwrite(image_path, np.zeros((32, 32), dtype=np.uint8))
            with patch(
                "scan_processing.scan_validation.detect_scan_type",
                return_value=("unknown", 0.0),
            ):
                is_valid, message = validate_scan_folder(folder, "heart")

        self.assertTrue(is_valid)
        self.assertEqual(message, "")

    def test_allows_confident_expected_organ(self):
        with tempfile.TemporaryDirectory() as folder:
            image_path = os.path.join(folder, "scan.png")
            cv2.imwrite(image_path, np.zeros((32, 32), dtype=np.uint8))
            with patch(
                "scan_processing.scan_validation.detect_scan_type",
                return_value=("heart", 0.9),
            ):
                is_valid, message = validate_scan_folder(folder, "heart")

        self.assertTrue(is_valid)
        self.assertEqual(message, "")


if __name__ == "__main__":
    unittest.main()
