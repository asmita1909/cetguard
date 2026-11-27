import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


def _flag(name, default="false"):
    return os.getenv(name, default).strip().lower() == "true"


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY") or "dev-only-secret-change-me"
    DATABASE = os.getenv("DATABASE_PATH", str(BASE_DIR / "instance" / "portal.db"))
    UPLOAD_FOLDER = str(BASE_DIR / "uploads")
    QR_FOLDER = str(BASE_DIR / "qr_codes")
    MAX_CONTENT_LENGTH = 10 * 1024 * 1024  # 10 MB upload limit
    USE_S3 = _flag("USE_S3")
    AWS_REGION = os.getenv("AWS_REGION", "")
    S3_BUCKET_NAME = os.getenv("S3_BUCKET_NAME", "")
    PUBLIC_BASE_URL = os.getenv("PUBLIC_BASE_URL", "").rstrip("/")
    DEMO_DATA = _flag("DEMO_DATA", "true")
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
