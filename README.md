# Multi_Organ_Imaging_Workbench

Professional multi-organ clinical dashboard with a structured multi-organ AI pipeline for:
- Brain, heart, lung, and liver scan intake
- Tumor / lesion segmentation
- 2D-to-3D reconstruction
- Disease prediction and progression analysis
- Risk scoring and severity output
- Unified all-in-one upload flow with disease selector
- Separate progression workflow with disease selector
- Patient name registry saved on each upload/progression run

## Simple Tech Stack
- Python
- PyTorch / MONAI
- OpenCV
- Streamlit / Web App

## Core AI Pipeline
1. Input
   CT / MRI scans for Brain, Heart, Lung, and Liver
2. Segmentation
   Model target: `MedSAM`
   Output: highlighted tumor / lesion mask
3. 2D -> 3D Conversion
   Model target: `SAM-Med3D`
   Output: 3D organ visualization
4. Disease Progression / Prediction
   Model target: `3D U-Net`
   Output: prediction map, growth estimate, severity
5. Risk Scoring
   Model target: `XGBoost`
   Output: risk score percentage

## Project Structure
- `app.py`
  Flask routes and session flow
- `datasets/`
  Organ-specific training and fallback datasets
- `multi_organ_ai/analysis_service.py`
  Organ analysis orchestration
- `multi_organ_ai/progression_service.py`
  T1/T2 progression orchestration
- `multi_organ_ai/model_catalog.py`
  Central model-stack naming
- `organ_reconstruction/`
  2D-to-3D reconstruction and progression visualization modules
- `scan_processing/`
  Scan validation and preprocessing utilities
- `models/`
  Existing prediction backends and training scripts
- `templates/`
  Dashboard and UI templates

## Doctor Login
- Username: `doctor`
- Password: `doctor123`
- Multi-page flow:
  - `login.html` (login/register gateway)
  - `dashboard.html` (clinical app dashboard)
- Login mode asks only: username + password
- Register mode asks: doctor name, staff ID, hospital name, email, username, password
- Register creates local doctor account in `uploads/doctor_registry.json`

## Home Page Flow
- Single analysis form: patient name + disease type + files
- Separate progression form: patient name + progression disease type + T1/T2 files
- Profile card
- Recent patient history panel (saved in `uploads/patient_registry.json`)
- Full-screen 2D-to-3D reconstruction viewport
- Email export action for latest generated report

## Best Lung/Liver Model Workflow
The app automatically searches and uses the strongest available custom checkpoints first:
- `models/lung_best_model.keras`
- `models/liver_best_model.keras`

If these are not present, it falls back to transfer-based pretrained inference and finally heuristic logic.

## Train Your Own Best Models
Expected dataset layout:

`data/lung/normal`, `data/lung/abnormal`  
`data/liver/normal`, `data/liver/abnormal`

Train commands:

```bash
python models/train_lung_model.py
python models/train_liver_model.py
```

These scripts use transfer learning, validation AUC checkpointing, early stopping, and fine-tuning.

## Model Choice Rationale (from literature trend)
- `EfficientNet` transfer learning is selected as the default practical backbone for lung/liver slice classification due to strong accuracy/efficiency tradeoff.
- For full 3D segmentation-heavy pipelines, `nnU-Net` is a strong benchmark family and can be added in future if you want dedicated organ segmentation training.

## Email Export Configuration (Optional SMTP)
Set these environment variables for direct SMTP sending:

- `SMTP_HOST`
- `SMTP_PORT` (default `587`)
- `SMTP_USER`
- `SMTP_PASS`
- `SMTP_SENDER` (optional, defaults to SMTP_USER)

If SMTP is not configured, the app falls back to opening a `mailto:` draft.

## Deploy As A Public Website
This project is now set up to run on a hosting provider and generate a shareable link.

Included deployment files:
- `requirements.txt`
- `Procfile`
- `render.yaml`
- `wsgi.py`

### Local run
```bash
pip install -r requirements.txt
python app.py
```

### Render deployment
1. Push this repo to GitHub.
2. Create a new Web Service on Render.
3. Point it to this repository.
4. Render can auto-detect `render.yaml`, or use:
   - Build command: `pip install -r requirements.txt`
   - Start command: `gunicorn wsgi:application`
5. After deploy, Render gives you a public URL like:
   `https://multi-organ-workbench.onrender.com`

### Important note
Large AI/model files and writable upload storage may need extra hosting setup if you want long-term public use at scale.
