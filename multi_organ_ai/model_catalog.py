MODEL_VERSION = "Clinical Ensemble v2.1"

FLOW_STEPS = [
    "Input Scan",
    "Contrast + Quality Normalization",
    "3D Burden Reconstruction",
    "Adaptive Slice Ensemble",
    "Radiomics Prior Fusion",
    "Risk Calibration",
]

FLOW_TEXT = " -> ".join(FLOW_STEPS)

ANALYSIS_MODEL_STACK = FLOW_TEXT
PROGRESSION_MODEL_STACK = FLOW_TEXT

ANALYSIS_STAGE_MODELS = {
    "preprocessing": "CLAHE + denoise normalization",
    "reconstruction": "3D burden reconstruction",
    "prediction": "Adaptive slice ensemble",
    "risk": "Radiomics prior fusion",
}

PROGRESSION_STAGE_MODELS = {
    "preprocessing": "CLAHE + denoise normalization",
    "reconstruction": "3D burden reconstruction",
    "prediction": "Temporal progression comparison",
    "risk": "Relative growth calibration",
}


def build_flow_metadata():
    return {
        "model_version": MODEL_VERSION,
        "flow_steps": FLOW_STEPS,
        "flow_text": FLOW_TEXT,
    }
