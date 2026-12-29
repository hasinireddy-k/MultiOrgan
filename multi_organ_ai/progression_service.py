from multi_organ_ai.analysis_service import risk_band
from multi_organ_ai.model_catalog import PROGRESSION_MODEL_STACK, build_flow_metadata


def progression_heart(folder_t1, folder_t2):
    from organ_reconstruction.progression import compare_progression
    from scan_processing.scan_validation import validate_scan_folder

    flow_meta = build_flow_metadata()
    ok_t1, msg_t1 = validate_scan_folder(folder_t1, "heart")
    ok_t2, msg_t2 = validate_scan_folder(folder_t2, "heart")
    if not ok_t1 or not ok_t2:
        raise ValueError(msg_t1 or msg_t2)

    fig, metrics = compare_progression(folder_t1, folder_t2)
    return {
        "heart_progression_graph_html": fig.to_html(full_html=False, include_plotlyjs=False, config={"responsive": True, "displaylogo": False, "scrollZoom": True}),
        "heart_progression_disease_type": "Cardiac Tumor / Lesion",
        "heart_progression_model_method": PROGRESSION_MODEL_STACK,
        "heart_progression_model_version": flow_meta["model_version"],
        "heart_t1_burden": round(metrics["t1_burden"], 2),
        "heart_t2_burden": round(metrics["t2_burden"], 2),
        "heart_absolute_growth": round(metrics["absolute_change"], 2),
        "heart_relative_growth": round(metrics["relative_change"], 2),
        "heart_progression_severity": risk_band(metrics["t2_burden"]),
        "heart_growth_voxels": metrics["growth_voxels"],
        "heart_regression_voxels": metrics["regression_voxels"],
        "heart_progression_pipeline_flow": flow_meta["flow_text"],
    }


def progression_brain(folder_t1, folder_t2, interval_value, interval_unit):
    from organ_reconstruction.brain_progression import compare_brain_progression
    from scan_processing.scan_validation import validate_scan_folder

    flow_meta = build_flow_metadata()
    ok_t1, msg_t1 = validate_scan_folder(folder_t1, "brain")
    ok_t2, msg_t2 = validate_scan_folder(folder_t2, "brain")
    if not ok_t1 or not ok_t2:
        raise ValueError(msg_t1 or msg_t2)

    fig, metrics = compare_brain_progression(folder_t1, folder_t2)
    period_label = f"{interval_value} {interval_unit}{'' if interval_value == 1 else 's'}"
    monthly_scale = interval_value if interval_unit == "month" else interval_value / 4.345
    monthly_scale = monthly_scale if monthly_scale > 0 else 1.0
    normalized_monthly_growth = metrics["absolute_growth"] / monthly_scale

    return {
        "brain_progression_graph_html": fig.to_html(full_html=False, include_plotlyjs=False, config={"responsive": True, "displaylogo": False, "scrollZoom": True}),
        "brain_progression_disease_type": "Brain Tumor",
        "brain_progression_model_method": PROGRESSION_MODEL_STACK,
        "brain_progression_model_version": flow_meta["model_version"],
        "brain_t1_burden": round(metrics["t1_burden"], 2),
        "brain_t2_burden": round(metrics["t2_burden"], 2),
        "brain_absolute_growth": round(metrics["absolute_growth"], 2),
        "brain_relative_growth": round(metrics["relative_growth"], 2),
        "brain_progression_severity": risk_band(metrics["t2_burden"]),
        "brain_growth_voxels": metrics["growth_voxels"],
        "brain_regression_voxels": metrics["regression_voxels"],
        "progression_period_label": period_label,
        "brain_monthly_growth": round(normalized_monthly_growth, 2),
        "brain_progression_pipeline_flow": flow_meta["flow_text"],
    }


def progression_lung(folder_t1, folder_t2):
    from organ_reconstruction.lung_progression import compare_lung_progression
    from scan_processing.scan_validation import validate_scan_folder

    flow_meta = build_flow_metadata()
    ok_t1, msg_t1 = validate_scan_folder(folder_t1, "lung")
    ok_t2, msg_t2 = validate_scan_folder(folder_t2, "lung")
    if not ok_t1 or not ok_t2:
        raise ValueError(msg_t1 or msg_t2)

    fig, metrics = compare_lung_progression(folder_t1, folder_t2)
    return {
        "lung_progression_graph_html": fig.to_html(full_html=False, include_plotlyjs=False, config={"responsive": True, "displaylogo": False, "scrollZoom": True}),
        "lung_progression_disease_type": "Pulmonary Nodule / Lung Lesion",
        "lung_progression_model_method": PROGRESSION_MODEL_STACK,
        "lung_progression_model_version": flow_meta["model_version"],
        "lung_t1_risk": round(metrics["t1_burden"], 2),
        "lung_t2_risk": round(metrics["t2_burden"], 2),
        "lung_absolute_growth": round(metrics["absolute_growth"], 2),
        "lung_relative_growth": round(metrics["relative_growth"], 2),
        "lung_progression_severity": risk_band(metrics["t2_burden"]),
        "lung_growth_voxels": metrics["growth_voxels"],
        "lung_regression_voxels": metrics["regression_voxels"],
        "lung_progression_pipeline_flow": flow_meta["flow_text"],
    }


def progression_liver(folder_t1, folder_t2):
    from organ_reconstruction.liver_progression import compare_liver_progression
    from scan_processing.scan_validation import validate_scan_folder

    flow_meta = build_flow_metadata()
    ok_t1, msg_t1 = validate_scan_folder(folder_t1, "liver")
    ok_t2, msg_t2 = validate_scan_folder(folder_t2, "liver")
    if not ok_t1 or not ok_t2:
        raise ValueError(msg_t1 or msg_t2)

    fig, metrics = compare_liver_progression(folder_t1, folder_t2)
    return {
        "liver_progression_graph_html": fig.to_html(full_html=False, include_plotlyjs=False, config={"responsive": True, "displaylogo": False, "scrollZoom": True}),
        "liver_progression_disease_type": "Hepatic Lesion / Liver Tumor",
        "liver_progression_model_method": PROGRESSION_MODEL_STACK,
        "liver_progression_model_version": flow_meta["model_version"],
        "liver_t1_risk": round(metrics["t1_burden"], 2),
        "liver_t2_risk": round(metrics["t2_burden"], 2),
        "liver_absolute_growth": round(metrics["absolute_growth"], 2),
        "liver_relative_growth": round(metrics["relative_growth"], 2),
        "liver_progression_severity": risk_band(metrics["t2_burden"]),
        "liver_growth_voxels": metrics["growth_voxels"],
        "liver_regression_voxels": metrics["regression_voxels"],
        "liver_progression_pipeline_flow": flow_meta["flow_text"],
    }
