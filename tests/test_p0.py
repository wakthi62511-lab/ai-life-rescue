"""P0 tests: auth, CSRF/headers, rate limit, emergency, auto-backup drill."""
import os, tempfile
os.environ.setdefault("ALR_DB", tempfile.mktemp(suffix=".db"))
from fastapi.testclient import TestClient
from backend.main import app
from backend.p0 import hash_password, verify_password, reset_rate_limits

client = TestClient(app)  # authenticated via conftest

def anon():
    c = TestClient(app)
    c.cookies.clear()
    c.headers.pop("X-CSRF-Token", None)
    return c

def test_password_hashing():
    h = hash_password("correct horse battery")
    assert h.startswith("pbkdf2_sha256$600000$") and "correct" not in h
    assert verify_password("correct horse battery", h)
    assert not verify_password("wrong", h)

def test_unauthenticated_api_blocked_public_allowed():
    a = anon()
    assert a.get("/api/health").status_code == 200
    assert a.get("/api/emergency/resources").status_code == 200
    assert a.get("/api/tasks").status_code == 401
    assert a.post("/api/chat", json={"message": "hi"}).status_code == 401
    assert a.get("/api/auth/status").json()["authenticated"] is False

def test_register_login_logout_flow():
    a = anon()
    # public registration disabled after admin: invite required
    assert a.post("/api/auth/register", json={"username": "p0user", "password": "p0-password-99"}).status_code == 403
    inv = client.post("/api/admin/invitations", json={"role": "user"}).json()["invite_token"]
    r = a.post("/api/auth/register", json={"username": "p0user", "password": "p0-password-99", "invite_token": inv})
    assert r.status_code == 200 and r.json()["csrf_token"]
    assert "httponly" in r.headers.get("set-cookie", "").lower()
    assert a.get("/api/auth/status").json()["authenticated"] is True
    assert a.get("/api/tasks").status_code == 200
    # duplicate + weak password + wrong login
    inv2 = client.post("/api/admin/invitations", json={"role": "user"}).json()["invite_token"]
    assert anon().post("/api/auth/register", json={"username": "p0user", "password": "p0-password-99", "invite_token": inv2}).status_code == 409
    assert anon().post("/api/auth/register", json={"username": "weakpw", "password": "short", "invite_token": inv2}).status_code == 400
    assert anon().post("/api/auth/login", json={"username": "p0user", "password": "nope-nope"}).status_code == 401
    # logout needs CSRF header (cookie present on a, header not)
    assert a.post("/api/auth/logout").status_code == 403
    a.headers["X-CSRF-Token"] = r.json()["csrf_token"]
    assert a.post("/api/auth/logout").status_code == 200
    assert a.get("/api/tasks").status_code == 401
    # login again works
    b = anon()
    assert b.post("/api/auth/login", json={"username": "p0user", "password": "p0-password-99"}).status_code == 200
    assert b.get("/api/tasks").status_code == 200

def test_csrf_required_for_state_changing():
    c = TestClient(app)
    c.headers.pop("X-CSRF-Token", None)
    assert c.post("/api/tasks", json={"title": "csrf check"}).status_code == 403
    c.headers["X-CSRF-Token"] = "wrong-token"
    assert c.post("/api/tasks", json={"title": "csrf check"}).status_code == 403
    assert client.post("/api/tasks", json={"title": "csrf ok task"}).status_code == 200

def test_security_headers():
    r = client.get("/api/health")
    assert r.headers["x-content-type-options"] == "nosniff"
    assert r.headers["x-frame-options"] == "DENY"
    assert "frame-ancestors 'none'" in r.headers["content-security-policy"]
    assert r.headers["referrer-policy"] == "no-referrer"

def test_login_rate_limit():
    reset_rate_limits()
    a = anon()
    codes = [a.post("/api/auth/login", json={"username": "ratelimituser", "password": "bad-password"}).status_code
             for _ in range(12)]
    assert 429 in codes and codes[0] == 401
    reset_rate_limits()

def test_emergency_resources_verified_and_safe():
    d = anon().get("/api/emergency/resources").json()
    nums = {r["number"] for r in d["resources"]}
    assert {"999", "16263", "109", "1098", "09612-119911"} <= nums
    assert d["last_verified"] and d["sources"]
    assert "cannot call" in d["disclaimer"]
    kpr = [r for r in d["resources"] if r["number"] == "09612-119911"][0]
    assert "3pm-3am" in kpr["hours"] and "not 24/7" in kpr["hours"]
    assert any("999" in x for x in d["crisis_support"])

def test_emergency_contacts_crud():
    r = client.post("/api/emergency/contacts", json={"name": "Family", "phone": "+8801700000000", "relation": "family"})
    assert r.status_code == 200
    cid = r.json()["id"]
    assert any(c["id"] == cid for c in client.get("/api/emergency/contacts").json()["contacts"])
    assert client.post("/api/emergency/contacts", json={"name": "Bad", "phone": "abc"}).status_code == 400
    assert client.delete(f"/api/emergency/contacts/{cid}").status_code == 400
    assert client.delete(f"/api/emergency/contacts/{cid}?confirm=true").json()["ok"]
    assert anon().get("/api/emergency/contacts").status_code == 401

def test_auto_backup_and_restore_drill():
    d = client.post("/api/backup/auto/run").json()
    assert d["ok"] and d["path"].startswith("auto-backup-") and d["size"] > 0
    st = client.get("/api/backup/auto/status").json()
    assert st["interval_sec"] > 0 and st["backups"]
    drill = client.post("/api/backup/drill").json()
    assert drill["ok"] and drill["integrity"] == "ok" and drill["live_db_touched"] is False
    assert "users" in drill["tables"] and drill["counts"]["users"] >= 1

def test_dockerfile_binds_localhost_nonroot():
    df = open("Dockerfile").read()
    assert "127.0.0.1" in df and '"0.0.0.0"' not in df.replace("${ALR_HOST:-127.0.0.1}", "")
    assert "USER " in df

def test_requirements_pinned():
    lines = [l.strip() for l in open("requirements.txt") if l.strip() and not l.startswith("#")]
    assert lines and all("==" in l for l in lines)
