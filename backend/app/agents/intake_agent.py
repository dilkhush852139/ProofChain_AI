"""Agent 1 - Evidence Intake Agent.

Validates the file, fingerprints it with SHA-256 and issues an evidence ID.
Inside the workflow it also RE-HASHES the stored file and compares it with the
hash captured at upload time, which gives a basic chain-of-custody check.

Note: a hash identifies the bytes we received. It does not prove the document
was genuine before it was uploaded.
"""
import hashlib
from datetime import datetime
from pathlib import Path

from ..config import ALLOWED_EXTENSIONS, MAX_FILE_MB

AGENT_NAME = "Evidence Intake Agent"


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def validate_upload(file_name: str, size: int) -> tuple[bool, str]:
    ext = Path(file_name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        return False, f"Unsupported file type '{ext}'. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}"
    if size == 0:
        return False, "File is empty"
    if size > MAX_FILE_MB * 1024 * 1024:
        return False, f"File exceeds {MAX_FILE_MB} MB limit"
    return True, "ok"


def make_evidence_id(sequence: int) -> str:
    return f"PC-{datetime.utcnow().year}-{sequence:03d}"


def run(state: dict) -> dict:
    path = state["file_path"]
    current_hash = sha256_file(path)
    expected = state.get("expected_hash")
    integrity_ok = expected is None or expected == current_hash
    notes = []
    if expected and not integrity_ok:
        notes.append("Stored file hash differs from the hash recorded at upload. Evidence may have been modified after collection.")
    return {
        "intake": {
            "evidence_id": state["evidence_id"],
            "sha256": current_hash,
            "expected_sha256": expected,
            "integrity_ok": integrity_ok,
            "size_bytes": Path(path).stat().st_size,
            "notes": notes,
            "checked_at": datetime.utcnow().isoformat() + "Z",
        }
    }
