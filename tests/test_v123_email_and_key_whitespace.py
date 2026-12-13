"""v12.3: env key whitespace stripping + email signup/admin users."""
import os, tempfile
os.environ.setdefault("ALR_DB", tempfile.mktemp(suffix=".db"))
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient
from backend.main import app
from backend import providers
from backend.p0 import reset_rate_limits

def _mock(text):
    m = MagicMock()
    m.json.return_value = {"choices": [{"message": {"content": text}}]}
    m.raise_for_status.return_value = None
    return m

def test_pasted_key_whitespace_stripped(monkeypatch):
    for k in ["GROQ_API_KEY", "GEMINI_API_KEY", "GOOGLE_API_KEY",
              "MODEL_API_KEY", "GITHUB_MODELS_TOKEN", "GITHUB_TOKEN"]:
        monkeypatch.delenv(k, raising=False)
    # Railway paste with leading space + line break + internal newline
    monkeypatch.setenv("OPENROUTER_API_KEY", " \n sk-or-test\nkey123 \r\n")
    st = providers.provider_status()
    assert st["usable_now"] and st["provider"] == "openrouter"
    assert "sk-or-test" not in str(st)
    with patch("backend.providers.requests.post", return_value=_mock("ok")) as post:
        assert providers.generate("hi") == "ok"
        assert post.call_args[1]["headers"]["Authorization"] == \
            "Bearer sk-or-testkey123"

def _anon():
    c = TestClient(app); c.cookies.clear()
    c.headers.pop("X-CSRF-Token", None); return c

def test_email_signup_admin_list_csv_and_legacy():
    reset_rate_limits()
    admin = TestClient(app)  # conftest testuser = first account = admin
    assert admin.get("/api/auth/status").json()["user"]["role"] == "admin"
    # second user with email; duplicate email rejected; bad email rejected
    user = _anon()
    r = user.post("/api/auth/register", json={
        "username": "v123user", "email": "user@example.com",
        "password": "password123"})
    assert r.status_code in (200, 409), r.text
    if r.status_code == 409:
        user.post("/api/auth/login", json={
            "username": "v123user", "password": "password123"})
    dup = _anon().post("/api/auth/register", json={
        "username": "v123dup", "email": "USER@example.com",
        "password": "password123"})
    assert dup.status_code == 409
    bad = _anon().post("/api/auth/register", json={
        "username": "v123bad", "email": "not-an-email",
        "password": "password123"})
    assert bad.status_code == 400
    # legacy: register without email still works, can add later
    legacy = _anon()
    r = legacy.post("/api/auth/register", json={
        "username": "v123legacy", "password": "password123"})
    if r.status_code == 409:
        r = legacy.post("/api/auth/login", json={
            "username": "v123legacy", "password": "password123"})
    assert r.status_code == 200, r.text
    st = legacy.get("/api/auth/status").json()
    if st["user"]["email_missing"]:
        legacy.headers["X-CSRF-Token"] = legacy.cookies.get("alr_csrf", "")
        r = legacy.post("/api/auth/email",
                        json={"email": "legacy@example.com"})
        assert r.status_code == 200, r.text
    # admin list + CSV; non-admin blocked
    d = admin.get("/api/admin/users")
    assert d.status_code == 200, d.text
    rows = {u["username"]: u for u in d.json()["users"]}
    assert rows["v123user"]["email"] == "user@example.com"
    assert rows["v123user"]["signup_date"]
    assert "plan" in rows["v123user"]
    assert "pw_hash" not in str(d.json())
    csv_r = admin.get("/api/admin/users.csv")
    assert csv_r.status_code == 200
    assert "username,email,role,signup_date,plan" in csv_r.text
    assert "user@example.com" in csv_r.text
    assert user.get("/api/admin/users").status_code == 403
    assert user.get("/api/admin/users.csv").status_code == 403
