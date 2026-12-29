# Multi-Organ Imaging Workbench

A Python-based medical-imaging workflow prototype for exploring scan intake, image processing, 2D-to-3D visualization, and progression-oriented comparisons across brain, heart, lung, and liver use cases.

> **Research / learning prototype:** This repository is not a medical device and must not be used for diagnosis, treatment decisions, or clinical risk assessment. Outputs require validation by qualified professionals.

## Problem and project goal

Medical imaging workflows can involve several tools and separate steps for viewing scans, comparing studies, and preparing reports. This project explores a unified interface for organizing those steps and experimenting with image-analysis components.

## Intended workflow

1. **Scan intake:** Select an organ and provide the relevant CT or MRI input.
2. **Preprocessing:** Validate and prepare uploaded images for downstream processing.
3. **Analysis:** Route the selected organ workflow to the available analysis backend.
4. **Visualization:** Explore image slices and 2D-to-3D reconstruction outputs where supported.
5. **Progression comparison:** Compare two time-point inputs (for example, T1 and T2) where the workflow supports it.
6. **Reporting:** Review the generated output and export a report where configured.

The available models and outputs depend on the installed checkpoints, datasets, and configured backend. A model name in the code or architecture plan does not mean a trained, clinically validated model is included.

## Technology

- Python
- Flask
- PyTorch / MONAI (where configured)
- OpenCV
- HTML, CSS, and JavaScript templates
- Model-specific training and inference utilities

## Repository layout

| Path | Responsibility |
|---|---|
| `app.py` | Flask application and request/session flow |
| `scan_processing/` | Scan validation and preprocessing |
| `multi_organ_ai/` | Analysis and progression orchestration |
| `organ_reconstruction/` | 2D-to-3D and visualization modules |
| `models/` | Model utilities, training scripts, and available checkpoints |
| `datasets/` | Organ-specific data and fallback resources |
| `templates/` | Web interface templates |

## Run locally

### Requirements
- Python 3.10+ (use a version supported by the installed ML dependencies)
- pip

### Setup

```bash
git clone https://github.com/hasinireddy-k/MultiOrgan.git
cd MultiOrgan

python -m venv .venv
```

Activate the environment:

**Windows PowerShell**
```powershell
.\.venv\Scripts\Activate.ps1
```

**macOS / Linux**
```bash
source .venv/bin/activate
```

Install dependencies and start the application:

```bash
pip install -r requirements.txt
python app.py
```

Open the local address printed by Flask in the terminal.

## Render deployment

The included `render.yaml` defines the web service. Production mode disables the local demo login; create an account with the Register option after deployment. The free service uses an ephemeral filesystem, so uploaded scans and the JSON case registry are not durable and may be lost after a restart or redeploy. Do not use it for real patient data.

## Model and data setup

Some analysis paths depend on local datasets or trained checkpoints. Review the scripts under `models/` and the expected dataset layout before running training. Do not assume that a checkpoint is present simply because a model path is referenced in the code.

The `*_best_model.keras` files referenced by the training scripts are not included in this repository. The current 3D surfaces are made from intensity-threshold masks, and the fallback scores are heuristics; they are not validated organ or lesion segmentations. A 2D classifier checkpoint cannot provide the voxel masks needed for a reliable 3D surface. For proper pretrained segmentation, provide a volumetric NIfTI or complete DICOM series with its geometry, then configure a modality- and target-matched segmentation model. PNG/JPG slice stacks do not carry enough spacing/orientation metadata for physically accurate 3D measurements.

The web analysis route accepts PNG/JPG slices from image datasets without requiring a CT/MRI selector. It currently uses unvalidated image-processing heuristics because compatible pretrained classifiers are not bundled. Findings and scores can be wrong and must not be used for diagnosis or treatment decisions. Exploratory reconstruction and progression outputs are also unvalidated.

Never commit private patient data, credentials, local uploads, or large datasets unless redistribution is permitted. Use synthetic or properly de-identified samples for demonstrations.

## Security and privacy

- Production mode disables the local demo credentials; use registered accounts instead.
- New account passwords are hashed, and legacy plaintext passwords are upgraded after successful login.
- Store secrets in environment variables and keep them out of Git.
- Restrict access to uploaded scans and generated reports.
- Define retention and deletion behavior before handling real user data.
- Add authentication, authorization, and audit logging before any real-world deployment.

## Testing and validation

Before presenting model performance, document the dataset source, preprocessing, train/validation/test split, evaluation metrics, and model checkpoint used. Do not report heuristic or placeholder outputs as trained-model predictions.

## Current limitations and next steps

- Model availability varies by organ and local checkpoint configuration.
- Clinical validity and diagnostic performance have not been established.
- Scanned-image preprocessing, robust DICOM handling, and reproducible evaluation need further validation.
- Add automated tests for upload validation, preprocessing, and analysis routes.
- Add sample screenshots using synthetic or approved de-identified data.

---

This project is an engineering exploration of multi-organ imaging workflows and visualization, not a clinically validated diagnostic system.
