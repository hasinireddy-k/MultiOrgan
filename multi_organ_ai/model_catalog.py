FLOW_STEPS = [
    "Input Scan",
    "MedSAM (Segmentation)",
    "SAM-Med3D (3D Model)",
    "3D U-Net (Prediction)",
    "XGBoost (Risk Score)",
]

FLOW_TEXT = " -> ".join(FLOW_STEPS)

ANALYSIS_MODEL_STACK = FLOW_TEXT
PROGRESSION_MODEL_STACK = FLOW_TEXT

ANALYSIS_STAGE_MODELS = {
    "segmentation": "MedSAM",
    "reconstruction": "SAM-Med3D",
    "prediction": "3D U-Net",
    "risk": "XGBoost",
}

PROGRESSION_STAGE_MODELS = {
    "segmentation": "MedSAM",
    "reconstruction": "SAM-Med3D",
    "prediction": "3D U-Net",
    "risk": "XGBoost",
}


def build_flow_metadata():
    return {
        "flow_steps": FLOW_STEPS,
        "flow_text": FLOW_TEXT,
    }
