import json
import hmac
import os
import smtplib
from datetime import datetime
from functools import wraps
from email.message import EmailMessage
from urllib.parse import quote

from flask import Flask, make_response, redirect, render_template, request, session, url_for
from scan_processing.upload_service import cleanup_scan_uploads, save_scan_uploads
from werkzeug.security import check_password_hash, generate_password_hash

APP_NAME = "Multi-Organ Clinical Imaging Workbench"
app = Flask(__name__, template_folder="templates", static_folder="static", static_url_path="/static")
app.secret_key = os.getenv("FLASK_SECRET_KEY", "dev-secret-key-change-in-production")
app.config["MAX_CONTENT_LENGTH"] = int(os.getenv("MAX_CONTENT_LENGTH", str(256 * 1024 * 1024)))

APP_ENV = os.getenv("APP_ENV", "development").strip().lower()
LOCAL_DOCTOR_USERNAME = "doctor" if APP_ENV != "production" else ""
LOCAL_DOCTOR_PASSWORD = "doctor123" if APP_ENV != "production" else ""
DOCTOR_USERNAME = os.getenv("DOCTOR_USERNAME", LOCAL_DOCTOR_USERNAME)
DOCTOR_PASSWORD = os.getenv("DOCTOR_PASSWORD", LOCAL_DOCTOR_PASSWORD)

UPLOAD_FOLDER = "uploads"
PATIENTS_FILE = os.path.join(UPLOAD_FOLDER, "patient_registry.json")
DOCTORS_FILE = os.path.join(UPLOAD_FOLDER, "doctor_registry.json")

HEART_UPLOAD_FOLDER = os.path.join(UPLOAD_FOLDER, "heart")
BRAIN_UPLOAD_FOLDER = os.path.join(UPLOAD_FOLDER, "brain")
LUNG_UPLOAD_FOLDER = os.path.join(UPLOAD_FOLDER, "lung")
LIVER_UPLOAD_FOLDER = os.path.join(UPLOAD_FOLDER, "liver")

HEART_T1_FOLDER = os.path.join(UPLOAD_FOLDER, "heart_t1")
HEART_T2_FOLDER = os.path.join(UPLOAD_FOLDER, "heart_t2")
BRAIN_T1_FOLDER = os.path.join(UPLOAD_FOLDER, "brain_t1")
BRAIN_T2_FOLDER = os.path.join(UPLOAD_FOLDER, "brain_t2")
LUNG_T1_FOLDER = os.path.join(UPLOAD_FOLDER, "lung_t1")
LUNG_T2_FOLDER = os.path.join(UPLOAD_FOLDER, "lung_t2")
LIVER_T1_FOLDER = os.path.join(UPLOAD_FOLDER, "liver_t1")
LIVER_T2_FOLDER = os.path.join(UPLOAD_FOLDER, "liver_t2")

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


def _load_patient_registry():
    if not os.path.exists(PATIENTS_FILE):
        return []
    try:
        with open(PATIENTS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, list):
            return data
    except (json.JSONDecodeError, OSError):
        pass
    return []


def _load_doctor_registry():
    if not os.path.exists(DOCTORS_FILE):
        return []
    try:
        with open(DOCTORS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, list):
            return data
    except (json.JSONDecodeError, OSError):
        pass
    return []


def _is_password_hash(password):
    return isinstance(password, str) and password.startswith(("scrypt:", "pbkdf2:"))


def _verify_registry_password(stored_password, submitted_password):
    if not isinstance(stored_password, str):
        return False
    if _is_password_hash(stored_password):
        try:
            return check_password_hash(stored_password, submitted_password)
        except ValueError:
            return False
    return hmac.compare_digest(
        stored_password.encode("utf-8"),
        submitted_password.encode("utf-8"),
    )


def _save_doctor_registry(entries):
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    with open(DOCTORS_FILE, "w", encoding="utf-8") as f:
        json.dump(entries, f, indent=2)


def _save_patient_registry(entries):
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    with open(PATIENTS_FILE, "w", encoding="utf-8") as f:
        json.dump(entries, f, indent=2)


def _register_patient(patient_name, disease_type, stage, clinical_status="recovering"):
    name = (patient_name or "").strip()
    if not name:
        return
    doctor = session.get("doctor_profile", {})
    entries = _load_patient_registry()
    entries.append(
        {
            "patient_name": name,
            "disease_type": disease_type,
            "stage": stage,
            "clinical_status": (clinical_status or "recovering").lower(),
            "doctor_username": doctor.get("username", ""),
            "doctor_name": doctor.get("name", ""),
            "timestamp": datetime.now().strftime("%d %b %Y, %I:%M %p"),
        }
    )
    _save_patient_registry(entries[-200:])


def _recent_patients(limit=10, doctor_username=None):
    entries = _load_patient_registry()
    if doctor_username:
        entries = [entry for entry in entries if entry.get("doctor_username") == doctor_username]
    return list(reversed(entries[-limit:]))


def _profile_snapshot():
    doctor = session.get("doctor_profile", {})
    username = doctor.get("username", "")
    entries = [e for e in _load_patient_registry() if e.get("doctor_username") == username]

    disease_counts = {}
    unique_patients = set()
    recovering = {}
    recovered = {}

    for entry in entries:
        p = entry.get("patient_name", "Unknown")
        d = entry.get("disease_type", "unknown")
        s = entry.get("clinical_status", "recovering")
        unique_patients.add(p)
        disease_counts[d] = disease_counts.get(d, 0) + 1
        if s == "recovered":
            recovered[p] = entry
            if p in recovering:
                recovering.pop(p, None)
        else:
            if p not in recovered:
                recovering[p] = entry

    case_studies = list(reversed(entries[-12:]))
    return {
        "total_cases": len(entries),
        "total_patients": len(unique_patients),
        "disease_counts": disease_counts,
        "recovering_patients": list(recovering.keys()),
        "recovered_patients": list(recovered.keys()),
        "case_studies": case_studies,
    }


def _set_last_report(patient_name, disease_type, stage, result):
    result_pairs = []
    for key, value in result.items():
        if key.endswith("_html"):
            continue
        result_pairs.append(f"{key}: {value}")
    session["last_report"] = {
        "timestamp": datetime.now().strftime("%d %b %Y, %I:%M %p"),
        "patient_name": patient_name or "Unknown",
        "disease_type": disease_type,
        "stage": stage,
        "result_lines": result_pairs,
    }


def _build_report_text():
    report = session.get("last_report")
    if not report:
        return "No report found in current session."
    lines = [
        f"Clinical Insight Report",
        f"Timestamp: {report.get('timestamp', 'N/A')}",
        f"Patient: {report.get('patient_name', 'Unknown')}",
        f"Disease Type: {report.get('disease_type', 'Unknown')}",
        f"Stage: {report.get('stage', 'Unknown')}",
        "",
        "Results:",
    ]
    lines.extend(report.get("result_lines", []))
    return "\n".join(lines)


def render_home(**kwargs):
    is_authenticated = bool(session.get("doctor_authenticated"))
    profile = session.get("doctor_profile", {})
    template_name = "dashboard.html" if is_authenticated else "login.html"
    
    # Check if there are any graph outputs to display
    has_output = any(key.endswith("_graph_html") for key in kwargs.keys())
    
    # Get profile data for dashboard
    profile_data = _profile_snapshot() if is_authenticated else None
    
    return render_template(
        template_name,
        app_name=APP_NAME,
        is_authenticated=is_authenticated,
        doctor_profile=profile,
        profile_data=profile_data,
        has_output=has_output,
        show_demo_credentials=APP_ENV != "production",
        **kwargs,
    )


def doctor_required(route_func):
    @wraps(route_func)
    def wrapper(*args, **kwargs):
        if not session.get("doctor_authenticated"):
            return render_home(login_error="Doctor authentication required.")
        return route_func(*args, **kwargs)

    return wrapper


@app.route("/plotly.min.js")
def plotly_js():
    from plotly.offline import get_plotlyjs

    response = make_response(get_plotlyjs())
    response.headers["Content-Type"] = "application/javascript"
    response.headers["Cache-Control"] = "public, max-age=86400"
    return response


@app.route("/")
def index():
    return render_home()


@app.route("/profile")
@doctor_required
def profile():
    return render_template(
        "profile.html",
        app_name=APP_NAME,
        doctor_profile=session.get("doctor_profile", {}),
        profile_data=_profile_snapshot(),
    )


@app.route("/doctor/login", methods=["POST"])
def doctor_login():
    auth_mode = request.form.get("auth_mode", "login").strip().lower()
    username = request.form.get("username", "").strip()
    password = request.form.get("password", "").strip()
    doctor_name = request.form.get("doctor_name", "").strip()
    staff_id = request.form.get("staff_id", "").strip()
    hospital_name = request.form.get("hospital_name", "").strip()
    doctor_email = request.form.get("doctor_email", "").strip()

    if not username or not password:
        return render_home(login_error="Username and password are required.")

    doctors = _load_doctor_registry()
    doctor_match = next((d for d in doctors if d.get("username") == username), None)

    if auth_mode == "register":
        if not doctor_name or not staff_id or not hospital_name or not doctor_email:
            return render_home(
                login_error="For registration, name, staff ID, hospital name, and email are required."
            )
        if doctor_match is not None:
            return render_home(login_error="Username already registered. Use login mode.")
        doctors.append(
            {
                "username": username,
                "password": generate_password_hash(password),
                "name": doctor_name,
                "staff_id": staff_id,
                "hospital_name": hospital_name,
                "doctor_email": doctor_email,
                "created_at": datetime.now().strftime("%d %b %Y, %I:%M %p"),
            }
        )
        _save_doctor_registry(doctors)
    else:
        default_ok = (
            bool(DOCTOR_USERNAME and DOCTOR_PASSWORD)
            and hmac.compare_digest(username.encode("utf-8"), DOCTOR_USERNAME.encode("utf-8"))
            and hmac.compare_digest(password.encode("utf-8"), DOCTOR_PASSWORD.encode("utf-8"))
        )
        registry_ok = doctor_match is not None and _verify_registry_password(
            doctor_match.get("password"), password
        )
        if not (default_ok or registry_ok):
            return render_home(login_error="Invalid credentials. Use Register mode if new.")
        if registry_ok:
            if not _is_password_hash(doctor_match.get("password")):
                doctor_match["password"] = generate_password_hash(password)
                _save_doctor_registry(doctors)
            doctor_name = doctor_match.get("name", doctor_name)
            staff_id = doctor_match.get("staff_id", staff_id)
            hospital_name = doctor_match.get("hospital_name", hospital_name)
            doctor_email = doctor_match.get("doctor_email", doctor_email)
        else:
            doctor_name = doctor_name or f"Dr. {username.title()}"
            staff_id = staff_id or "NA"
            hospital_name = hospital_name or "Clinical Network"

    session["doctor_authenticated"] = True
    session["doctor_profile"] = {
        "name": doctor_name,
        "username": username,
        "staff_id": staff_id,
        "department": "Diagnostic Imaging",
        "hospital": hospital_name,
        "email": doctor_email,
        "last_login": datetime.now().strftime("%d %b %Y, %I:%M %p"),
    }
    return redirect(url_for("index"))


@app.route("/doctor/logout", methods=["POST"])
def doctor_logout():
    session.clear()
    return redirect(url_for("index"))


@app.route("/analyze", methods=["POST"])
@doctor_required
def analyze():
    patient_name = request.form.get("patient_name", "").strip()
    disease_type = request.form.get("disease_type", "").strip().lower()
    clinical_status = request.form.get("clinical_status", "recovering").strip().lower()
    files = request.files.getlist("disease_files")

    disease_folder_map = {
        "heart": HEART_UPLOAD_FOLDER,
        "brain": BRAIN_UPLOAD_FOLDER,
        "lung": LUNG_UPLOAD_FOLDER,
        "liver": LIVER_UPLOAD_FOLDER,
    }

    if disease_type not in disease_folder_map:
        return render_home(result_error="Select a valid disease type.", selected_disease="heart")

    scan_folder = save_scan_uploads(files, disease_folder_map[disease_type])
    if not scan_folder:
        return render_home(
            result_error="Upload one or more PNG or JPG scan slices before running analysis.",
            selected_disease=disease_type,
        )

    if clinical_status not in ("recovering", "recovered"):
        clinical_status = "recovering"
    try:
        from multi_organ_ai.analysis_service import analyze_scan

        result = analyze_scan(disease_type, scan_folder)
    except ValueError as exc:
        return render_home(
            result_error=str(exc),
            selected_disease=disease_type,
        )
    finally:
        cleanup_scan_uploads(scan_folder)

    _register_patient(patient_name, disease_type, "analysis", clinical_status)
    _set_last_report(patient_name, disease_type, "analysis", result)
    return render_home(
        selected_disease=disease_type,
        analysis_patient_name=patient_name,
        **result,
    )


@app.route("/progression/run", methods=["POST"])
@doctor_required
def progression_run():
    patient_name = request.form.get("progression_patient_name", "").strip()
    progression_disease = request.form.get("progression_disease_type", "heart").strip().lower()
    clinical_status = request.form.get("progression_status", "recovering").strip().lower()
    t1_files = request.files.getlist("t1_files")
    t2_files = request.files.getlist("t2_files")

    if progression_disease not in ("heart", "brain", "lung", "liver"):
        return render_home(
            progression_error="Progression supports heart, brain, lung, and liver.",
            progression_selected_disease="heart",
        )

    if progression_disease == "heart":
        t1_folder = save_scan_uploads(t1_files, HEART_T1_FOLDER)
        t2_folder = save_scan_uploads(t2_files, HEART_T2_FOLDER)
    elif progression_disease == "brain":
        t1_folder = save_scan_uploads(t1_files, BRAIN_T1_FOLDER)
        t2_folder = save_scan_uploads(t2_files, BRAIN_T2_FOLDER)
    elif progression_disease == "lung":
        t1_folder = save_scan_uploads(t1_files, LUNG_T1_FOLDER)
        t2_folder = save_scan_uploads(t2_files, LUNG_T2_FOLDER)
    else:
        t1_folder = save_scan_uploads(t1_files, LIVER_T1_FOLDER)
        t2_folder = save_scan_uploads(t2_files, LIVER_T2_FOLDER)

    if not t1_folder or not t2_folder:
        if t1_folder:
            cleanup_scan_uploads(t1_folder)
        if t2_folder:
            cleanup_scan_uploads(t2_folder)
        return render_home(
            progression_error="Upload PNG or JPG slices for both T1 and T2 scans.",
            progression_selected_disease=progression_disease,
        )

    if clinical_status not in ("recovering", "recovered"):
        clinical_status = "recovering"
    try:
        if progression_disease == "heart":
            from multi_organ_ai.progression_service import progression_heart

            result = progression_heart(t1_folder, t2_folder)
        elif progression_disease == "brain":
            from multi_organ_ai.progression_service import progression_brain

            interval_value_text = request.form.get("interval_value", "1").strip()
            interval_unit = request.form.get("interval_unit", "week").strip().lower()
            try:
                interval_value = max(1, int(interval_value_text))
            except ValueError:
                interval_value = 1
            if interval_unit not in ("week", "month"):
                interval_unit = "week"
            result = progression_brain(t1_folder, t2_folder, interval_value, interval_unit)
        elif progression_disease == "lung":
            from multi_organ_ai.progression_service import progression_lung

            result = progression_lung(t1_folder, t2_folder)
        else:
            from multi_organ_ai.progression_service import progression_liver

            result = progression_liver(t1_folder, t2_folder)
    except ValueError as exc:
        return render_home(
            progression_error=str(exc),
            progression_selected_disease=progression_disease,
        )
    finally:
        cleanup_scan_uploads(t1_folder, t2_folder)

    _register_patient(patient_name, progression_disease, "progression", clinical_status)
    _set_last_report(patient_name, progression_disease, "progression", result)
    return render_home(
        progression_selected_disease=progression_disease,
        **result,
    )


@app.route("/report/export_email", methods=["POST"])
@doctor_required
def export_email():
    recipient_email = request.form.get("recipient_email", "").strip()
    if not recipient_email:
        return render_home(export_error="Recipient email is required for export.")

    report_text = _build_report_text()
    subject = f"Clinical Insight Report - {datetime.now().strftime('%d %b %Y')}"

    smtp_host = os.getenv("SMTP_HOST", "").strip()
    smtp_port = int(os.getenv("SMTP_PORT", "587"))
    smtp_user = os.getenv("SMTP_USER", "").strip()
    smtp_pass = os.getenv("SMTP_PASS", "").strip()
    smtp_sender = os.getenv("SMTP_SENDER", smtp_user).strip()

    if smtp_host and smtp_user and smtp_pass and smtp_sender:
        try:
            msg = EmailMessage()
            msg["Subject"] = subject
            msg["From"] = smtp_sender
            msg["To"] = recipient_email
            msg.set_content(report_text)

            with smtplib.SMTP(smtp_host, smtp_port, timeout=15) as server:
                server.starttls()
                server.login(smtp_user, smtp_pass)
                server.send_message(msg)
            return render_home(export_success=f"Report sent to {recipient_email}.")
        except Exception as exc:
            return render_home(export_error=f"SMTP failed: {exc}")

    mailto_link = f"mailto:{quote(recipient_email)}?subject={quote(subject)}&body={quote(report_text)}"
    return redirect(mailto_link)


@app.route("/report/download", methods=["GET"])
@doctor_required
def download_report():
    report_text = _build_report_text()
    timestamp = datetime.now().strftime("%Y%m%d_%H%M")
    response = make_response(report_text)
    response.headers["Content-Type"] = "text/plain; charset=utf-8"
    response.headers["Content-Disposition"] = f'attachment; filename="clinical_report_{timestamp}.txt"'
    return response


if __name__ == "__main__":
    port = int(os.getenv("PORT", "5000"))
    debug_mode = os.getenv("FLASK_DEBUG", "false").strip().lower() == "true"
    app.run(host="0.0.0.0", port=port, debug=debug_mode)
