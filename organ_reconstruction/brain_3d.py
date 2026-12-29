import numpy as np
from scipy.ndimage import label, binary_closing, binary_opening, binary_fill_holes
from skimage import measure
import plotly.graph_objects as go
from scan_processing.image_preprocessing import load_grayscale_volume

MIN_TUMOR_CLUSTER_SIZE = 28
MESH_DOWNSAMPLE_FACTOR = 4


def load_brain_volume(slice_folder):
    return load_grayscale_volume(
        slice_folder,
        clahe_clip=2.2,
        empty_message="No brain slice images found.",
    )


def segment_brain_and_tumor(volume):
    brain_mask = volume > np.percentile(volume, 43)
    brain_mask = binary_closing(brain_mask, iterations=1)
    brain_mask = binary_opening(brain_mask, iterations=1)
    brain_mask = binary_fill_holes(brain_mask)

    tumor_threshold = np.percentile(volume[brain_mask], 95.0) if np.any(brain_mask) else 0.0  # Reduced from 97.9%
    raw_tumor = (volume > tumor_threshold) & brain_mask
    raw_tumor = binary_opening(raw_tumor, iterations=1)
    raw_tumor = binary_closing(raw_tumor, iterations=1)

    labeled, num_features = label(raw_tumor)
    component_sizes = np.bincount(labeled.ravel(), minlength=num_features + 1)
    keep_components = component_sizes >= MIN_TUMOR_CLUSTER_SIZE
    keep_components[0] = False
    tumor_mask = keep_components[labeled]

    return brain_mask, tumor_mask


def compute_tumor_percentage(brain_mask, tumor_mask):
    brain_volume = float(np.sum(brain_mask))
    tumor_volume = float(np.sum(tumor_mask))
    return (tumor_volume / brain_volume) * 100 if brain_volume else 0.0


def _add_mesh(fig, mask, color, opacity, name):
    if not np.any(mask):
        return
    try:
        factor = max(1, min(MESH_DOWNSAMPLE_FACTOR, min(mask.shape) // 2))
        sampled_mask = np.pad(mask[::factor, ::factor, ::factor].astype(np.uint8), 1)
        verts, faces, _, _ = measure.marching_cubes(sampled_mask, level=0.5)
    except ValueError:
        return
    verts = (verts - 1.0) * factor
    fig.add_trace(
        go.Mesh3d(
            x=verts[:, 2],
            y=verts[:, 1],
            z=verts[:, 0],
            i=faces[:, 0],
            j=faces[:, 1],
            k=faces[:, 2],
            color=color,
            opacity=opacity,
            name=name,
            lighting=dict(ambient=0.32, diffuse=0.86, roughness=0.3, specular=0.58, fresnel=0.12),
            lightposition=dict(x=125, y=110, z=180),
        )
    )


def generate_3d_brain(slice_folder):
    volume = load_brain_volume(slice_folder)
    brain_mask, tumor_mask = segment_brain_and_tumor(volume)
    tumor_percent = compute_tumor_percentage(brain_mask, tumor_mask)
    tumor_centroid = None
    if np.any(tumor_mask):
        coords = np.argwhere(tumor_mask > 0)
        centroid = np.mean(coords, axis=0)
        tumor_centroid = {
            "z": round(float(centroid[0]), 1),
            "y": round(float(centroid[1]), 1),
            "x": round(float(centroid[2]), 1),
        }

    fig = go.Figure()
    _add_mesh(fig, brain_mask, "#8fb6e8", 0.62, "Brain Tissue")
    _add_mesh(fig, tumor_mask, "crimson", 0.92, "High-intensity candidate")

    fig.update_layout(
        height=560,
        autosize=True,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#f8fafc", size=13),
        title=f"3D Brain Surface Estimate (candidate burden: {tumor_percent:.2f}%)",
        scene=dict(
            xaxis_visible=False,
            yaxis_visible=False,
            zaxis_visible=False,
            camera=dict(eye=dict(x=1.6, y=1.46, z=1.26)),
            bgcolor="rgb(10,18,32)",
            aspectmode="data",
        ),
        legend=dict(
            orientation="h", yanchor="bottom", y=0.02, xanchor="center", x=0.5,
            bgcolor="rgba(10,18,32,0.96)", bordercolor="#3a506b", borderwidth=1,
            font=dict(color="#f8fafc", size=13),
        ),
        hoverlabel=dict(
            bgcolor="#111e30", bordercolor="#72a7ff",
            font=dict(color="#f8fafc", size=13),
        ),
        margin=dict(l=0, r=0, t=50, b=0),
    )
    return fig, tumor_percent, tumor_centroid
