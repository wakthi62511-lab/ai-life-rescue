"""Production-readiness regression tests (persistent limits, crisis FP,
CORS, health, admin confirm, MCP restrictions, schema/indexes)."""
import os, sqlite3
from fastapi.testclient import TestClient
from backend.main import app
from backend.hardening import detect_crisis
from backend.p0 import rate_limited, reset_rate_limits, DB_PATH

client = TestClient(app)

def test_persistent_rate_limit_survives_new_connection():
    reset_rate_limits()
    assert rate_limited("test:persist", 2, 300) is False
    assert rate_limited("test:persist", 2, 300) is False
    assert rate_limited("test:persist", 2, 300) is True
    # stored in DB (would survive restart), key hashed not raw
    c = sqlite3.connect(DB_PATH)
    rows = c.execute("SELECT key,count FROM rate_buckets").fetchall(); c.close()
    assert rows and all("test:persist" not in r[0] for r in rows)
    reset_rate_limits()

def test_crisis_expanded_and_false_positives():
    for t in ["I cant go on anymore", "ami morte chai", "আমি মরে যেতে চাই",
              "k.i.l.l myself", "মরে যাবো", "nijeke sesh kore dibo nijeke mere"]:
        assert detect_crisis(t), t
    for t in ["suicide prevention awareness week", "news about suicide statistics",
              "I need to kill time before class", "dying to meet you", "dead tired today"]:
        assert detect_crisis(t) is None, t
    # strong intent beats informational framing
    assert detect_crisis("suicide prevention aside, I want to die")
    hit = detect_crisis("I want to die")
    assert any(r["number"] == "999" for r in hit["resources"])

def test_crisis_not_stored_in_chat():
    client.post("/api/chat", json={"message": "I want to die xyzzy-crisis-marker"})
    hist = client.get("/api/chat/history").json()["history"]
    assert not any("xyzzy-crisis-marker" in h["content"] for h in hist)

def test_health_live_ready_and_headers():
    assert client.get("/api/health/live").json()["status"] == "alive"
    r = client.get("/api/health/ready"); assert r.json()["db_integrity"] == "ok"
    assert r.headers.get("x-request-id")
    assert "no-store" in r.headers.get("cache-control", "")
    s = client.get("/static/app.js")
    assert "max-age=3600" in s.headers.get("cache-control", "")
    assert "unsafe-inline" not in s.headers.get("content-security-policy", "")

def test_cross_origin_refused():
    r = client.get("/api/tasks", headers={"Origin": "https://evil.example.com"})
    assert r.status_code == 403

def test_unauthenticated_routes_blocked():
    c = TestClient(app); c.cookies.clear()
    for path in ["/api/tasks", "/api/memory", "/api/admin/users",
                 "/api/admin/security-status", "/api/mcp/servers", "/api/permissions"]:
        assert c.get(path).status_code == 401, path
    assert c.get("/api/emergency/resources").status_code == 200

def test_admin_security_status_and_confirm():
    r = client.get("/api/admin/security-status")
    assert r.status_code == 200 and r.json()["db_integrity"] == "ok"
    # enabling high-risk permission without confirm refused
    assert client.post("/api/permissions",
        json={"key": "mcp_execute", "enabled": True}).status_code == 400

def test_mcp_shell_command_blocked():
    r = client.post("/api/mcp/servers", json={"name": "x", "command": "bash", "args": "-c id"})
    assert r.status_code == 400

def test_schema_version_and_indexes():
    c = sqlite3.connect(DB_PATH)
    assert c.execute("PRAGMA user_version").fetchone()[0] >= 3
    idx = {r[1] for r in c.execute("PRAGMA index_list(tasks)")}
    c.close(); assert idx
