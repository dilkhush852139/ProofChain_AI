import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent

# SQLite by default so the app runs with zero setup; set DATABASE_URL to a
# PostgreSQL URL (see docker-compose.yml) for the blueprint configuration.
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{BASE_DIR / 'proofchain.db'}")

SECRET_KEY = os.getenv("SECRET_KEY", "change-this-secret-in-production")
JWT_ALGORITHM = "HS256"
JWT_EXPIRE_MINUTES = int(os.getenv("JWT_EXPIRE_MINUTES", "720"))

STORAGE_DIR = Path(os.getenv("STORAGE_DIR", str(BASE_DIR / "storage")))
EVIDENCE_DIR = STORAGE_DIR / "evidence"
REPORT_DIR = STORAGE_DIR / "reports"
for _d in (EVIDENCE_DIR, REPORT_DIR):
    _d.mkdir(parents=True, exist_ok=True)

MAX_FILE_MB = int(os.getenv("MAX_FILE_MB", "25"))
ALLOWED_EXTENSIONS = {".pdf", ".jpg", ".jpeg", ".png"}

# Set to "false" to disable outbound lookups (offline / privacy mode).
ENABLE_WEB_CHECKS = os.getenv("ENABLE_WEB_CHECKS", "true").lower() == "true"

CORS_ORIGINS = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")

AGENT_VERSION = "1.0.0"
