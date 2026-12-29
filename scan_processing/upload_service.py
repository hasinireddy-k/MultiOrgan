"""Safe, isolated storage for one request's scan uploads."""

import os
import shutil
import tempfile

from werkzeug.utils import secure_filename

ALLOWED_SCAN_EXTENSIONS = {".png", ".jpg", ".jpeg"}


def save_scan_uploads(files, target_folder):
    """Save supported scans into a unique directory and return its path."""
    valid_files = [file for file in files if file and file.filename]
    if not valid_files:
        return None

    os.makedirs(target_folder, exist_ok=True)
    job_folder = tempfile.mkdtemp(prefix="run-", dir=target_folder)
    saved_names = set()
    saved_count = 0
    for index, file in enumerate(valid_files):
        safe_name = secure_filename(file.filename)
        extension = os.path.splitext(safe_name)[1].lower()
        if not safe_name or extension not in ALLOWED_SCAN_EXTENSIONS:
            continue

        output_name = safe_name
        if output_name.casefold() in saved_names:
            output_name = f"{index:04d}_{safe_name}"
        saved_names.add(output_name.casefold())
        file.save(os.path.join(job_folder, output_name))
        saved_count += 1

    if not saved_count:
        shutil.rmtree(job_folder, ignore_errors=True)
        return None
    return job_folder


def cleanup_scan_uploads(*folders):
    for folder in folders:
        if folder:
            shutil.rmtree(folder, ignore_errors=True)
