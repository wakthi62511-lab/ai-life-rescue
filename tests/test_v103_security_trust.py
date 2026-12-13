"""v10.3 security/trust: host allowlist, body cap, request-id sanitisation,
constant-work login, password length cap, security headers on early rejects,
badge. Non-destructive, local TestClient only."""
import os
os.environ.setdefault("ALR_DB", "/tmp/alr_test_v103.db")
from fastapi.testclient import TestClient
from backend.main import app
c = TestClient(app)


def test_badge_v103():
    assert ">v12.6.1<" in open("frontend/index.html", encoding="utf-8").read()
    assert c.get("/api/health").json()["version"] == "12.6.1"


def test_host_allowlist_blocks_rebinding_host():
    r = c.get("/api/health", headers={"host": "evil.example.com"})
    assert r.status_code == 403
    assert r.headers.get("x-content-type-options") == "nosniff"
    assert r.headers.get("x-frame-options") == "DENY"
    # localhost host still works
    assert c.get("/api/health", headers={"host": "127.0.0.1:8000"}).status_code == 200


def test_body_size_cap():
    big = "x" * (13 * 1024 * 1024)
    r = c.post("/api/auth/login", content=big,
               headers={"content-type": "application/json"})
    assert r.status_code == 413


def test_request_id_sanitised():
    r = c.get("/api/health", headers={"x-request-id": "bad id\r\nInjected: 1"})
    assert r.status_code == 200
    rid = r.headers.get("x-request-id", "")
    assert rid and all(ch.isalnum() or ch in "._-" for ch in rid)
    r2 = c.get("/api/health", headers={"x-request-id": "good-id_123"})
    assert r2.headers.get("x-request-id") == "good-id_123"


def test_cross_origin_reject_has_security_headers():
    r = c.get("/api/auth/status", headers={"origin": "https://evil.example.com"})
    assert r.status_code == 403
    assert r.headers.get("x-content-type-options") == "nosniff"
    assert r.headers.get("referrer-policy") == "no-referrer"


def test_unknown_user_login_rejected_and_password_cap():
    anon = TestClient(app); anon.cookies.clear(); anon.headers.pop('X-CSRF-Token', None)
    r = anon.post("/api/auth/login", json={"username": "no_such_user_xyz",
                                           "password": "whatever123"})
    assert r.status_code == 401
    r = anon.post("/api/auth/login", json={"username": "no_such_user_xyz",
                                           "password": "x" * 300})
    assert r.status_code == 401
    r = anon.post("/api/auth/register", json={"username": "cap_test_user",
                                              "password": "x" * 300})
    assert r.status_code in (400, 403)  # cap or invite-only, never created
    assert anon.post("/api/auth/login", json={"username": "cap_test_user",
                                              "password": "x" * 300}).status_code == 401


def test_security_headers_present():
    r = c.get("/api/health")
    assert r.headers.get("x-content-type-options") == "nosniff"
    assert r.headers.get("x-frame-options") == "DENY"
    assert "default-src 'self'" in r.headers.get("content-security-policy", "")
    assert r.headers.get("cache-control") == "no-store"


def test_unauthenticated_api_still_401():
    anon = TestClient(app); anon.cookies.clear(); anon.headers.pop('X-CSRF-Token', None)
    assert anon.get("/api/memory").status_code == 401
    assert anon.get("/api/agents").status_code == 401
