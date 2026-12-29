import os
from functools import lru_cache

import cv2
import numpy as np
from organ_reconstruction.brain_3d import load_brain_volume, segment_brain_and_tumor, compute_tumor_percentage
from scan_processing.image_preprocessing import iter_scan_paths, resize_preserving_aspect

MODEL_PATH = os.path.join("models", "brain_model.h5")
IMG_SIZE = 128
VALID_EXTENSIONS = (".png", ".jpg", ".jpeg")
FALLBACK_MODEL_PATH = os.path.join("datasets", "brain", "models", "brain_model.h5")
MAX_SLICES_FOR_INFERENCE = 24
DECISION_THRESHOLD = 0.38


def _iter_image_paths(folder_path):
    return iter_scan_paths(folder_path)


def _sample_paths_evenly(paths, max_count):
    if len(paths) <= max_count:
        return paths
    indices = np.linspace(0, len(paths) - 1, max_count, dtype=int)
    return [paths[i] for i in indices]


@lru_cache(maxsize=1)
def _load_model():
    model_path = MODEL_PATH if os.path.exists(MODEL_PATH) else FALLBACK_MODEL_PATH
    if not os.path.exists(model_path):
        return None

    try:
        from tensorflow.keras.models import load_model
    except ImportError:
        return None

    return load_model(model_path)


def _preprocess_gray(img):
    img = resize_preserving_aspect(img, size=IMG_SIZE)
    img = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # CLAHE improves local contrast in MR-like grayscale images.
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    img = clahe.apply(img)

    # Additional normalization for robustness
    img = cv2.equalizeHist(img)  # Global histogram equalization
    img = cv2.GaussianBlur(img, (3, 3), 0)  # Slight denoising

    img = img.astype(np.float32) / 255.0
    return img


def _tta_predict(model, gray_img):
    variants = [
        gray_img,
        np.fliplr(gray_img),
        np.flipud(gray_img),
        np.rot90(gray_img, k=1),  # 90 degree rotation
        np.rot90(gray_img, k=3),  # 270 degree rotation
    ]
    batch = np.stack(variants, axis=0).reshape(len(variants), IMG_SIZE, IMG_SIZE, 1)
    preds = model.predict(batch, verbose=0).reshape(-1)
    return float(np.mean(preds))


def _predict_multislice(folder_path, model):
    image_paths = _iter_image_paths(folder_path)
    if not image_paths:
        raise ValueError("No valid brain image found for prediction.")

    sampled_paths = _sample_paths_evenly(image_paths, MAX_SLICES_FOR_INFERENCE)
    slice_scores = []
    for image_path in sampled_paths:
        img = cv2.imread(image_path)
        if img is None:
            continue
        gray = _preprocess_gray(img)
        score = _tta_predict(model, gray)
        slice_scores.append(score)

    if not slice_scores:
        raise ValueError("Unable to read uploaded brain image.")

    # Robust aggregation: use max instead of median to be more sensitive to tumor regions
    scores = np.array(slice_scores, dtype=np.float32)
    # Use max of top 3 scores to detect any tumor regions
    top_scores = np.sort(scores)[-3:]  # Get top 3 scores
    return float(np.mean(top_scores))  # Average of top 3 for stability


def _slice_tumor_feature(gray_img):
    bright_ratio = float(np.mean(gray_img > 0.72))
    texture = float(np.std(gray_img))
    central = gray_img[24:104, 24:104]
    center_focus = float(np.mean(central > 0.68))
    score = 0.45 * bright_ratio + 0.25 * texture + 0.30 * center_focus
    return float(np.clip(score, 0.0, 1.0))


def _heuristic_prediction(folder_path, tumor_percent=None):
    if tumor_percent is None:
        volume = load_brain_volume(folder_path)
        brain_mask, tumor_mask = segment_brain_and_tumor(volume)
        tumor_percent = compute_tumor_percentage(brain_mask, tumor_mask)

    if tumor_percent >= 0.5:  # Reduced from 1.0% to detect smaller tumors
        confidence = min(99.0, 60.0 + tumor_percent * 3.0)  # Adjusted confidence calculation
        return "Tumor Detected", confidence, "3D threshold segmentation heuristic (unvalidated)"
    confidence = max(50.0, 95.0 - (tumor_percent * 20.0))  # Adjusted for smaller tumors
    return "No Tumor", confidence, "3D threshold segmentation heuristic (unvalidated)"


def predict_brain_tumor(folder_path, tumor_percent=None):
    model = _load_model()
    if model is None:
        return _heuristic_prediction(folder_path, tumor_percent)

    prediction = _predict_multislice(folder_path, model)

    # Blend CNN output with 3D segmentation burden for more stable decisions.
    if tumor_percent is None:
        volume = load_brain_volume(folder_path)
        brain_mask, tumor_mask = segment_brain_and_tumor(volume)
        tumor_percent = compute_tumor_percentage(brain_mask, tumor_mask)

    image_paths = _sample_paths_evenly(_iter_image_paths(folder_path), MAX_SLICES_FOR_INFERENCE)
    feature_scores = []
    for image_path in image_paths:
        img = cv2.imread(image_path)
        if img is None:
            continue
        gray = _preprocess_gray(img)
        feature_scores.append(_slice_tumor_feature(gray))

    radiomics_prior = float(np.percentile(np.array(feature_scores or [0.0], dtype=np.float32), 75))
    burden_prior = float(np.clip(tumor_percent / 2.5, 0.0, 1.0))
    agreement_bonus = 0.08 if prediction >= 0.5 and radiomics_prior >= 0.45 else 0.0

    if tumor_percent >= 2.0:
        final_score = float(0.25 * prediction + 0.55 * burden_prior + 0.20 * radiomics_prior + agreement_bonus)
    else:
        final_score = float(0.55 * prediction + 0.20 * burden_prior + 0.25 * radiomics_prior + agreement_bonus)
    final_score = float(np.clip(final_score, 0.0, 1.0))

    if final_score > DECISION_THRESHOLD:
        return "Tumor Detected", final_score * 100, "Local CNN checkpoint + heuristic fusion (unvalidated)"
    return "No Tumor", (1 - final_score) * 100, "Local CNN checkpoint + heuristic fusion (unvalidated)"
