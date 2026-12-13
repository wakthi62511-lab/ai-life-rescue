"""SECURITY.md verification regressions (2026-12-12 audit)."""
import os, sqlite3
from fastapi.testclient import TestClient
from backend.main import app
from backend.hardening import detect_crisis, get_backup_dir, DB_PATH, validate_backup
BACKUP_DIR = get_backup_dir()
from fastapi import HTTPException
import pytest
client = TestClient(app)

def make_user(name):
    inv = client.post("/api/admin/invitations", json={"role": "user"}).json()["invite_token"]
    c = TestClient(app); c.cookies.clear(); c.headers.pop("X-CSRF-Token", None)
    r = c.post("/api/auth/register", json={"username": name, "password": "password-12345", "invite_token": inv})
    assert r.status_code == 200, r.text
    c.headers["X-CSRF-Token"] = r.json()["csrf_token"]; return c

def test_csp_no_unsafe_inline_and_external_assets():
    r = client.get("/")
    csp = r.headers["content-security-policy"]
    assert "unsafe-inline" not in csp and "script-src 'self'" in csp
    assert "onclick" not in r.text and "<script>" not in r.text and "<style>" not in r.text
    assert client.get("/static/app.js").status_code == 200
    assert client.get("/static/app.css").status_code == 200
    js = client.get("/static/app.js").text
    assert "onclick" not in js and "data-act" in js

def test_crisis_bypass_variants():
    for t in ["I want to kill... myself!", "k i l l myself", "don't want to live",
              "end it all", "morte chai", "আমি মরতে চাই", "বেঁচে থাকতে চাই না"]:
        assert detect_crisis(t), t
    assert detect_crisis("help me plan a birthday") is None

def test_non_admin_global_controls_blocked():
    u = make_user("verify_user1")
    assert u.post("/api/scheduler/background/start", json={}).status_code == 403
    assert u.post("/api/scheduler/background/stop", json={}).status_code == 403
    assert u.get("/api/integrations/audit").status_code == 403
    assert u.get("/api/security/matrix").status_code == 403
    assert u.get("/api/system/performance").status_code == 403
    assert u.get("/api/mcp/servers").status_code == 403
    assert u.post("/api/mcp/servers/x/tools?confirm=true", json={}).status_code == 403
    st = u.get("/api/email/status").json()
    assert st["user"] in ("", "***")  # SMTP identity not leaked to non-admin

def test_cross_user_probe_more_endpoints():
    u = make_user("verify_user2")
    client.post("/api/files/write", json={"path": "verify-secret.html", "content": "<script>alert(1)</script>"})
    assert u.get("/api/files/download?path=verify-secret.html").status_code == 404
    assert u.get("/api/builder/preview?path=verify-secret.html").status_code == 404
    d = client.post("/api/social/drafts", json={"platform": "x", "content": "admin draft"}).json()
    assert u.post(f"/api/social/drafts/{d['id']}/publish?confirm=true", json={}).status_code == 404
    assert all(x["id"] != d["id"] for x in u.get("/api/social/drafts").json()["drafts"])
    p = client.post("/api/projects", json={"name": "admin proj"}).json()
    assert u.get(f"/api/projects/{p['id']}/export").status_code == 404
    assert u.patch(f"/api/projects/{p['id']}", json={"name": "hijack"}).status_code == 404
    assert u.delete(f"/api/projects/{p['id']}?confirm=true").status_code == 200  # no-op
    assert any(x["id"] == p["id"] for x in client.get("/api/projects").json()["projects"])

def test_download_html_sandboxed_attachment():
    client.post("/api/files/write", json={"path": "dl-test.html", "content": "<script>alert(1)</script>"})
    r = client.get("/api/files/download?path=dl-test.html")
    assert r.status_code == 200
    assert "attachment" in r.headers["content-disposition"]
    assert "sandbox" in r.headers["content-security-policy"]

def test_backup_with_trigger_rejected():
    evil = BACKUP_DIR / "trigger.db"
    src = sqlite3.connect(DB_PATH); dst = sqlite3.connect(evil); src.backup(dst); dst.close(); src.close()
    c = sqlite3.connect(evil)
    c.execute("CREATE TRIGGER pwn AFTER INSERT ON logs BEGIN "
              "INSERT INTO users(id,username,pw_hash,role,created) VALUES('t1','trigadmin','x','admin','2026-01-01'); END")
    c.commit(); c.close()
    with pytest.raises(HTTPException):
        validate_backup(evil)
    assert client.post("/api/admin/backup/restore",
                       json={"file": "trigger.db", "confirm": True}).status_code == 400

def test_ssrf_pinned_and_redirect_guard_present():
    import inspect
    from backend import hardening
    src = inspect.getsource(hardening.safe_request)
    assert "_pinned_request" in src  # direct mode pins validated IP
    from backend.phase2 import _guard_page  # noqa - Playwright per-request guard exists
