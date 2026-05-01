from models.brain_model import predict_brain_tumor
from models.liver_model import predict_liver_condition
from models.lung_model import predict_lung_condition
from scan_processing.scan_validation import validate_scan_folder
from organ_reconstruction.brain_3d import generate_3d_brain
from organ_reconstruction.heart_3d import generate_3d_heart
from organ_reconstruction.liver_3d import generate_3d_liver
from organ_reconstruction.lung_3d import generate_3d_lung

from multi_organ_ai.model_catalog import ANALYSIS_MODEL_STACK, build_flow_metadata


def risk_band(score):
    score = float(score)
    if score >= 65.0:
        return "High Risk"
    if score >= 35.0:
        return "Moderate Risk"
    return "Low Risk"


def _result_highlight(disease_name, growth_percentage, severity, confidence=None):
    label = f"{disease_name} | Growth {round(float(growth_percentage), 2)}%"
    if confidence is not None:
        label = f"{label} | Confidence {round(float(confidence), 2)}%"
    return {
        "headline": label,
        "disease_name": disease_name,
        "growth_percentage": round(float(growth_percentage), 2),
        "severity": severity,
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


def analyze_heart(folder):
    is_valid, validation_msg = validate_scan_folder(folder, "heart")
    if not is_valid:
        raise ValueError(validation_msg)

    fig, tumor_percentage, severity, lesion_centroid = generate_3d_heart(folder)
    flow_meta = build_flow_metadata()
    return {
        "heart_graph_html": fig.to_html(full_html=False),
        "heart_disease_type": _heart_disease_label(tumor_percentage),
        "heart_disease_name": _heart_disease_label(tumor_percentage),
        "heart_tumor_percentage": round(tumor_percentage, 2),
        "heart_severity": severity,
        "heart_growth_percentage": round(tumor_percentage, 2),
        "heart_lesion_centroid": lesion_centroid,
        "heart_model_method": ANALYSIS_MODEL_STACK,
        "heart_model_version": flow_meta["model_version"],
        "heart_pipeline_flow": flow_meta["flow_text"],
        "heart_result_highlight": _result_highlight(_heart_disease_label(tumor_percentage), tumor_percentage, severity),
    }


def analyze_brain(folder):
    is_valid, validation_msg = validate_scan_folder(folder, "brain")
    if not is_valid:
        raise ValueError(validation_msg)

    flow_meta = build_flow_metadata()
    fig, tumor_burden, tumor_centroid = generate_3d_brain(folder)
    prediction_label, confidence_percent, _ = predict_brain_tumor(folder)
    if prediction_label == "Tumor Detected":
        brain_risk_score = float(confidence_percent)
    else:
        brain_risk_score = float(max(0.0, 100.0 - confidence_percent))
    return {
        "brain_graph_html": fig.to_html(full_html=False),
        "brain_disease_type": _brain_disease_label(prediction_label),
        "brain_disease_name": _brain_disease_label(prediction_label),
        "brain_prediction": prediction_label,
        "brain_confidence": round(confidence_percent, 2),
        "brain_model_method": ANALYSIS_MODEL_STACK,
        "brain_model_version": flow_meta["model_version"],
        "brain_tumor_burden": round(tumor_burden, 2),
        "brain_tumor_centroid": tumor_centroid,
        "brain_risk_score": round(brain_risk_score, 2),
        "brain_severity": risk_band(brain_risk_score),
        "brain_growth_percentage": round(tumor_burden, 2),
        "brain_pipeline_flow": flow_meta["flow_text"],
        "brain_result_highlight": _result_highlight(_brain_disease_label(prediction_label), tumor_burden, risk_band(brain_risk_score), confidence_percent),
    }


def analyze_lung(folder):
    flow_meta = build_flow_metadata()
    fig, lesion_burden, severity, lesion_centroid = generate_3d_lung(folder)
    prediction, confidence, _, risk_score = predict_lung_condition(folder)
    disease_name = _lung_disease_label(prediction)
    return {
        "lung_graph_html": fig.to_html(full_html=False),
        "lung_disease_type": disease_name,
        "lung_disease_name": disease_name,
        "lung_prediction": prediction,
        "lung_confidence": round(confidence, 2),
        "lung_model_method": ANALYSIS_MODEL_STACK,
        "lung_model_version": flow_meta["model_version"],
        "lung_risk_score": round(risk_score, 2),
        "lung_severity": severity,
        "lung_growth_percentage": round(lesion_burden, 2),
        "lung_lesion_centroid": lesion_centroid,
        "lung_pipeline_flow": flow_meta["flow_text"],
        "lung_result_highlight": _result_highlight(disease_name, lesion_burden, severity, confidence),
    }


def analyze_liver(folder):
    flow_meta = build_flow_metadata()
    fig, lesion_burden, severity, lesion_centroid = generate_3d_liver(folder)
    prediction, confidence, _, risk_score = predict_liver_condition(folder)
    disease_name = _liver_disease_label(prediction)
    return {
        "liver_graph_html": fig.to_html(full_html=False),
        "liver_disease_type": disease_name,
        "liver_disease_name": disease_name,
        "liver_prediction": prediction,
        "liver_confidence": round(confidence, 2),
        "liver_model_method": ANALYSIS_MODEL_STACK,
        "liver_model_version": flow_meta["model_version"],
        "liver_risk_score": round(risk_score, 2),
        "liver_severity": severity,
        "liver_growth_percentage": round(lesion_burden, 2),
        "liver_lesion_centroid": lesion_centroid,
        "liver_pipeline_flow": flow_meta["flow_text"],
        "liver_result_highlight": _result_highlight(disease_name, lesion_burden, severity, confidence),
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
    return handlers[disease_type](folder)
