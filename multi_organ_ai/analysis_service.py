import os

from scan_processing.image_preprocessing import iter_scan_paths


def risk_band(score):
    score = float(score)
    if score >= 65.0:
        return "High Risk"
    if score >= 35.0:
        return "Moderate Risk"
    return "Low Risk"


def analyze_heart(folder):
    from multi_organ_ai.model_catalog import build_flow_metadata
    from organ_reconstruction.heart_3d import generate_3d_heart
    from scan_processing.scan_validation import validate_scan_folder

    is_valid, validation_msg = validate_scan_folder(folder, "heart")
    if not is_valid:
        raise ValueError(validation_msg)

    fig, tumor_percentage, severity, lesion_centroid = generate_3d_heart(folder)
    flow_meta = build_flow_metadata()
    disease_name = _heart_disease_label(tumor_percentage)
    return {
        "heart_graph_html": fig.to_html(full_html=False, include_plotlyjs=False, config={"responsive": True, "displaylogo": False, "scrollZoom": True}),
        "heart_disease_type": disease_name,
        "heart_disease_name": disease_name,
        "heart_tumor_percentage": round(tumor_percentage, 2),
        "heart_severity": severity,
        "heart_growth_percentage": round(tumor_percentage, 2),
        "heart_lesion_centroid": lesion_centroid,
        "heart_model_method": "Threshold-based 3D segmentation + unvalidated heuristic score",
        "heart_model_version": flow_meta["model_version"],
        "heart_pipeline_flow": flow_meta["flow_text"],
        "heart_result_highlight": _result_highlight(disease_name, tumor_percentage, severity),
    }


def analyze_brain(folder):
    from models.brain_model import predict_brain_tumor
    from multi_organ_ai.model_catalog import build_flow_metadata
    from organ_reconstruction.brain_3d import generate_3d_brain
    from scan_processing.scan_validation import validate_scan_folder

    is_valid, validation_msg = validate_scan_folder(folder, "brain")
    if not is_valid:
        raise ValueError(validation_msg)

    flow_meta = build_flow_metadata()
    fig, tumor_burden, tumor_centroid = generate_3d_brain(folder)
    prediction_label, confidence_percent, prediction_method = predict_brain_tumor(folder, tumor_burden)
    if prediction_label == "Tumor Detected":
        brain_risk_score = float(confidence_percent)
    else:
        brain_risk_score = float(max(0.0, 100.0 - confidence_percent))
    disease_name = _brain_disease_label(prediction_label)
    severity = risk_band(brain_risk_score)
    return {
        "brain_graph_html": fig.to_html(full_html=False, include_plotlyjs=False, config={"responsive": True, "displaylogo": False, "scrollZoom": True}),
        "brain_disease_type": disease_name,
        "brain_disease_name": disease_name,
        "brain_prediction": prediction_label,
        "brain_confidence": round(confidence_percent, 2),
        "brain_model_method": prediction_method,
        "brain_model_version": flow_meta["model_version"],
        "brain_tumor_burden": round(tumor_burden, 2),
        "brain_tumor_centroid": tumor_centroid,
        "brain_risk_score": round(brain_risk_score, 2),
        "brain_severity": severity,
        "brain_growth_percentage": round(tumor_burden, 2),
        "brain_pipeline_flow": flow_meta["flow_text"],
        "brain_result_highlight": _result_highlight(
            disease_name, tumor_burden, severity, confidence_percent
        ),
    }


def analyze_lung(folder):
    from multi_organ_ai.model_catalog import build_flow_metadata
    from models.lung_model import predict_lung_condition
    from organ_reconstruction.lung_3d import generate_3d_lung

    flow_meta = build_flow_metadata()
    fig, lesion_burden, severity, lesion_centroid = generate_3d_lung(folder)
    prediction, confidence, prediction_method, risk_score = predict_lung_condition(folder)
    disease_name = _lung_disease_label(prediction)
    return {
        "lung_graph_html": fig.to_html(full_html=False, include_plotlyjs=False, config={"responsive": True, "displaylogo": False, "scrollZoom": True}),
        "lung_disease_type": disease_name,
        "lung_disease_name": disease_name,
        "lung_prediction": prediction,
        "lung_confidence": round(confidence, 2),
        "lung_model_method": prediction_method,
        "lung_model_version": flow_meta["model_version"],
        "lung_risk_score": round(risk_score, 2),
        "lung_severity": severity,
        "lung_growth_percentage": round(lesion_burden, 2),
        "lung_lesion_centroid": lesion_centroid,
        "lung_pipeline_flow": flow_meta["flow_text"],
        "lung_result_highlight": _result_highlight(
            disease_name, lesion_burden, severity, confidence
        ),
    }


def analyze_liver(folder):
    from multi_organ_ai.model_catalog import build_flow_metadata
    from models.liver_model import predict_liver_condition
    from organ_reconstruction.liver_3d import generate_3d_liver

    flow_meta = build_flow_metadata()
    fig, lesion_burden, severity, lesion_centroid = generate_3d_liver(folder)
    prediction, confidence, prediction_method, risk_score = predict_liver_condition(folder)
    disease_name = _liver_disease_label(prediction)
    return {
        "liver_graph_html": fig.to_html(full_html=False, include_plotlyjs=False, config={"responsive": True, "displaylogo": False, "scrollZoom": True}),
        "liver_disease_type": disease_name,
        "liver_disease_name": disease_name,
        "liver_prediction": prediction,
        "liver_confidence": round(confidence, 2),
        "liver_model_method": prediction_method,
        "liver_model_version": flow_meta["model_version"],
        "liver_risk_score": round(risk_score, 2),
        "liver_severity": severity,
        "liver_growth_percentage": round(lesion_burden, 2),
        "liver_lesion_centroid": lesion_centroid,
        "liver_pipeline_flow": flow_meta["flow_text"],
        "liver_result_highlight": _result_highlight(
            disease_name, lesion_burden, severity, confidence
        ),
    }


def _heart_disease_label(burden_percent):
    if burden_percent >= 1.0:
        return "Cardiac Tumor / Lesion"
    return "No Cardiac Tumor Detected"


def _brain_disease_label(prediction_label):
    if prediction_label == "Tumor Detected":
        return "Brain Tumor"
    return "No Brain Tumor Detected"


def _lung_disease_label(prediction_label):
    if prediction_label == "Potential Pulmonary Abnormality":
        return "Pulmonary Nodule / Lung Lesion"
    return "No Lung Tumor Detected"


def _liver_disease_label(prediction_label):
    if prediction_label == "Potential Hepatic Lesion":
        return "Hepatic Lesion / Liver Tumor"
    return "No Liver Tumor Detected"


def _result_highlight(disease_name, growth_percentage, severity, confidence=None):
    label = f"{disease_name} | Growth {round(float(growth_percentage), 2)}%"
    if confidence is not None:
        label = f"{label} | Score {round(float(confidence), 2)}%"
    return {
        "headline": label,
        "disease_name": disease_name,
        "growth_percentage": round(float(growth_percentage), 2),
        "severity": severity,
    }


def analyze_scan(disease_type, folder):
    handlers = {
        "heart": analyze_heart,
        "brain": analyze_brain,
        "lung": analyze_lung,
        "liver": analyze_liver,
    }
    if disease_type not in handlers:
        raise ValueError("Unsupported disease type.")

    scan_paths = iter_scan_paths(folder)
    result = handlers[disease_type](folder)
    result["scan_slice_count"] = len(scan_paths)
    result["scan_input_mb"] = round(
        sum(os.path.getsize(path) for path in scan_paths) / (1024 * 1024),
        2,
    )
    return result
