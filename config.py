import os
from pathlib import Path
from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env")


class Config:

    SECRET_KEY = os.getenv("SECRET_KEY")

    DATA_DIR = Path(os.getenv("CERTIFLOW_DATA_DIR") or BASE_DIR / "data").resolve()

    DATABASE_PATH = DATA_DIR / "certiflow.db"

    MAX_CONTENT_LENGTH = 10 * 1024 * 1024

    SESSION_COOKIE_HTTPONLY = True

    SESSION_COOKIE_SAMESITE = "Lax"

    SESSION_COOKIE_SECURE = (
        os.getenv("SESSION_COOKIE_SECURE", "false").lower()
        == "true"
    )

    # Email delivery configuration

    MAIL_MODE = os.getenv("MAIL_MODE", "preview")

    MAIL_SERVER = os.getenv(
        "MAIL_SERVER",
        "smtp.gmail.com"
    )

    MAIL_PORT = int(os.getenv("MAIL_PORT", "587"))

    MAIL_USERNAME = os.getenv("MAIL_USERNAME", "")

    MAIL_PASSWORD = os.getenv("MAIL_PASSWORD", "")

    MAIL_FROM = os.getenv("MAIL_FROM", MAIL_USERNAME)

    MAIL_USE_TLS = (
        os.getenv("MAIL_USE_TLS", "true").lower()
        == "true"
    )

    MAIL_TIMEOUT = 15

    MAIL_PREVIEW_DIR = DATA_DIR / "mail_preview"

    CERTIFICATE_DIR = DATA_DIR / "generated"
