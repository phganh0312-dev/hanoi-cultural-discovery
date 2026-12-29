from fastapi import Response

from app.routers.auth import set_auth_cookie
from app.security import access_token_ttl_minutes


def test_remembered_login_defaults_to_one_year(monkeypatch):
    monkeypatch.delenv("AUTH_REMEMBER_JWT_TTL_MINUTES", raising=False)

    assert access_token_ttl_minutes(remember_me=True) == 525600


def test_remembered_login_cookie_persists_for_one_year(monkeypatch):
    monkeypatch.setenv("APP_ENV", "development")
    monkeypatch.setenv("AUTH_COOKIE_SECURE", "false")
    monkeypatch.setenv("AUTH_COOKIE_SAMESITE", "lax")
    monkeypatch.delenv("AUTH_REMEMBER_JWT_TTL_MINUTES", raising=False)
    response = Response()

    set_auth_cookie(response, "test-token", remember_me=True)

    cookie = response.headers["set-cookie"]
    assert "hcd_session=test-token" in cookie
    assert "Max-Age=31536000" in cookie
    assert "HttpOnly" in cookie
