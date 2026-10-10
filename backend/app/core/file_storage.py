"""
File/Object Storage for patient_documents (Phase 7)
======================================================
Local-disk storage under backend/storage/patient_documents/<patient_id>/.
Only the resulting file path/name is stored in the patient_documents
table — never raw bytes in the database. Swapping this for S3/Azure
Blob/etc. later only requires changing this module; callers only ever
use save_upload() / save_bytes().
"""

from __future__ import annotations

import os
import uuid

from fastapi import UploadFile

# backend/app/core/file_storage.py -> dirname x3 == backend/
STORAGE_ROOT = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    "storage",
    "patient_documents",
)


def _patient_dir(patient_id) -> str:
    d = os.path.join(STORAGE_ROOT, str(patient_id))
    os.makedirs(d, exist_ok=True)
    return d


def save_upload(upload_file: UploadFile, patient_id) -> tuple[str, str]:
    """Saves an uploaded file to disk. Returns (file_path, original_file_name)."""
    ext = os.path.splitext(upload_file.filename or "")[1]
    stored_name = f"{uuid.uuid4().hex}{ext}"
    dest = os.path.join(_patient_dir(patient_id), stored_name)
    with open(dest, "wb") as f:
        f.write(upload_file.file.read())
    return dest, (upload_file.filename or stored_name)


def save_bytes(data: bytes, patient_id, file_name: str) -> str:
    """Saves raw bytes (e.g. a generated PDF) to disk. Returns file_path."""
    dest = os.path.join(_patient_dir(patient_id), file_name)
    with open(dest, "wb") as f:
        f.write(data)
    return dest