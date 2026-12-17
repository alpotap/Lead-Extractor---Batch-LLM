"""Optional password gate for hosting this app somewhere other than your own LAN.

Auth is entirely opt-in: it only turns on when LEAD_EXTRACTOR_AUTH_PASSWORD is set in the
environment. Leave it unset for local/LAN use and nothing changes. There's deliberately no
username or per-user account -- this is a single-user app, so one shared password plus a signed
cookie is enough, and it avoids needing a user database.

The cookie is a plain HMAC-signed token (issued_at + signature), not a JWT/itsdangerous session,
to avoid adding a dependency for something this small.
"""

from __future__ import annotations

import hashlib
import hmac
import os
import secrets
import time
from pathlib import Path

SESSION_COOKIE_NAME = "lead_extractor_session"
SESSION_MAX_AGE_SECONDS = 30 * 24 * 60 * 60  # 30 days

APP_ROOT = Path(__file__).resolve().parents[1]
_FALLBACK_SECRET_PATH = APP_ROOT / "config" / ".session_secret"


def auth_password() -> str:
    return os.environ.get("LEAD_EXTRACTOR_AUTH_PASSWORD", "").strip()


def auth_enabled() -> bool:
    return bool(auth_password())


def _session_secret() -> bytes:
    env_secret = os.environ.get("LEAD_EXTRACTOR_SESSION_SECRET", "").strip()
    if env_secret:
        return env_secret.encode("utf-8")
    # Local/dev fallback so restarting the app doesn't log everyone out just because no secret
    # was configured. A container whose filesystem doesn't persist across redeploys should set
    # LEAD_EXTRACTOR_SESSION_SECRET explicitly instead of relying on this file.
    _FALLBACK_SECRET_PATH.parent.mkdir(parents=True, exist_ok=True)
    if not _FALLBACK_SECRET_PATH.exists():
        _FALLBACK_SECRET_PATH.write_text(secrets.token_hex(32), encoding="utf-8")
    return _FALLBACK_SECRET_PATH.read_text(encoding="utf-8").strip().encode("utf-8")


def check_password(candidate: str) -> bool:
    expected = auth_password()
    return bool(expected) and hmac.compare_digest(candidate, expected)


def create_session_token() -> str:
    issued_at = str(int(time.time()))
    signature = hmac.new(_session_secret(), issued_at.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"{issued_at}.{signature}"


def verify_session_token(token: str) -> bool:
    if not token or "." not in token:
        return False
    issued_at, _, signature = token.partition(".")
    if not issued_at.isdigit():
        return False
    expected = hmac.new(_session_secret(), issued_at.encode("utf-8"), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(signature, expected):
        return False
    return (time.time() - int(issued_at)) < SESSION_MAX_AGE_SECONDS
