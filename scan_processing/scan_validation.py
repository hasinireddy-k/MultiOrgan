import os

import os

import cv2
import numpy as np
from scan_processing.image_preprocessing import iter_scan_paths

def _iter_image_paths(folder_path):
    return iter_scan_paths(folder_path)


def _sample_even(paths, max_count=16):
    if len(paths) <= max_count:
        return paths
    idx = np.linspace(0, len(paths) - 1, max_count, dtype=int)
    return [paths[i] for i in idx]


def _safe_corr(a, b):
    if a.ndim == b.ndim and a.ndim >= 2:
        shared_shape = tuple(min(x, y) for x, y in zip(a.shape, b.shape))
        slices = tuple(slice(0, size) for size in shared_shape)
        a = a[slices]
        b = b[slices]
    a = a.reshape(-1).astype(np.float32)
    b = b.reshape(-1).astype(np.float32)
    shared_len = min(a.size, b.size)
    if shared_len == 0:
        return 0.0
    a = a[:shared_len]
    b = b[:shared_len]
    if np.std(a) < 1e-6 or np.std(b) < 1e-6:
        return 0.0
    c = np.corrcoef(a, b)[0, 1]
    if np.isnan(c):
        return 0.0
    return float(np.clip(c, -1.0, 1.0))


def _largest_component(mask):
    mask_uint = (mask.astype(np.uint8) * 255)
    contours, _ = cv2.findContours(mask_uint, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return None
    return max(contours, key=cv2.contourArea)


def _circularity(contour):
    area = float(cv2.contourArea(contour))
    peri = float(cv2.arcLength(contour, True))
    if peri <= 1e-6:
        return 0.0
    return float(np.clip((4.0 * np.pi * area) / (peri * peri), 0.0, 1.0))


def _brain_heart_scores(gray):
    gray = cv2.resize(gray, (256, 256))
    img = gray.astype(np.float32) / 255.0

    h, w = img.shape
    m0, m1 = int(h * 0.2), int(h * 0.8)
    n0, n1 = int(w * 0.2), int(w * 0.8)
    mid = img[m0:m1, n0:n1]

    flipped = np.fliplr(mid)
    symmetry = (_safe_corr(mid, flipped) + 1.0) / 2.0

    _, otsu = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    otsu_mid = otsu[m0:m1, n0:n1] > 0
    contour = _largest_component(otsu_mid)
    circ = _circularity(contour) if contour is not None else 0.0

    ring = np.zeros_like(img, dtype=np.uint8)
    bw = 14
    ring[:bw, :] = 1
    ring[-bw:, :] = 1
    ring[:, :bw] = 1
    ring[:, -bw:] = 1
    edge_bright = float(np.mean(img[ring == 1] > 0.62))

    dark_mask = (mid < 0.18).astype(np.uint8)
    num_labels, labels, stats, _ = cv2.connectedComponentsWithStats(dark_mask, connectivity=8)
    large_dark = 0
    min_area = int(0.01 * dark_mask.size)
    for i in range(1, num_labels):
        if stats[i, cv2.CC_STAT_AREA] >= min_area:
            large_dark += 1
    lung_like = 1.0 if large_dark >= 2 else 0.0

    brain_score = 0.55 * symmetry + 0.35 * circ + 0.1 * edge_bright
    heart_score = (
        0.62 * (1.0 - symmetry)
        + 0.38 * (1.0 - circ)
        + 0.12 * (1.0 - edge_bright)
        + 0.05 * lung_like
    )
    return float(brain_score), float(heart_score)


def _four_organ_scores(gray):
    gray = cv2.resize(gray, (256, 256))
    img = gray.astype(np.float32) / 255.0

    h, w = img.shape
    y0, y1 = int(h * 0.18), int(h * 0.82)
    x0, x1 = int(w * 0.18), int(w * 0.82)
    mid = img[y0:y1, x0:x1]

    half_width = mid.shape[1] // 2
    left = mid[:, :half_width]
    right = np.fliplr(mid[:, mid.shape[1] - half_width :])
    symmetry = (_safe_corr(left, right) + 1.0) / 2.0

    _, otsu = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    otsu_mid = otsu[y0:y1, x0:x1] > 0
    contour = _largest_component(otsu_mid)
    circ = _circularity(contour) if contour is not None else 0.0

    dark_mask = (mid < 0.22).astype(np.uint8)
    num_labels, labels, stats, _ = cv2.connectedComponentsWithStats(dark_mask, connectivity=8)
    dark_components = []
    min_area = int(0.012 * dark_mask.size)
    for i in range(1, num_labels):
        area = int(stats[i, cv2.CC_STAT_AREA])
        if area >= min_area:
            dark_components.append(area)
    dark_components.sort(reverse=True)
    paired_dark = float(min(1.0, len(dark_components) / 2.0))

    bright_ratio = float(np.mean(mid > 0.68))
    hotspot_ratio = float(np.mean(mid > 0.82))
    texture = float(np.std(mid))
    center_window = mid[mid.shape[0] // 4 : (mid.shape[0] * 3) // 4, mid.shape[1] // 4 : (mid.shape[1] * 3) // 4]
    center_bright = float(np.mean(center_window > 0.58)) if center_window.size else 0.0
    center_hotspot = float(np.mean(center_window > 0.76)) if center_window.size else 0.0

    upper = mid[: mid.shape[0] // 2, :]
    lower = mid[mid.shape[0] // 2 :, :]
    vertical_balance = float(np.clip(1.0 - abs(np.mean(upper) - np.mean(lower)) * 3.0, 0.0, 1.0))

    left_mass = float(np.mean(left > 0.55))
    right_mass = float(np.mean(np.fliplr(right) > 0.55))
    lateral_asymmetry = float(np.clip(abs(left_mass - right_mass) * 3.0, 0.0, 1.0))

    brain_score = 0.50 * symmetry + 0.30 * circ + 0.10 * vertical_balance + 0.10 * (1.0 - paired_dark)
    heart_score = (
        0.28 * (1.0 - symmetry)
        + 0.18 * (1.0 - circ)
        + 0.16 * bright_ratio
        + 0.14 * vertical_balance
        + 0.16 * center_bright
        + 0.08 * center_hotspot
    )
    lung_score = (
        0.34 * paired_dark
        + 0.26 * symmetry
        + 0.12 * (1.0 - hotspot_ratio)
        + 0.10 * texture
        + 0.10 * (1.0 - center_bright)
        + 0.08 * (1.0 - center_hotspot)
    )
    liver_score = 0.35 * lateral_asymmetry + 0.25 * bright_ratio + 0.20 * hotspot_ratio + 0.20 * (1.0 - symmetry)

    return {
        "brain": float(np.clip(brain_score, 0.0, 1.0)),
        "heart": float(np.clip(heart_score, 0.0, 1.0)),
        "lung": float(np.clip(lung_score, 0.0, 1.0)),
        "liver": float(np.clip(liver_score, 0.0, 1.0)),
    }


def detect_scan_type(folder_path):
    if not os.path.isdir(folder_path):
        return "unknown", 0.0

    paths = _iter_image_paths(folder_path)
    if not paths:
        return "unknown", 0.0

    organ_scores = {
        "brain": [],
        "heart": [],
        "lung": [],
        "liver": [],
    }
    for p in _sample_even(paths):
        img = cv2.imread(p, cv2.IMREAD_GRAYSCALE)
        if img is None:
            continue
        scores = _four_organ_scores(img)
        for organ, value in scores.items():
            organ_scores[organ].append(value)

    if not any(organ_scores.values()):
        return "unknown", 0.0

    medians = {}
    for organ, scores in organ_scores.items():
        medians[organ] = float(np.median(scores)) if scores else 0.0

    ranked = sorted(medians.items(), key=lambda item: item[1], reverse=True)
    best_organ, best_score = ranked[0]
    second_score = ranked[1][1] if len(ranked) > 1 else 0.0
    margin = best_score - second_score
    confidence = float(np.clip(0.52 + margin * 1.35, 0.0, 1.0))

    if best_organ == "lung" and medians.get("heart", 0.0) >= best_score - 0.08:
        best_organ = "unknown"
    elif best_organ == "heart" and medians.get("lung", 0.0) >= best_score - 0.08:
        best_organ = "unknown"

    if best_score < 0.44 or margin < 0.035:
        return "unknown", confidence
    return best_organ, confidence


def validate_scan_folder(folder_path, expected):
    supported_organs = {"brain", "heart", "lung", "liver"}
    expected = (expected or "").strip().lower()
    if expected not in supported_organs:
        return False, "Unsupported scan type. Select brain, heart, lung, or liver."

    if not os.path.isdir(folder_path):
        return False, "Scan folder does not exist."

    image_paths = _iter_image_paths(folder_path)
    if not image_paths:
        return False, "No PNG or JPG scan images found."

    if not any(cv2.imread(path, cv2.IMREAD_GRAYSCALE) is not None for path in image_paths):
        return False, "No readable scan images found. Upload valid PNG or JPG files."

    # Pixel-shape heuristics cannot reliably identify the organ or modality and
    # can reject valid studies. The selected workflow is the source of truth.
    return True, ""
