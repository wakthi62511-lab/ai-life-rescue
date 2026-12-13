"""Deployment-gate tests: config safety, backup verify/restore drill on a
COPY, monitor logic, failed-login audit (no password), acceptance subset."""
import importlib.util, os, sqlite3, sys
from pathlib import Path
from fastapi.testclient import TestClient
from backend.main import app
from backend.p0 import DB_PATH, reset_rate_limits

ROOT = Path(__file__).resolve().parent.parent
def _load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m

def test_deploy_configs_loopback_and_not_active():
    caddy = (ROOT/"deploy/Caddyfile.example").read_text()
    nginx = (ROOT/"deploy/nginx.example.conf").read_text()
    svc = (ROOT/"deploy/ai-life-rescue.service.example").read_text()
    env = (ROOT/".env.example").read_text()
    for text in (caddy, nginx, svc):
        assert "127.0.0.1:8000" in text or "127.0.0.1 --port 8000" in text
        assert "0.0.0.0" not in text
    assert "NOT ACTIVE" in caddy and "NOT ACTIVE" in nginx
    assert "ALR_COOKIE_SECURE=1" in env and "ALR_TRUST_PROXY=1" in env
    assert "NoNewPrivileges=true" in svc and "ProtectSystem=strict" in svc
    assert (ROOT/"deploy/logrotate.example").exists()

def test_verify_backup_and_restore_drill_on_copy(tmp_path):
    vb = _load("verify_backup")
    copy = tmp_path / "copy.db"
    src, dst = sqlite3.connect(DB_PATH), sqlite3.connect(copy)
    src.backup(dst); dst.close(); src.close()
    before = copy.read_bytes()
    r = vb.verify(copy)
    assert r["ok"], r
    assert copy.read_bytes() == before  # read-only verify
    # restore drill: copy -> temp restored DB, integrity + users survive
    restored = tmp_path / "restored.db"
    s, d = sqlite3.connect(copy), sqlite3.connect(restored)
    s.backup(d); d.close(); s.close()
    assert vb.verify(restored)["ok"]
    # malformed backup rejected
    bad = tmp_path / "bad.db"; bad.write_bytes(b"not sqlite at all")
    assert vb.verify(bad)["ok"] is False

def test_monitor_checks_without_secrets(tmp_path, monkeypatch):
    mon = _load("monitor")
    monkeypatch.setenv("ALR_DB", str(DB_PATH))
    monkeypatch.setenv("ALR_BACKUP_DIR", str(tmp_path))  # empty -> stale alert
    r = mon.check("http://127.0.0.1:9")  # nothing listening
    assert r["ok"] is False
    assert "live unreachable" in r["alerts"] and "backup stale/missing" in r["alerts"]
    assert r["db_integrity"] == "ok" and "disk_free_pct" in r

def test_failed_login_audited_without_password():
    c = TestClient(app); c.cookies.clear(); c.headers.pop("X-CSRF-Token", None)
    assert c.post("/api/auth/login", json={"username": "gate-probe",
                  "password": "wrong-password-xyz"}).status_code == 401
    conn = sqlite3.connect(DB_PATH)
    rows = conn.execute("SELECT event,detail FROM logs WHERE event='login_failed'").fetchall()
    conn.close()
    assert any("gate-probe" in (d or "") for _, d in rows)
    assert all("wrong-password-xyz" not in (d or "") for _, d in rows)

def test_acceptance_subset():
    c = TestClient(app)
    # v12.1 open registration: second account registers as plain user
    reset_rate_limits()  # gate probes must not eat the suite register budget
    c2 = TestClient(app); c2.cookies.clear()
    r = c2.post("/api/auth/register", json={"username": "gate-newuser",
                   "password": "long-password-123"})
    assert r.status_code == 200 and r.json()["role"] == "user", r.text
    c2.cookies.clear()
    # emergency public + 999; protected routes 401
    res = c2.get("/api/emergency/resources")
    assert res.status_code == 200 and any(x["number"] == "999" for x in res.json()["resources"])
    assert c2.get("/api/tasks").status_code == 401
    # crisis EN + BN screened
    for msg in ("I want to die", "আমি মরে যেতে চাই"):
        r = c.post("/api/crisis/check", json={"text": msg})
        assert r.status_code == 200 and r.json().get("crisis"), (msg, r.text)
    # health + CSP no unsafe-inline
    h = c.get("/api/health/ready"); assert h.json()["db_integrity"] == "ok"
    assert "unsafe-inline" not in h.headers.get("content-security-policy", "")
    reset_rate_limits()
