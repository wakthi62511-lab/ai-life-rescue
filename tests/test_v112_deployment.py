"""v11.2 deployment reliability: share expiry, audit-limit clamp, multi-user
concurrency isolation, WAL/corrupt-backup handling, API/frontend inventory,
optional-integration honesty, performance smoke. Disposable test DB only."""
import os, re, sqlite3, threading, time, uuid
from concurrent.futures import ThreadPoolExecutor
from fastapi.testclient import TestClient
from backend.main import app
from backend.hardening import DB_PATH  # env ALR_DB may be overwritten by other test modules

def _fresh():
    c = TestClient(app, raise_server_exceptions=False)
    c.cookies.clear(); c.headers.pop("X-CSRF-Token", None)
    return c

def _invited_user(admin):
    inv = admin.post("/api/admin/invitations", json={"role": "user", "days": 7})
    assert inv.status_code == 200, inv.text
    user = _fresh()
    name = "v112" + uuid.uuid4().hex[:8]
    r = user.post("/api/auth/register", json={
        "username": name, "password": "v112-password-123",
        "invite_token": inv.json()["invite_token"]})
    assert r.status_code == 200, r.text
    user.headers["X-CSRF-Token"] = r.json()["csrf_token"]
    return user

def test_badge_share_expiry_and_audit_limit():
    admin = TestClient(app)
    assert admin.get("/api/health").json()["version"] == "12.6.0"
    assert ">v12.6.0<" in open("frontend/index.html", encoding="utf-8").read()
    cid = admin.post("/api/v11/conversations", json={"title": "Expiry"}).json()["id"]
    admin.post(f"/api/v11/conversations/{cid}/messages", json={"message": "Who are you?"})
    d = admin.post(f"/api/v11/conversations/{cid}/share", json={}).json()
    assert d["expires_at"] and "expires" in d["warning"]
    anon = _fresh()
    assert anon.get(f"/api/v11/shared/{d['token']}").status_code == 200
    # Force expiry in the disposable DB: link must stop working (was: never expired)
    db = sqlite3.connect(DB_PATH)
    db.execute("UPDATE conv_shares SET expires='2000-01-01T00:00:00+00:00' WHERE conv_id=?", (cid,))
    db.commit(); db.close()
    assert anon.get(f"/api/v11/shared/{d['token']}").status_code == 404
    # Audit-log limit clamp: negative LIMIT means unlimited in SQLite
    r = admin.get("/api/admin/audit-logs?limit=-1")
    assert r.status_code == 200 and len(r.json()["logs"]) <= 1
    r = admin.get("/api/admin/audit-logs?limit=100000")
    assert r.status_code == 200 and len(r.json()["logs"]) <= 500

def test_multiuser_concurrency_isolation():
    admin = TestClient(app)
    user = _invited_user(admin)
    tag = uuid.uuid4().hex[:6]
    def work(client, label):
        out = []
        for i in range(4):
            cid = client.post("/api/v11/conversations",
                              json={"title": f"{label}-{tag}-{i}"}).json()["id"]
            r = client.post(f"/api/v11/conversations/{cid}/messages",
                            json={"message": "Who are you?"})
            assert r.status_code == 200
            assert client.post("/api/memory", json={
                "key": f"{label}{tag}{i}", "value": f"privnote-{label}-{tag}-{i}"}).status_code == 200
            up = client.post(f"/api/v11/conversations/{cid}/upload",
                             files={"file": ("n.txt", f"data-{label}-{i}".encode())})
            assert up.status_code == 200, up.text
            sh = client.post(f"/api/v11/conversations/{cid}/share", json={})
            assert sh.status_code == 200
            out.append(cid)
        return out
    with ThreadPoolExecutor(max_workers=2) as ex:
        fa = ex.submit(work, admin, "adminx")
        fu = ex.submit(work, user, "userx")
        admin_cids, user_cids = fa.result(), fu.result()
    # No cross-user leakage after concurrent writes
    assert f"userx-{tag}" not in admin.get("/api/v11/conversations").text
    assert f"adminx-{tag}" not in user.get("/api/v11/conversations").text
    assert f"privnote-userx-{tag}" not in admin.get("/api/memory").text
    assert f"privnote-adminx-{tag}" not in user.get("/api/memory").text
    for cid in admin_cids:
        assert user.get(f"/api/v11/conversations/{cid}").status_code == 404
    for cid in user_cids:
        assert admin.get(f"/api/v11/conversations/{cid}").status_code == 404

def test_db_wal_integrity_and_corrupt_backup_rejected():
    admin = TestClient(app)
    db = sqlite3.connect(DB_PATH, timeout=30)
    mode = db.execute("PRAGMA journal_mode").fetchone()[0]
    assert mode.lower() == "wal", mode
    assert db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    db.close()
    bk = admin.post("/api/admin/backup", json={})
    assert bk.status_code == 200, bk.text
    from backend.hardening import get_backup_dir
    bd = get_backup_dir()
    for name, data in [("v112-garbage.db", b"not a database at all"),
                       ("v112-truncated.db", b"SQLite format 3\x00" + b"\x00" * 40)]:
        (bd / name).write_bytes(data)
        r = admin.post("/api/admin/backup/restore", json={"file": name, "confirm": True})
        assert r.status_code == 400, (name, r.status_code, r.text)
        assert admin.get("/api/health").status_code == 200  # app unharmed
    # Valid restore still works after rejected corrupt attempts
    r = admin.post("/api/admin/backup/restore",
                   json={"file": bk.json()["file"], "confirm": True})
    assert r.status_code == 200, r.text
    assert admin.get("/api/health").json()["version"] == "12.6.0"
    # Pre-v11 backup (no conversation/share tables) restore must self-heal schema
    old = bd / "v112-pre-v11.db"
    src = sqlite3.connect(DB_PATH); dst = sqlite3.connect(old)
    src.backup(dst); dst.close(); src.close()
    c = sqlite3.connect(old)
    for t in ("conversations", "conv_messages", "conv_shares", "chat_uploads"):
        c.execute(f"DROP TABLE IF EXISTS {t}")
    c.commit(); c.close()
    r = admin.post("/api/admin/backup/restore", json={"file": old.name, "confirm": True})
    assert r.status_code == 200, r.text
    assert admin.get("/api/v11/conversations").status_code == 200

def test_api_frontend_inventory_and_integrations():
    spec = app.openapi()
    ops = [(m.upper(), p) for p, v in spec["paths"].items() for m in v]
    assert len(spec["paths"]) >= 160 and len(ops) >= 180
    js = open("frontend/app.js", encoding="utf-8").read()
    acts = set(re.findall(r'data-act="([^"]+)"', js))
    handlers = set(x.strip() for x in re.search(r"const ACTIONS=\{([^}]+)\}", js).group(1).split(","))
    assert acts <= handlers, sorted(acts - handlers)  # every button wired
    admin = TestClient(app)
    d = admin.get("/api/integrations")
    assert d.status_code == 200
    text = d.text.lower()
    for name in ("smtp", "mcp"):
        assert name in text
    # No secret values leaked in integration/status payloads
    for bad in ("smtp_password", "api_key\": \"sk-", "password\": \""):
        assert bad not in text
    models = admin.get("/api/v11/models").json()
    assert "ollama" in models and "provider" in models  # honest availability, VM may be offline

def test_performance_smoke():
    admin = TestClient(app)
    for path in ("/api/health", "/api/dashboard", "/api/v11/conversations"):
        t0 = time.perf_counter()
        r = admin.get(path)
        dt = time.perf_counter() - t0
        assert r.status_code == 200 and dt < 5.0, (path, dt)
