import numpy as np
import plotly.graph_objects as go
from scipy.ndimage import label, binary_closing, binary_opening, binary_fill_holes
from skimage import measure
from scan_processing.image_preprocessing import load_grayscale_volume

MIN_CLUSTER_SIZE = 100
MESH_DOWNSAMPLE_FACTOR = 4


def _load_heart_volume(slice_folder):
    return load_grayscale_volume(
        slice_folder,
        clahe_clip=2.0,
        empty_message="No slice images found.",
    )


def _segment_heart_and_lesion(volume):
    base_thresh = np.percentile(volume, 43)
    heart_mask = volume > base_thresh
    heart_mask = binary_closing(heart_mask, iterations=1)
    heart_mask = binary_opening(heart_mask, iterations=1)
    heart_mask = binary_fill_holes(heart_mask)

    lesion_thresh = np.percentile(volume[heart_mask], 97.8) if np.any(heart_mask) else 1.0
    lesion_raw = (volume > lesion_thresh) & heart_mask
    lesion_raw = binary_opening(lesion_raw, iterations=1)
    lesion_raw = binary_closing(lesion_raw, iterations=1)
    labeled, n = label(lesion_raw)
    component_sizes = np.bincount(labeled.ravel(), minlength=n + 1)
    keep_components = component_sizes >= MIN_CLUSTER_SIZE
    keep_components[0] = False
    lesion_mask = keep_components[labeled]
    return heart_mask, lesion_mask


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
            x=verts[:, 2], y=verts[:, 1], z=verts[:, 0],
            i=faces[:, 0], j=faces[:, 1], k=faces[:, 2],
            color=color, opacity=opacity, name=name,
            lighting=dict(ambient=0.32, diffuse=0.86, roughness=0.28, specular=0.62, fresnel=0.14),
            lightposition=dict(x=110, y=130, z=190),
        )
    )


def generate_3d_heart(slice_folder):
    volume = _load_heart_volume(slice_folder)
    heart_mask, lesion_mask = _segment_heart_and_lesion(volume)

    heart_volume = float(np.sum(heart_mask))
    lesion_volume = float(np.sum(lesion_mask))
    tumor_percentage = (lesion_volume / heart_volume) * 100 if heart_volume else 0.0
    lesion_centroid = None
    if lesion_volume > 0:
        coords = np.argwhere(lesion_mask > 0)
        centroid = np.mean(coords, axis=0)
        lesion_centroid = {
            "z": round(float(centroid[0]), 1),
            "y": round(float(centroid[1]), 1),
            "x": round(float(centroid[2]), 1),
        }

    if tumor_percentage < 2:
        severity = "Mild"
    elif tumor_percentage < 6:
        severity = "Moderate"
    else:
        severity = "Severe"

    fig = go.Figure()
    _add_mesh(fig, heart_mask, "#f29bb0", 0.58, "Heart Tissue")
    _add_mesh(fig, lesion_mask, "crimson", 0.93, "High-intensity candidate")

    fig.update_layout(
        height=560,
        autosize=True,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#f8fafc", size=13),
        title=f"3D Heart Surface Estimate (candidate burden: {tumor_percentage:.2f}%)",
        scene=dict(
            xaxis_visible=False, yaxis_visible=False, zaxis_visible=False,
            camera=dict(eye=dict(x=1.55, y=1.34, z=1.24)),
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

    return fig, tumor_percentage, severity, lesion_centroid
