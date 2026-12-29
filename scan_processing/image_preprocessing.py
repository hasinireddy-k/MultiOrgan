import os
import re
import threading
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np
from scipy.ndimage import gaussian_filter

VALID_EXTENSIONS = (".png", ".jpg", ".jpeg")
TARGET_SLICE_SIZE = 192


def _natural_sort_key(value):
    """Sort numbered scan names in slice order (1, 2, ... 10)."""
    parts = re.split(r"(\d+)", os.path.basename(value))
    return tuple(int(part) if part.isdigit() else part.casefold() for part in parts)


def iter_scan_paths(folder_path):
    if not os.path.isdir(folder_path):
        return []
    names = [
        name for name in os.listdir(folder_path)
        if name.lower().endswith(VALID_EXTENSIONS)
    ]
    names.sort(key=_natural_sort_key)
    return [os.path.join(folder_path, name) for name in names]


def resize_preserving_aspect(image, size=TARGET_SLICE_SIZE):
    """Fit a slice inside a square canvas without stretching the anatomy."""
    height, width = image.shape[:2]
    if height < 1 or width < 1:
        raise ValueError("Scan slice has invalid dimensions.")

    scale = min(size / width, size / height)
    out_width = max(1, int(round(width * scale)))
    out_height = max(1, int(round(height * scale)))
    interpolation = cv2.INTER_AREA if scale < 1 else cv2.INTER_LINEAR
    resized = cv2.resize(image, (out_width, out_height), interpolation=interpolation)

    canvas_shape = (size, size) + image.shape[2:]
    canvas = np.zeros(canvas_shape, dtype=resized.dtype)
    x_offset = (size - out_width) // 2
    y_offset = (size - out_height) // 2
    canvas[y_offset:y_offset + out_height, x_offset:x_offset + out_width] = resized
    return canvas


def preprocess_image(image_path):
    image = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
    if image is None:
        raise ValueError(f"Unable to read scan image: {os.path.basename(image_path)}")
    image = resize_preserving_aspect(image, size=128)
    image = image.astype(np.float32) / 255.0
    return image


def load_grayscale_volume(slice_folder, clahe_clip, empty_message):
    paths = iter_scan_paths(slice_folder)
    if not paths:
        raise ValueError(empty_message)

    worker_state = threading.local()

    def load_slice(image_path):
        image = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
        if image is None:
            return None

        image = resize_preserving_aspect(image)
        image = cv2.GaussianBlur(image, (3, 3), 0)
        clahe = getattr(worker_state, "clahe", None)
        if clahe is None:
            clahe = cv2.createCLAHE(clipLimit=clahe_clip, tileGridSize=(8, 8))
            worker_state.clahe = clahe
        return clahe.apply(image)

    with ThreadPoolExecutor(max_workers=min(4, len(paths))) as executor:
        slices = [image for image in executor.map(load_slice, paths) if image is not None]

    if not slices:
        raise ValueError(empty_message)

    volume = np.stack(slices, axis=0).astype(np.float32)
    volume = (volume - np.min(volume)) / (np.max(volume) - np.min(volume) + 1e-8)
    return gaussian_filter(volume, sigma=(0.8, 1.0, 1.0))
