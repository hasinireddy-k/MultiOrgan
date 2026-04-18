import os
import cv2
import numpy as np
from organ_reconstruction.brain_3d import load_brain_volume, segment_brain_and_tumor, compute_tumor_percentage

MODEL_PATH = os.path.join("models", "brain_model.h5")
IMG_SIZE = 128
VALID_EXTENSIONS = (".png", ".jpg", ".jpeg")
FALLBACK_MODEL_PATH = os.path.join("datasets", "brain", "models", "brain_model.h5")
MAX_SLICES_FOR_INFERENCE = 24


def _iter_image_paths(folder_path):
    paths = []
    for name in sorted(os.listdir(folder_path)):
        if name.lower().endswith(VALID_EXTENSIONS):
            paths.append(os.path.join(folder_path, name))
    return paths


def _sample_paths_evenly(paths, max_count):
    if len(paths) <= max_count:
        return paths
    indices = np.linspace(0, len(paths) - 1, max_count, dtype=int)
    return [paths[i] for i in indices]


def _load_model():
    try:
        from tensorflow.keras.models import load_model
    except ImportError:
        return None

    model_path = MODEL_PATH if os.path.exists(MODEL_PATH) else FALLBACK_MODEL_PATH
    if not os.path.exists(model_path):
        return None

    return load_model(model_path)


def _preprocess_gray(img):
    img = cv2.resize(img, (IMG_SIZE, IMG_SIZE))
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


def _heuristic_prediction(folder_path):
    volume = load_brain_volume(folder_path)
    brain_mask, tumor_mask = segment_brain_and_tumor(volume)
    tumor_percent = compute_tumor_percentage(brain_mask, tumor_mask)

    if tumor_percent >= 0.5:  # Reduced from 1.0% to detect smaller tumors
        confidence = min(99.0, 60.0 + tumor_percent * 3.0)  # Adjusted confidence calculation
        return "Tumor Detected", confidence, "Segmentation Heuristic"
    confidence = max(50.0, 95.0 - (tumor_percent * 20.0))  # Adjusted for smaller tumors
    return "No Tumor", confidence, "Segmentation Heuristic"


def predict_brain_tumor(folder_path):
    model = _load_model()
    if model is None:
        return _heuristic_prediction(folder_path)

    prediction = _predict_multislice(folder_path, model)

    # Blend CNN output with 3D segmentation burden for more stable decisions.
    volume = load_brain_volume(folder_path)
    brain_mask, tumor_mask = segment_brain_and_tumor(volume)
    tumor_percent = compute_tumor_percentage(brain_mask, tumor_mask)
    
    # More sensitive burden prior - tumors are serious, avoid false negatives
    burden_prior = np.clip(tumor_percent / 3.0, 0.0, 1.0)  # Lower divisor for higher sensitivity
    
    # If segmentation shows significant tumor, heavily weight it
    if tumor_percent >= 2.0:
        final_score = float(0.3 * prediction + 0.7 * burden_prior)  # Favor segmentation
    else:
        final_score = float(0.7 * prediction + 0.3 * burden_prior)  # Favor CNN for small detections

    # Lower threshold to reduce false negatives
    if final_score > 0.35:  # Reduced from 0.5
        return "Tumor Detected", final_score * 100, "Pretrained CNN + TTA + Multi-slice"
    return "No Tumor", (1 - final_score) * 100, "Pretrained CNN + TTA + Multi-slice"
