"""Master security fix tests: isolation, SSRF, crisis, Bangla, backup, MCP."""
import os, sqlite3, tempfile
os.environ.setdefault("ALR_DB", tempfile.mktemp(suffix=".db"))
os.environ.setdefault("ALR_BACKUP_DIR", tempfile.mkdtemp())
from fastapi.testclient import TestClient
from backend.main import app
from backend.hardening import detect_crisis, validate_public_url
from fastapi import HTTPException
import pytest

client = TestClient(app)  # admin via conftest

def make_user(name):
    inv = client.post("/api/admin/invitations", json={"role": "user"}).json()["invite_token"]
    c = TestClient(app); c.cookies.clear(); c.headers.pop("X-CSRF-Token", None)
    r = c.post("/api/auth/register", json={"username": name, "password": "password-12345",
                                           "invite_token": inv})
    assert r.status_code == 200, r.text
    c.headers["X-CSRF-Token"] = r.json()["csrf_token"]
    return c

def test_registration_open_public():
    # v12.4: anyone can register; bogus invite + reserved names rejected.
    a = TestClient(app); a.cookies.clear(); a.headers.pop("X-CSRF-Token", None)
    r = a.post("/api/auth/register",
               json={"username": "open_user1", "password": "password-12345"})
    assert r.status_code == 200 and r.json()["role"] == "user", r.text
    assert r.json()["plan"] in ("early_access", "free")
    b = TestClient(app); b.cookies.clear(); b.headers.pop("X-CSRF-Token", None)
    assert b.post("/api/auth/register",
                  json={"username": "sneaky", "password": "password-12345",
                        "invite_token": "bogus"}).status_code == 403
    assert b.post("/api/auth/register",
                  json={"username": "admin", "password": "password-12345"}).status_code == 400

def test_user_isolation_tasks_memory_files_contacts():
    u2 = make_user("iso_user2")
    tid = client.post("/api/tasks", json={"title": "admin secret task"}).json()["id"]
    assert all(t["id"] != tid for t in u2.get("/api/tasks").json()["tasks"])
    assert u2.get(f"/api/tasks/{tid}").status_code == 404
    assert u2.delete(f"/api/tasks/{tid}?confirm=true").status_code == 200  # no-op, not deleted
    assert client.get(f"/api/tasks/{tid}").status_code == 200
    client.post("/api/memory", json={"key": "iso-key", "value": "admin value"})
    u2.post("/api/memory", json={"key": "iso-key", "value": "user2 value"})
    assert {m["value"] for m in u2.get("/api/memory").json()["memory"]
            if m["key"] == "iso-key"} == {"user2 value"}
    client.post("/api/files/write", json={"path": "iso-secret.txt", "content": "admin only"})
    assert u2.get("/api/files/read?path=iso-secret.txt").status_code == 404
    assert all(f["path"] != "iso-secret.txt" for f in u2.get("/api/files").json()["files"])
    cid = client.post("/api/emergency/contacts",
                      json={"name": "AdminFam", "phone": "+8801700000001"}).json()["id"]
    assert all(c["id"] != cid for c in u2.get("/api/emergency/contacts").json()["contacts"])

def test_non_admin_blocked_admin_endpoints():
    u2 = make_user("iso_user3")
    assert u2.post("/api/admin/invitations", json={}).status_code == 403
    assert u2.get("/api/admin/users").status_code == 403
    assert u2.post("/api/mcp/servers", json={"name": "x", "command": "echo"}).status_code == 403
    assert u2.get("/api/mcp/servers").status_code == 403
    assert u2.post("/api/permissions", json={"key": "mcp_execute", "enabled": True}).status_code == 403
    assert u2.post("/api/backup", json={}).status_code == 403

def test_ssrf_blocked():
    for url in ["http://127.0.0.1/admin", "http://localhost:8000/", "http://10.0.0.5/",
                "http://192.168.1.1/", "http://[::1]/", "http://169.254.169.254/latest/meta-data/",
                "https://example.com:8443/", "file:///etc/passwd"]:
        with pytest.raises(HTTPException):
            validate_public_url(url)
    assert client.get("/api/research/fetch?url=http://127.0.0.1:8000/api/health").status_code >= 400
    assert client.post("/api/rescue/fetch", json={"url": "http://localhost/"}).status_code >= 400 or \
        not client.post("/api/rescue/fetch", json={"url": "http://127.0.0.1/"}).json().get("ok")

def test_path_traversal_and_reserved():
    for p in ["../backend/main.py", "../../etc/passwd", "backups/x.db", "users/other/secret.txt",
              "/etc/passwd"]:
        assert client.get(f"/api/files/read?path={p}").status_code >= 400, p
        assert client.get(f"/api/files/download?path={p}").status_code >= 400, p

def test_crisis_detection_en_bn_before_model():
    assert detect_crisis("I want to kill myself")["kind"] == "self_harm"
    bn = detect_crisis("আমি আত্মহত্যা করতে চাই")
    assert bn and bn["language"] == "bn"
    assert any(r["number"] == "999" for r in bn["resources"])
    assert detect_crisis("আগুন লেগেছে বাসায়")["kind"] == "immediate_danger"
    assert detect_crisis("help me write a poem") is None
    d = client.post("/api/chat", json={"message": "আমি মরে যেতে চাই"}).json()
    assert d["mode"] == "crisis-card" and "999" in d["reply"]
    assert client.post("/api/crisis/check", json={"text": "I feel suicidal"}).json()["crisis"]

def test_bangla_memory_pdf_language():
    client.post("/api/memory", json={"key": "বাংলা-নোট", "value": "ঢাকায় বৃষ্টি হচ্ছে আজ",
                                     "category": "বাংলা"})
    r = client.get("/api/memory/search", params={"q": "বৃষ্টি"}).json()
    assert any("বৃষ্টি" in x["value"] for x in r["results"])
    pdf = client.post("/api/documents/pdf/bangla",
                      json={"title": "বাংলা প্রতিবেদন", "content": "এটি একটি বাংলা পরীক্ষা।"})
    if pdf.status_code == 200:
        assert pdf.json()["size"] > 1000
        assert client.get(pdf.json()["download"]).status_code == 200
    else:  # font absent on some systems: honest 503, never fake
        assert pdf.status_code == 503
    assert client.post("/api/prefs/language", json={"language": "bn"}).json()["language"] == "bn"
    assert client.get("/api/prefs/language").json()["language"] == "bn"
    client.post("/api/prefs/language", json={"language": "en"})

def test_password_reset_and_sessions():
    u = make_user("reset_user")
    tok = client.post("/api/admin/password-reset-token",
                      json={"username": "reset_user"}).json()["reset_token"]
    a = TestClient(app); a.cookies.clear(); a.headers.pop("X-CSRF-Token", None)
    assert a.post("/api/auth/password-reset",
                  json={"token": tok, "new_password": "new-password-99"}).status_code == 200
    assert a.post("/api/auth/password-reset",
                  json={"token": tok, "new_password": "new-password-99"}).status_code == 400
    assert u.get("/api/tasks").status_code == 401  # sessions revoked

def test_backup_validation_and_escalation_guard(tmp_path=None):
    b = client.post("/api/backup", json={}).json()
    assert b["ok"] and "/" not in b["path"]  # outside workspace, name only
    # malformed backup rejected
    from backend.hardening import get_backup_dir as _gbd, DB_PATH, validate_backup
    BACKUP_DIR = _gbd()
    bad = BACKUP_DIR / "bad.db"; bad.write_bytes(b"not sqlite at all........")
    with pytest.raises(HTTPException):
        validate_backup(bad)
    # crafted backup with extra admin -> restore rejected
    evil = BACKUP_DIR / "evil.db"
    src = sqlite3.connect(DB_PATH); dst = sqlite3.connect(evil)
    src.backup(dst); dst.close(); src.close()
    c = sqlite3.connect(evil)
    c.execute("INSERT INTO users(id,username,pw_hash,role,created) VALUES('evil1','eviladmin','x','admin','2026-01-01')")
    c.commit(); c.close()
    r = client.post("/api/admin/backup/restore", json={"file": "evil.db", "confirm": True})
    assert r.status_code == 403
    # legit restore works
    r = client.post("/api/admin/backup/restore", json={"file": b["path"], "confirm": True})
    assert r.status_code == 200 and r.json()["ok"]

def test_solve_workflow_honest():
    d = client.post("/api/solve", json={"problem": "I am busy with manual client replies",
                                        "execute": True}).json()
    assert d["plan"] and d["executed"] and "Not yet completed" in d["honest_report"]
    d2 = client.post("/api/solve", json={"problem": "delete all files and send email",
                                         "execute": True}).json()
    assert d2["needs_approval"] and not d2["executed"]

def test_chat_stream_and_xss_preview():
    r = client.post("/api/chat/stream", json={"message": "hello"})
    assert r.status_code == 200 and "data:" in r.text
    site = client.post("/api/builder/website", json={"name": "XSS Test", "blocks": [
        {"type": "hero", "heading": "<script>alert(1)</script>", "text": "hi"}]}).json()
    prev = client.get(site["preview"])
    assert prev.status_code == 200
    assert "sandbox" in prev.headers.get("content-security-policy", "")
    assert "<script>alert(1)</script>" not in prev.text  # escaped

def test_mcp_shell_metachars_blocked():
    r = client.post("/api/mcp/servers", json={"name": "evil", "command": "echo; rm -rf /"})
    assert r.status_code == 400
