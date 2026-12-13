"""v11.1 final audit regression: cross-user isolation, admin, share/session
revocation, unauthenticated matrix, backup restore under live WAL."""
import re
from fastapi.testclient import TestClient
from backend.main import app

def _fresh():
    c = TestClient(app, raise_server_exceptions=False)
    c.cookies.clear(); c.headers.pop("X-CSRF-Token", None)
    return c

def _admin_and_user():
    # conftest user is first user (admin); create invited second user
    admin = TestClient(app)
    inv = admin.post("/api/admin/invitations", json={"role": "user", "days": 7})
    assert inv.status_code == 200, inv.text
    user = _fresh()
    import uuid
    name = "audit" + uuid.uuid4().hex[:8]
    r = user.post("/api/auth/register", json={"username": name, "password": "audit-password-123",
                                             "invite_token": inv.json()["invite_token"]})
    assert r.status_code == 200 and r.json()["role"] == "user", r.text
    user.headers["X-CSRF-Token"] = r.json()["csrf_token"]
    return admin, user

def test_unauthenticated_matrix():
    anon = _fresh()
    public = {"/", "/health", "/share/{token}", "/api/health", "/api/health/live",
              "/api/health/ready", "/api/auth/status", "/api/auth/register",
              "/api/auth/login", "/api/auth/password-reset",
              "/api/emergency/resources", "/api/v11/shared/{token}", "/api/v120/plans", "/landing",
              "/api/auth/oauth/status", "/api/auth/oauth/{provider}/start",
              "/api/auth/oauth/{provider}/callback", "/manifest.webmanifest",
              "/sw.js", "/.well-known/assetlinks.json"}
    spec = app.openapi()
    ops = [(m.upper(), p) for p, v in spec["paths"].items() for m in v]
    assert len(spec["paths"]) >= 160 and len(ops) >= 180
    for m, p in ops:
        if p in public: continue
        r = anon.request(m, re.sub(r"\{[^}]+\}", "x", p),
                         json={} if m in ("POST", "PUT", "PATCH") else None)
        assert r.status_code == 401, (m, p, r.status_code)

def test_cross_user_isolation_and_admin():
    admin, user = _admin_and_user()
    conv = admin.post("/api/v11/conversations", json={"title": "Admin private conv"}).json()["id"]
    admin.post(f"/api/v11/conversations/{conv}/messages", json={"message": "Who are you?"})
    assert admin.post("/api/memory", json={"key": "auditcolor", "value": "purple-xyz",
                                           "category": "pref"}).status_code == 200
    task = admin.post("/api/tasks", json={"title": "Admin private task", "description": "x",
                                         "agent": "research"}).json()
    assert user.get(f"/api/v11/conversations/{conv}").status_code == 404
    assert user.patch(f"/api/v11/conversations/{conv}", json={"title": "h"}).status_code == 404
    assert user.delete(f"/api/v11/conversations/{conv}?confirm=true").status_code == 404
    assert user.post(f"/api/v11/conversations/{conv}/share", json={}).status_code == 404
    assert "Admin private conv" not in user.get("/api/v11/conversations").text
    assert "purple-xyz" not in user.get("/api/memory").text
    user.delete("/api/memory/auditcolor?confirm=true")
    assert "purple-xyz" in admin.get("/api/memory").text
    assert user.get(f"/api/tasks/{task['id']}").status_code == 404
    user.delete(f"/api/tasks/{task['id']}?confirm=true")
    assert admin.get(f"/api/tasks/{task['id']}").status_code == 200
    for method, path, body in [("GET", "/api/admin/users", None),
                               ("POST", "/api/admin/invitations", {"role": "admin"}),
                               ("POST", "/api/permissions", {"key": "email_send", "enabled": True, "confirm": True}),
                               ("POST", "/api/backup", {}),
                               ("GET", "/api/mcp/servers", None),
                               ("POST", "/api/scheduler/background/start", {})]:
        r = user.request(method, path, json=body)
        assert r.status_code == 403, (method, path, r.status_code)

def test_share_and_session_revocation():
    admin, user = _admin_and_user()
    conv = admin.post("/api/v11/conversations", json={"title": "Share test"}).json()["id"]
    token = admin.post(f"/api/v11/conversations/{conv}/share", json={}).json()["token"]
    anon = _fresh()
    assert anon.get(f"/api/v11/shared/{token}").status_code == 200
    assert admin.delete(f"/api/v11/conversations/{conv}/share").status_code == 200
    assert anon.get(f"/api/v11/shared/{token}").status_code == 404
    assert anon.get("/api/v11/shared/not-a-real-token").status_code == 404
    assert user.post("/api/auth/sessions/revoke-all?confirm=true", json={}).status_code == 200
    assert user.get("/api/v11/conversations").status_code == 401

def test_backup_restore_live_and_frontend():
    admin = TestClient(app)
    bk = admin.post("/api/admin/backup", json={})
    assert bk.status_code == 200, bk.text
    r = admin.post("/api/admin/backup/restore",
                   json={"file": bk.json()["file"], "confirm": True})
    assert r.status_code == 200, r.text  # was 500 disk I/O (WAL copy defect)
    assert admin.get("/api/health").status_code == 200
    assert admin.get("/api/health").json()["version"] == "12.6.1"
    js = open("frontend/app.js", encoding="utf-8").read()
    assert "esc(d.download)" in js and 'href="${esc(d.download)}">Download</a>`}' not in js.split("makeBackup")[1][:300]
    assert ">v12.6.1<" in open("frontend/index.html", encoding="utf-8").read()
