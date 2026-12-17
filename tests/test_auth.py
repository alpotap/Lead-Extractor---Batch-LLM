"""Tests for the optional password gate in services/auth.py and its wiring in server.py.

Auth only turns on when LEAD_EXTRACTOR_AUTH_PASSWORD is set, so most of these tests set and
clear that env var explicitly via monkeypatch to cover both states.
"""

from __future__ import annotations

from typing import Any

import pytest

import server
from services import auth


def test_auth_disabled_by_default(client: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("LEAD_EXTRACTOR_AUTH_PASSWORD", raising=False)
    assert client.get("/api/auth/status").json() == {"enabled": False}
    # No cookie at all, and the app still answers normally -- unchanged local/LAN behavior.
    assert client.get("/api/contacts").status_code == 200


def test_protected_routes_require_login_once_enabled(client: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LEAD_EXTRACTOR_AUTH_PASSWORD", "hunter2")
    assert client.get("/api/auth/status").json() == {"enabled": True}

    api_response = client.get("/api/contacts")
    assert api_response.status_code == 401

    page_response = client.get("/", follow_redirects=False)
    assert page_response.status_code == 303
    assert page_response.headers["location"] == "/login"


def test_login_page_and_login_endpoint_are_exempt_from_the_gate(client: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LEAD_EXTRACTOR_AUTH_PASSWORD", "hunter2")
    assert client.get("/login").status_code == 200
    # A wrong password redirects back to the login page rather than erroring.
    wrong = client.post("/api/login", data={"password": "nope"}, follow_redirects=False)
    assert wrong.status_code == 303
    assert wrong.headers["location"] == "/login?error=1"
    assert server.SESSION_COOKIE_NAME not in wrong.cookies


def test_correct_password_sets_a_cookie_that_unlocks_the_app(client: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LEAD_EXTRACTOR_AUTH_PASSWORD", "hunter2")
    login = client.post("/api/login", data={"password": "hunter2"}, follow_redirects=False)
    assert login.status_code == 303
    assert login.headers["location"] == "/"
    assert server.SESSION_COOKIE_NAME in login.cookies

    # The same client now carries the cookie on subsequent requests.
    assert client.get("/api/contacts").status_code == 200
    assert client.get("/").status_code == 200


def test_logout_clears_the_cookie(client: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LEAD_EXTRACTOR_AUTH_PASSWORD", "hunter2")
    client.post("/api/login", data={"password": "hunter2"})
    assert client.get("/api/contacts").status_code == 200

    client.post("/api/logout", follow_redirects=False)
    assert client.get("/api/contacts").status_code == 401


def test_verify_session_token_rejects_tampered_or_expired_tokens(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LEAD_EXTRACTOR_SESSION_SECRET", "test-secret")
    token = auth.create_session_token()
    assert auth.verify_session_token(token) is True
    assert auth.verify_session_token(token + "x") is False
    assert auth.verify_session_token("not-a-real-token") is False
    assert auth.verify_session_token("") is False

    issued_at, _, signature = token.partition(".")
    ancient = f"{int(issued_at) - auth.SESSION_MAX_AGE_SECONDS - 1}.{signature}"
    assert auth.verify_session_token(ancient) is False
