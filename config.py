"""Application configuration.

Values are read from environment variables. A local ``.env`` file (see
``.env.example``) is loaded automatically if it exists.
"""
import os
import secrets
from datetime import timedelta

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


def _load_env_file(path):
    """Minimal .env loader (KEY=VALUE lines); real environment variables win."""
    if not os.path.isfile(path):
        return
    with open(path, encoding="utf-8") as handle:
        for raw in handle:
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            value = value.strip().strip('"').strip("'")
            os.environ.setdefault(key.strip(), value)


_load_env_file(os.path.join(BASE_DIR, ".env"))

# Placeholder values that must never be used as a real secret key.
_PLACEHOLDER_KEYS = {"", "change-me", "replace-with-a-long-random-string"}


def _secret_key():
    key = os.environ.get("SECRET_KEY", "").strip()
    if key in _PLACEHOLDER_KEYS:
        # No usable key configured: generate a random one for this run.
        # Sessions will be invalidated whenever the server restarts.
        return secrets.token_hex(32)
    return key


class Config:
    SECRET_KEY = _secret_key()
    DATABASE = os.environ.get("DATABASE_PATH") or os.path.join(BASE_DIR, "instance", "quiz.db")
    DEBUG = os.environ.get("FLASK_DEBUG", "0").strip().lower() in ("1", "true", "yes")
    HOST = "127.0.0.1"
    PORT = 5000

    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = False  # local development runs over plain HTTP
    PERMANENT_SESSION_LIFETIME = timedelta(hours=8)
    MAX_CONTENT_LENGTH = 64 * 1024
