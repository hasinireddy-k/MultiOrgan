import numpy as np
import plotly.graph_objects as go

from organ_reconstruction.liver_3d import _add_mesh, _load_liver_volume, compute_liver_burden, segment_liver_and_lesion


def _match_depth(mask1, mask2):
    depth = min(mask1.shape[0], mask2.shape[0])
    return mask1[:depth], mask2[:depth]


def _match_shape(arr1, arr2):
    depth = min(arr1.shape[0], arr2.shape[0])
    height = min(arr1.shape[1], arr2.shape[1])
    width = min(arr1.shape[2], arr2.shape[2])
    return (
        arr1[:depth, :height, :width],
        arr2[:depth, :height, :width],
    )


def compare_liver_progression(folder_t1, folder_t2):
    vol1 = _load_liver_volume(folder_t1)
    vol2 = _load_liver_volume(folder_t2)
    vol1, vol2 = _match_shape(vol1, vol2)

    liver1, lesion1 = segment_liver_and_lesion(vol1)
    liver2, lesion2 = segment_liver_and_lesion(vol2)
    liver1, liver2 = _match_shape(liver1, liver2)
    lesion1, lesion2 = _match_shape(lesion1, lesion2)

    growth_mask = lesion2 & (~lesion1)
    regression_mask = lesion1 & (~lesion2)

    t1_burden = compute_liver_burden(liver1, lesion1)
    t2_burden = compute_liver_burden(liver2, lesion2)
    absolute_growth = t2_burden - t1_burden
    relative_growth = (absolute_growth / t1_burden) * 100 if t1_burden > 0 else 0.0

    fig = go.Figure()
    _add_mesh(fig, liver2, "khaki", 0.26, "Liver Tissue (T2)")
    _add_mesh(fig, lesion1, "goldenrod", 0.34, "Lesion at T1")
    _add_mesh(fig, lesion2, "orangered", 0.74, "Lesion at T2")
    _add_mesh(fig, growth_mask, "limegreen", 0.9, "New Growth")
    _add_mesh(fig, regression_mask, "deepskyblue", 0.84, "Regression")
    fig.update_layout(
        height=560,
        autosize=True,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#dce7f4"),
        title="Liver Disease Progression (T1 vs T2)",
        scene=dict(
            xaxis_visible=False,
            yaxis_visible=False,
            zaxis_visible=False,
            camera=dict(eye=dict(x=1.5, y=1.26, z=1.18)),
            bgcolor="rgb(10,18,32)",
            aspectmode="data",
        ),
        legend=dict(
            orientation="h", yanchor="bottom", y=0.02, xanchor="center", x=0.5,
            bgcolor="rgba(17,30,48,0.78)", font=dict(color="#dce7f4"),
        ),
        margin=dict(l=0, r=0, t=50, b=0),
    )
    return fig, {
        "t1_burden": float(t1_burden),
        "t2_burden": float(t2_burden),
        "absolute_growth": float(absolute_growth),
        "relative_growth": float(relative_growth),
        "growth_voxels": int(np.sum(growth_mask)),
        "regression_voxels": int(np.sum(regression_mask)),
    }
