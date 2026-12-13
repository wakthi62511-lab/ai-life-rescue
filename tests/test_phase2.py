import io, os, tempfile, zipfile
os.environ.setdefault("ALR_DB", tempfile.mktemp(suffix=".db"))
from fastapi.testclient import TestClient
from backend.main import app
import backend.phase2 as phase2

client = TestClient(app)

def test_permissions_gate():
    perms = {p["key"]: p["enabled"] for p in client.get("/api/permissions").json()["permissions"]}
    assert perms["browser_read"] == 1 and perms["computer_control"] == 0
    # computer execute blocked while permission off
    r = client.post("/api/computer/run", json={"command_id": "echo", "args": "hi", "dry_run": False, "confirm": True})
    assert r.status_code == 403

def test_browser_status_and_extract_fallback_or_playwright(monkeypatch):
    st = client.get("/api/browser/status").json()
    assert "install" in st
    # Network-independent: mock DNS/SSRF validation + extraction so an
    # offline runner cannot fail in validate_public_url before extraction.
    monkeypatch.setattr(phase2, "validate_public_url", lambda url: url)
    monkeypatch.setattr(phase2, "playwright_available", lambda: False)
    monkeypatch.setattr(phase2, "_extract_requests", lambda url: {
        "engine": "requests-fallback", "url": url, "status": 200,
        "title": "Example Domain", "text": "Example Domain", "links": [], "screenshot": None})
    d = client.post("/api/browser/extract", json={"url": "https://example.com"}).json()
    assert d["engine"] in ("playwright-chromium", "requests-fallback", "unavailable")
    if d["engine"] == "unavailable":  # offline: honest structured error, no fake content
        assert d["ok"] is False and d["error"] and d["rescue"] and not d["text"]
    else:
        assert "Example" in (d["title"] + d["text"])
    # action blocked without permission
    r = client.post("/api/browser/action", json={"url": "https://example.com", "action": "click", "selector": "a"})
    assert r.status_code == 403

def test_computer_allowlist():
    assert client.post("/api/computer/run", json={"command_id": "rm_rf"}).status_code == 403
    d = client.post("/api/computer/run", json={"command_id": "echo", "args": "hello", "dry_run": True}).json()
    assert d["dry_run"] is True
    client.post("/api/permissions", json={"key": "computer_control", "enabled": True, "confirm": True})
    d = client.post("/api/computer/run", json={"command_id": "echo", "args": "hello rescue", "dry_run": False, "confirm": True}).json()
    assert d["output"] == "hello rescue"
    client.post("/api/permissions", json={"key": "computer_control", "enabled": False})

def test_parallel_agents():
    d = client.post("/api/agents/parallel", json={"goal": "launch product", "subtasks": [
        {"title": "Research market", "agent": "research"},
        {"title": "Write post", "agent": "content"},
        {"title": "Verify quality", "agent": "verification"}]}).json()
    assert d["parallel_agents"] == 3 and d["status"] == "completed"
    assert client.get("/api/agents/parallel").json()["runs"]

def test_deep_research_citations():
    d = client.post("/api/research/deep", json={"query": "ai chatbot small business", "max_sources": 3}).json()
    assert d["summary"]
    if d.get("citations"):  # network available: real cited sources
        assert all(c["url"].startswith("http") for c in d["citations"])
    else:  # honest offline path
        assert d.get("error") or d.get("rescue")

def test_pdf_create_and_read():
    d = client.post("/api/documents/pdf", json={"title": "Rescue Test", "content": "Hello PDF rescue world. " * 10}).json()
    assert d["ok"] and d["size"] > 500
    raw = client.get(d["download"]).content
    assert raw[:4] == b"%PDF"
    r = client.post("/api/documents/pdf/read", files={"file": ("t.pdf", io.BytesIO(raw), "application/pdf")}).json()
    assert r["pages"] >= 1 and "Hello PDF" in r["text"]

def test_website_builder():
    d = client.post("/api/builder/website", json={"name": "Test Shop", "blocks": [
        {"type": "hero", "heading": "Welcome", "text": "Best shop", "button": "Buy"},
        {"type": "features", "heading": "Why", "text": "Fast\nCheap"},
        {"type": "footer", "heading": "Test Shop"}]}).json()
    assert d["ok"]
    html = client.get(d["preview"]).text
    assert "Welcome" in html and "</html>" in html

def test_app_builder():
    d = client.post("/api/builder/app", json={"name": "My App", "description": "demo", "kind": "fastapi"}).json()
    assert d["ok"] and "main.py" in d["files"]
    raw = client.get(d["download"]).content
    names = zipfile.ZipFile(io.BytesIO(raw)).namelist()
    assert any(n.endswith("main.py") for n in names)

def test_email_social_honest():
    st = client.get("/api/email/status").json()
    assert "setup" in st and "password_set" in st
    t = client.post("/api/email/test").json()
    assert "status" in t  # configured or honest not-configured, never fake sent
    d = client.post("/api/social/drafts", json={"platform": "facebook", "content": "hello world post"}).json()
    assert d["status"] == "draft"
    # publish blocked: permission off or no API — never fake success
    r = client.post(f"/api/social/drafts/{d['id']}/publish?confirm=true")
    assert r.status_code in (403, 503)

def test_voice_status():
    assert "Web Speech" in client.get("/api/voice/status").json()["browser_speech"]

def test_mcp_registry_and_honest_tools():
    mid = client.post("/api/mcp/servers", json={"name": "missing", "command": "definitely-not-a-real-cmd-xyz"}).json()["id"]
    assert client.post(f"/api/mcp/servers/{mid}/tools?confirm=true").status_code == 403  # permission off
    client.post("/api/permissions", json={"key": "mcp_execute", "enabled": True, "confirm": True})
    d = client.post(f"/api/mcp/servers/{mid}/tools?confirm=true").json()
    assert d["ok"] is False and "not found" in d["status"]
    client.post("/api/permissions", json={"key": "mcp_execute", "enabled": False})
    assert client.delete(f"/api/mcp/servers/{mid}?confirm=true").json()["ok"]

def test_background_scheduler_and_recovery():
    assert client.post("/api/scheduler/background/start").json()["ok"]
    client.post("/api/schedules", json={"title": "bg", "action": "log:test", "run_at": "2000-01-01T00:00:00+00:00"})
    import time; time.sleep(6)
    st = client.get("/api/scheduler/background/status").json()
    assert st["running"] and st["executed"] >= 1
    assert client.post("/api/scheduler/background/stop").json()["ok"]

def test_advanced_verify_and_rescue(monkeypatch):
    assert client.post("/api/verify/advanced", json={"text": "x = 1\nprint(x)", "kind": "python"}).json()["passed"]
    assert not client.post("/api/verify/advanced", json={"text": "def broken(:", "kind": "python"}).json()["passed"]
    assert client.post("/api/verify/advanced", json={"text": '{"a":1}', "kind": "json"}).json()["passed"]
    monkeypatch.setattr(phase2, "validate_public_url", lambda url: url)
    def _boom(url, timeout=15, headers=None):
        raise ConnectionError("offline simulated")
    monkeypatch.setattr(phase2, "safe_get", _boom)
    d = client.post("/api/rescue/fetch", json={"url": "https://example.com", "max_retries": 2}).json()
    assert d["attempts"] and (d["ok"] or (d["rescue"] and d["verification"]["passed"] is False))
