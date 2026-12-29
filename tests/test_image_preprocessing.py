import os
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

from scan_processing.image_preprocessing import load_grayscale_volume


class IdentityClahe:
    def apply(self, image):
        return image


class GrayscaleVolumeTests(unittest.TestCase):
    def test_parallel_loading_preserves_natural_slice_order(self):
        with tempfile.TemporaryDirectory() as folder:
            for filename in ("slice_2.png", "slice_10.png"):
                with open(os.path.join(folder, filename), "wb"):
                    pass

            def read_image(path, mode):
                value = 20 if "slice_2.png" in path else 220
                return np.full((4, 4), value, dtype=np.uint8)

            with patch(
                "scan_processing.image_preprocessing.cv2.imread",
                side_effect=read_image,
            ):
                with patch(
                    "scan_processing.image_preprocessing.resize_preserving_aspect",
                    side_effect=lambda image: image,
                ):
                    with patch(
                        "scan_processing.image_preprocessing.cv2.GaussianBlur",
                        side_effect=lambda image, *args: image,
                    ):
                        with patch(
                            "scan_processing.image_preprocessing.cv2.createCLAHE",
                            return_value=IdentityClahe(),
                        ):
                            with patch(
                                "scan_processing.image_preprocessing.gaussian_filter",
                                side_effect=lambda volume, sigma: volume,
                            ):
                                volume = load_grayscale_volume(
                                    folder,
                                    clahe_clip=2.0,
                                    empty_message="empty",
                                )

        self.assertEqual(volume.shape, (2, 4, 4))
        self.assertLess(float(volume[0].mean()), float(volume[1].mean()))


if __name__ == "__main__":
    unittest.main()
