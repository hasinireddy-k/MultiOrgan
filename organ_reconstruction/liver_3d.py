import os

import cv2
import numpy as np
import plotly.graph_objects as go
from scipy.ndimage import binary_closing, binary_fill_holes, binary_opening, gaussian_filter, label
from skimage import measure

VALID_EXTENSIONS = (".png", ".jpg", ".jpeg")
MIN_CLUSTER_SIZE = 170


def _load_liver_volume(slice_folder):
    slices = []
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    for file in sorted(os.listdir(slice_folder)):
        if file.lower().endswith(VALID_EXTENSIONS):
            img = cv2.imread(os.path.join(slice_folder, file), cv2.IMREAD_GRAYSCALE)
            if img is None:
                continue
            resized = cv2.resize(img, (256, 256))
            denoised = cv2.GaussianBlur(resized, (3, 3), 0)
            enhanced = clahe.apply(denoised)
            slices.append(enhanced)
    if not slices:
        raise ValueError("No liver slice images found.")
    volume = np.stack(slices, axis=0).astype(np.float32)
    volume = (volume - np.min(volume)) / (np.max(volume) - np.min(volume) + 1e-8)
    return gaussian_filter(volume, sigma=(0.8, 1.0, 1.0))


def segment_liver_and_lesion(volume):
    organ_mask = volume > np.percentile(volume, 42)
    organ_mask = binary_closing(organ_mask, iterations=1)
    organ_mask = binary_opening(organ_mask, iterations=1)
    organ_mask = binary_fill_holes(organ_mask)

    lesion_thresh = np.percentile(volume[organ_mask], 97.7) if np.any(organ_mask) else 1.0
    lesion_raw = (volume > lesion_thresh) & organ_mask
    lesion_raw = binary_opening(lesion_raw, iterations=1)
    lesion_raw = binary_closing(lesion_raw, iterations=1)

    labeled, n = label(lesion_raw)
    lesion_mask = np.zeros_like(lesion_raw)
    for i in range(1, n + 1):
        if np.sum(labeled == i) >= MIN_CLUSTER_SIZE:
            lesion_mask[labeled == i] = 1
    return organ_mask, lesion_mask


def compute_liver_burden(organ_mask, lesion_mask):
    organ_volume = float(np.sum(organ_mask))
    lesion_volume = float(np.sum(lesion_mask))
    return (lesion_volume / organ_volume) * 100 if organ_volume else 0.0


def _add_mesh(fig, mask, color, opacity, name):
    if not np.any(mask):
        return
    try:
        verts, faces, _, _ = measure.marching_cubes(mask.astype(np.float32), level=0)
    except ValueError:
        return
    fig.add_trace(
        go.Mesh3d(
            x=verts[:, 0],
            y=verts[:, 1],
            z=verts[:, 2],
            i=faces[:, 0],
            j=faces[:, 1],
            k=faces[:, 2],
            color=color,
            opacity=opacity,
            name=name,
            lighting=dict(ambient=0.3, diffuse=0.82, roughness=0.3, specular=0.58, fresnel=0.1),
            lightposition=dict(x=115, y=128, z=178),
        )
    )


def generate_3d_liver(slice_folder):
    volume = _load_liver_volume(slice_folder)
    liver_mask, lesion_mask = segment_liver_and_lesion(volume)
    lesion_burden = compute_liver_burden(liver_mask, lesion_mask)

    lesion_centroid = None
    if np.any(lesion_mask):
        coords = np.argwhere(lesion_mask > 0)
        centroid = np.mean(coords, axis=0)
        lesion_centroid = {
            "z": round(float(centroid[0]), 1),
            "y": round(float(centroid[1]), 1),
            "x": round(float(centroid[2]), 1),
        }

    if lesion_burden < 2.0:
        severity = "Low Risk"
    elif lesion_burden < 6.0:
        severity = "Moderate Risk"
    else:
        severity = "High Risk"

    fig = go.Figure()
    _add_mesh(fig, liver_mask, "khaki", 0.3, "Liver Tissue")
    _add_mesh(fig, lesion_mask, "orangered", 0.9, "Hepatic Lesion")
    fig.update_layout(
        title=f"3D Liver Reconstruction (Lesion Burden: {lesion_burden:.2f}%)",
        scene=dict(
            xaxis_visible=False,
            yaxis_visible=False,
            zaxis_visible=False,
            camera=dict(eye=dict(x=1.5, y=1.28, z=1.18)),
            bgcolor="rgb(255,250,242)",
            aspectmode="data",
        ),
        legend=dict(orientation="h", yanchor="bottom", y=0.02, xanchor="center", x=0.5),
        margin=dict(l=0, r=0, t=50, b=0),
    )
    return fig, lesion_burden, severity, lesion_centroid
