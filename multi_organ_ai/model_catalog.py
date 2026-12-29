MODEL_VERSION = "prototype-heuristic-v1"

FLOW_STEPS = [
    "Input Scan",
    "Intensity normalization",
    "Threshold-based 3D segmentation",
    "Surface reconstruction",
    "Unvalidated heuristic score",
]

FLOW_TEXT = " -> ".join(FLOW_STEPS)

ANALYSIS_MODEL_STACK = "Threshold-based 3D segmentation + unvalidated heuristic score"
PROGRESSION_MODEL_STACK = "Threshold-based 3D segmentation + unregistered voxel comparison"

ANALYSIS_STAGE_MODELS = {
    "preprocessing": "CLAHE + denoise normalization",
    "reconstruction": "Threshold-based 3D segmentation",
    "prediction": "Intensity and texture heuristic",
    "risk": "Unvalidated score; not a calibrated probability",
}

PROGRESSION_STAGE_MODELS = {
    "preprocessing": "CLAHE + denoise normalization",
    "reconstruction": "3D burden reconstruction",
    "prediction": "Threshold-based T1/T2 voxel comparison",
    "risk": "Unregistered volume comparison",
}


def build_flow_metadata():
    return {
        "model_version": MODEL_VERSION,
        "flow_steps": FLOW_STEPS,
        "flow_text": FLOW_TEXT,
    }
