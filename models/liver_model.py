import os
from functools import lru_cache

import cv2
import numpy as np
from scan_processing.image_preprocessing import iter_scan_paths, resize_preserving_aspect

MODEL_CANDIDATES = [
    os.path.join("models", "liver_best_model.keras"),
    os.path.join("models", "liver_best_model.h5"),
    os.path.join("models", "liver_model.keras"),
    os.path.join("models", "liver_model.h5"),
]
IMG_SIZE = 224
MAX_SLICES_FOR_INFERENCE = 24
DECISION_THRESHOLD = 0.5


def _iter_image_paths(folder_path):
    return iter_scan_paths(folder_path)


def _sample_paths_evenly(paths, max_count):
    if len(paths) <= max_count:
        return paths
    indices = np.linspace(0, len(paths) - 1, max_count, dtype=int)
    return [paths[i] for i in indices]


@lru_cache(maxsize=1)
def _load_custom_model():
    model_path = next((path for path in MODEL_CANDIDATES if os.path.exists(path)), None)
    if model_path is None:
        return None

    try:
        from tensorflow.keras.models import load_model
    except ImportError:
        return None

    return load_model(model_path)


def _prepare_rgb(image):
    img = resize_preserving_aspect(image, size=IMG_SIZE)
    if len(img.shape) == 2:
        img = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    l = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(l)
    img = cv2.cvtColor(cv2.merge((l, a, b)), cv2.COLOR_LAB2BGR)
    return cv2.cvtColor(img, cv2.COLOR_BGR2RGB).astype(np.float32)


def _slice_liver_score(gray):
    gray = resize_preserving_aspect(gray, size=256)
    gray = gray.astype(np.float32) / 255.0

    center = gray[52:204, 52:204]
    mean_intensity = float(np.mean(center))
    texture = float(np.std(center))
    hotspot_ratio = float(np.mean(center > 0.78))
    banding = float(np.mean(np.abs(np.diff(center, axis=0)) > 0.24))

    score = (
        0.30 * mean_intensity
        + 0.30 * texture
        + 0.30 * hotspot_ratio
        + 0.10 * banding
    )
    return float(np.clip(score, 0.0, 1.0))


def _radiomics_liver_score(gray):
    gray = resize_preserving_aspect(gray, size=256).astype(np.float32) / 255.0
    center = gray[40:216, 40:216]
    hotspot_ratio = float(np.mean(center > 0.76))
    heterogeneity = float(np.std(cv2.GaussianBlur(center, (5, 5), 0) - center))
    upper_tail = float(np.percentile(center, 92))
    score = 0.35 * hotspot_ratio + 0.35 * np.clip(heterogeneity * 6.0, 0.0, 1.0) + 0.30 * upper_tail
    return float(np.clip(score, 0.0, 1.0))


def _heuristic_prediction(folder_path):
    paths = _iter_image_paths(folder_path)
    if not paths:
        raise ValueError("No valid liver image found. Upload PNG/JPG slices.")

    sampled = _sample_paths_evenly(paths, MAX_SLICES_FOR_INFERENCE)
    scores = []
    for image_path in sampled:
        img = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
        if img is None:
            continue
        scores.append(0.6 * _slice_liver_score(img) + 0.4 * _radiomics_liver_score(img))

    if not scores:
        raise ValueError("Unable to read uploaded liver images.")

    risk = float(np.percentile(np.array(scores, dtype=np.float32), 70) * 100.0)
    if risk >= 54.0:
        confidence = float(min(98.0, 55.0 + (risk - 50.0) * 1.4))
        return "Potential Hepatic Lesion", confidence, "Radiology heuristic (unvalidated)", risk
    confidence = float(min(98.0, 55.0 + (50.0 - risk) * 1.4))
    return "Likely Normal", confidence, "Radiology heuristic (unvalidated)", risk


def _predict_with_custom_model(folder_path, model):
    paths = _iter_image_paths(folder_path)
    if not paths:
        raise ValueError("No valid liver image found. Upload PNG/JPG slices.")

    sampled = _sample_paths_evenly(paths, MAX_SLICES_FOR_INFERENCE)
    preds = []
    for image_path in sampled:
        img = cv2.imread(image_path)
        if img is None:
            continue
        base = _prepare_rgb(img) / 255.0
        variants = [
            base,
            np.fliplr(base),
            np.flipud(base),
        ]
        x = np.stack(variants, axis=0)
        pred = float(np.mean(model.predict(x, verbose=0).reshape(-1)))
        preds.append(pred)

    if not preds:
        raise ValueError("Unable to read uploaded liver images.")
    scores = np.array(preds, dtype=np.float32)
    return float(0.65 * np.median(scores) + 0.35 * np.percentile(scores, 75)), float(np.std(scores))


def _calibrate_confidence(score, spread):
    margin = abs(score - DECISION_THRESHOLD) * 2.0
    stability = float(np.clip(1.0 - min(1.0, spread), 0.0, 1.0))
    calibrated = float(np.clip(0.55 + 0.40 * margin * stability, 0.52, 0.99))
    return calibrated * 100.0


def predict_liver_condition(folder_path):
    custom_model = _load_custom_model()
    if custom_model is None:
        return _heuristic_prediction(folder_path)
    model_score, spread = _predict_with_custom_model(folder_path, custom_model)

    heuristic_label, _, _, heuristic_risk = _heuristic_prediction(folder_path)
    heuristic_score = heuristic_risk / 100.0
    score = float(np.clip(0.72 * model_score + 0.28 * heuristic_score, 0.0, 1.0))
    risk = float(score * 100.0)
    confidence = _calibrate_confidence(score, spread)
    if score >= DECISION_THRESHOLD:
        return "Potential Hepatic Lesion", confidence, "Local checkpoint + heuristic fusion (unvalidated)", risk
    if heuristic_label == "Potential Hepatic Lesion" and score >= 0.47:
        return "Potential Hepatic Lesion", confidence, "Local checkpoint + heuristic fusion (unvalidated)", risk
    return "Likely Normal", confidence, "Local checkpoint + heuristic fusion (unvalidated)", risk
