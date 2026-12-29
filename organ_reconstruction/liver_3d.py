import numpy as np
import plotly.graph_objects as go
from scipy.ndimage import binary_closing, binary_fill_holes, binary_opening, label
from skimage import measure
from scan_processing.image_preprocessing import load_grayscale_volume

MIN_CLUSTER_SIZE = 96
MESH_DOWNSAMPLE_FACTOR = 4


def _load_liver_volume(slice_folder):
    return load_grayscale_volume(
        slice_folder,
        clahe_clip=2.0,
        empty_message="No liver slice images found.",
    )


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
    component_sizes = np.bincount(labeled.ravel(), minlength=n + 1)
    keep_components = component_sizes >= MIN_CLUSTER_SIZE
    keep_components[0] = False
    lesion_mask = keep_components[labeled]
    return organ_mask, lesion_mask


def compute_liver_burden(organ_mask, lesion_mask):
    organ_volume = float(np.sum(organ_mask))
    lesion_volume = float(np.sum(lesion_mask))
    return (lesion_volume / organ_volume) * 100 if organ_volume else 0.0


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
    _add_mesh(fig, liver_mask, "#e5c46a", 0.58, "Liver Tissue")
    _add_mesh(fig, lesion_mask, "orangered", 0.9, "High-intensity candidate")
    fig.update_layout(
        height=560,
        autosize=True,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#f8fafc", size=13),
        title=f"3D Liver Surface Estimate (candidate burden: {lesion_burden:.2f}%)",
        scene=dict(
            xaxis_visible=False,
            yaxis_visible=False,
            zaxis_visible=False,
            camera=dict(eye=dict(x=1.5, y=1.28, z=1.18)),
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
    return fig, lesion_burden, severity, lesion_centroid
