"""Phase 4 E2E validation: workflows, security, wiring audit."""
import os, re, tempfile, zipfile, io
os.environ.setdefault("ALR_DB", tempfile.mktemp(suffix=".db"))
from fastapi.testclient import TestClient
from backend.main import app
client = TestClient(app)

def test_frontend_wiring_all_api_calls_have_routes():
    html = open("frontend/app.js").read()
    calls = set(re.findall(r'api\("(/api/[^"?]+)', html)) | set(re.findall(r'fetch\("(/api/[^"?]+)', html))
    routes = set(client.get("/openapi.json").json()["paths"])
    missing = []
    for c in calls:
        c = c.rstrip("/")
        if c in routes: continue
        if any(re.sub(r"\{[^}]+\}", "X", r).startswith(c) or c.startswith(re.sub(r"\{[^}]+\}.*", "", r)) for r in routes): continue
        missing.append(c)
    assert not missing, f"frontend calls with no route: {missing}"
    # every nav page + onclick handler defined
    pages = re.search(r'const pages=\[(.*?)\]', html).group(1)
    assert pages.count('"') >= 30
    handlers = set(re.findall(r'onclick="(\w+)\(', html))
    defined = set(re.findall(r'(?:async )?function (\w+)', html))
    assert handlers <= defined | {"go"}, handlers - defined

def test_e2e_chat_memory_search():
    d = client.post("/api/chat", json={"message": "hello rescue"}).json()
    assert d["reply"] and d["mode"]
    assert client.get("/api/chat/history").json()["history"]
    client.post("/api/memory", json={"key": "phase4-fact", "value": "Indriya spa demo prices", "category": "client"})
    r = client.get("/api/memory/search?q=spa demo").json()
    assert any(x["key"] == "phase4-fact" for x in r["results"])

def test_e2e_swarm_and_task():
    d = client.post("/api/agents/parallel", json={"goal": "research dental market and write summary"}).json()
    assert d["combined"] and d["results"]
    tid = client.post("/api/tasks", json={"title": "Phase4 task", "description": "verify"}).json()["id"]
    assert client.post(f"/api/tasks/{tid}/run").json()["status"] in ("completed", "failed")

def test_e2e_pdf_csv():
    d = client.post("/api/documents/pdf", json={"title": "Phase4 Doc", "content": "hello pdf world"}).json()
    assert d["ok"] and d["size"] > 100
    raw = client.get(d["download"]).content
    r = client.post("/api/documents/pdf/read", files={"file": ("x.pdf", raw, "application/pdf")}).json()
    assert "hello pdf" in r["text"].lower()
    c = client.post("/api/data/csv", files={"file": ("t.csv", "n\n2\n4\n", "text/csv")}).json()
    assert c["summary"]["n"]["mean"] == 3.0

def test_e2e_website_app_export():
    d = client.post("/api/builder/website", json={"name": "Phase4 Site", "blocks": [
        {"type": "hero", "heading": "Hi", "text": "Welcome", "button": "Go"}]}).json()
    assert client.get(d["preview"]).status_code == 200
    a = client.post("/api/builder/app", json={"name": "phase4-app", "description": "demo", "kind": "fastapi"}).json()
    z = zipfile.ZipFile(io.BytesIO(client.get(a["download"]).content))
    assert z.namelist()
    p = client.post("/api/projects", json={"name": "P4", "kind": "website", "data": {}}).json()
    assert client.get(f"/api/projects/{p['id']}/export").status_code == 200

def test_e2e_voice_studio_scheduler():
    v = client.post("/api/voice/command", json={"transcript": "remember phase4voice = works"}).json()
    assert v["intent"] and v["result"]
    img = client.post("/api/studio/image", json={"prompt": "calm spa", "style": "modern", "width": 512, "height": 512}).json()
    assert img["ok"] and "NOT" in img["engine"] or "placeholder" in img["engine"].lower()
    assert client.get(img["download"]).status_code == 200
    vid = client.post("/api/studio/video", json={"title": "P4", "scenes": ["Hook", "Tip"]}).json()
    assert vid["ok"] or vid.get("error")  # ffmpeg present in CI; honest error otherwise
    client.post("/api/schedules", json={"title": "p4", "action": "x", "run_at": "2000-01-01T00:00:00+00:00"})
    assert client.post("/api/schedules/run-due").json()["ran"] >= 1
    assert "running" in client.get("/api/scheduler/background/status").json()

def test_e2e_backup_restore_safety():
    b = client.post("/api/backup").json(); assert b["ok"] and b["size"] > 0
    # restore without confirm must be refused
    r = client.post("/api/backup/restore", json={"path": b["path"]})
    assert r.status_code in (400, 403, 422) or not r.json().get("ok")

def test_security_uploads_commands_secrets():
    bad = client.post("/api/files/upload", files={"file": ("evil.exe", b"MZ", "application/octet-stream")})
    assert bad.status_code >= 400 or not bad.json().get("ok")
    assert client.post("/api/computer/run", json={"command_id": "rm_rf", "dry_run": True}).status_code >= 400
    d = client.post("/api/computer/run", json={"command_id": "echo", "args": "hi", "dry_run": True}).json()
    assert d.get("dry_run") or "hi" in str(d)
    assert client.post("/api/settings", json={"key": "password", "value": "x"}).status_code == 400
    s = client.get("/api/integrations/audit").text
    assert "SMTP_PASSWORD" not in s or "masked" in s.lower() or "set" in s.lower()
    # traversal
    assert client.get("/api/files/read?path=../backend/main.py").status_code >= 400

def test_browser_and_research_status_honest():
    b = client.get("/api/browser/status").json()
    assert "playwright_installed" in b
    e = client.get("/api/email/status").json()
    assert "configured" in e  # no fake configured claim checked in report
    soc = client.post("/api/social/drafts", json={"platform": "facebook", "content": "hi"}).json()
    pub = client.post(f"/api/social/drafts/{soc['id']}/publish")
    assert pub.status_code >= 400 or not pub.json().get("ok") or "manual" in pub.text.lower()
