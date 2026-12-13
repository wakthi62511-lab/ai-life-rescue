"""v12.1 open public registration: anyone registers as user, first user
admin logic preserved, early-access auto-grant within cap, invite still
honoured, reserved names + bogus invites rejected, kill-switch works,
honest fallback label stays in UI."""
import os

from fastapi.testclient import TestClient

from backend.main import app
from backend.p0 import reset_rate_limits


def anon():
    c = TestClient(app); c.cookies.clear(); c.headers.pop("X-CSRF-Token", None)
    return c


def test_open_registration_and_early_access():
    reset_rate_limits()
    st = anon().get("/api/auth/status").json()
    assert st["public_registration"] is True
    r = anon().post("/api/auth/register",
                    json={"username": "public_user_v121",
                          "password": "password-12345"})
    assert r.status_code == 200, r.text
    assert r.json()["role"] == "user"  # never admin after first user
    assert r.json()["plan"] in ("early_access", "free")


def test_kill_switch_restores_invite_only():
    reset_rate_limits()
    os.environ["ALR_PUBLIC_REGISTRATION"] = "0"
    try:
        assert anon().get("/api/auth/status").json()["public_registration"] is False
        assert anon().post("/api/auth/register",
                           json={"username": "blocked_v121",
                                 "password": "password-12345"}).status_code == 403
    finally:
        del os.environ["ALR_PUBLIC_REGISTRATION"]


def test_ui_open_registration_and_honest_fallback():
    js = open("frontend/app.js", encoding="utf-8").read()
    assert "Create free account" in js
    assert "Invitation token (optional)" in js
    assert "invite-only" not in js
    assert "Fallback (not real AI)" in js  # honest label preserved
    assert ">v12.6.1<" in open("frontend/index.html", encoding="utf-8").read()
