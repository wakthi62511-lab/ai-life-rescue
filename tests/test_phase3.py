import io, os, tempfile
os.environ.setdefault("ALR_DB", tempfile.mktemp(suffix=".db"))
from fastapi.testclient import TestClient
from backend.main import app
client = TestClient(app)

def test_agent_bus_and_priority():
    assert client.post("/api/agents/message", json={"from_agent":"research","to_agent":"content","content":"findings ready"}).json()["ok"]
    assert client.get("/api/agents/messages").json()["messages"]
    d=client.post("/api/tasks/prioritize", json={"title":"Client sale urgent","urgency":5,"impact":5,"effort":1}).json()
    assert d["level"]=="critical" and d["score"]>=75
    assert client.post("/api/tasks/prioritize", json={"title":"x","urgency":9}).status_code==400

def test_memory_search_and_history():
    client.post("/api/memory", json={"key":"spa-prices","value":"Swedish massage price list","category":"client"})
    d=client.get("/api/memory/search", params={"q":"massage price"}).json()
    assert d["results"] and d["results"][0]["relevance"]>=2
    h=client.get("/api/history").json(); assert "tasks" in h and "logs" in h
    ctx=client.post("/api/intelligence/context", json={"query":"massage"}).json()
    assert ctx["relevant_memory"]

def test_studio_image_honest_and_history():
    st=client.get("/api/studio/status").json(); assert "NOT AI diffusion" in st["honest_note"]
    enh=client.post("/api/studio/prompt-enhance", json={"prompt":"a spa"}).json(); assert "spa" in enh["enhanced"]
    d=client.post("/api/studio/image", json={"prompt":"calm spa poster","width":512,"height":512}).json()
    assert d["ok"] and "NOT AI diffusion" in d["engine"]
    raw=client.get(d["download"]).content; assert raw[:8]==b"\x89PNG\r\n\x1a\n"
    assert client.get("/api/studio/history").json()["generations"]

def test_studio_video_slideshow_or_blocked():
    d=client.post("/api/studio/video", json={"title":"Test","scenes":["Scene one plant","Scene two water"],"seconds_per_scene":1,"width":360,"height":640}).json()
    if d.get("ok"):
        raw=client.get(d["download"]).content; assert len(raw)>1000
    else:
        assert d["blocked"] and "ffmpeg" in d["error"]

def test_voice_commands():
    d=client.post("/api/voice/command", json={"transcript":"create task Call the clinic"}).json()
    assert d["intent"]=="create_task"
    d=client.post("/api/voice/command", json={"transcript":"remember city = Chattogram"}).json()
    assert d["intent"]=="remember"
    d=client.post("/api/voice/command", json={"transcript":"delete all files"}).json()
    assert d["needs_confirm"] is True
    assert client.get("/api/voice/history").json()["history"]

def test_integrations_audit_masked():
    d=client.get("/api/integrations/audit").json()
    assert any(i["name"]=="Email SMTP" for i in d["integrations"])
    assert client.post("/api/integrations/check", json={"name":"Email SMTP"}).json()["status"]
    assert client.post("/api/integrations/check", json={"name":"nope"}).status_code==404

def test_builder_templates_projects_validate():
    t=client.get("/api/builder/templates-v2").json(); assert len(t["templates"])>=4
    p=client.post("/api/projects", json={"name":"Spa Site","kind":"website","data":{"theme":"dark"}}).json()
    pid=p["id"]; assert client.get("/api/projects").json()["projects"]
    assert client.patch(f"/api/projects/{pid}", json={"name":"Spa Site v2","kind":"website","data":{}}).json()["ok"]
    z=client.get(f"/api/projects/{pid}/export"); assert z.content[:2]==b"PK"
    assert client.post("/api/builder/validate", json={"kind":"python","code":"x=1"}).json()["valid"]
    assert not client.post("/api/builder/validate", json={"kind":"python","code":"x=("}).json()["valid"]
    assert not client.post("/api/builder/validate", json={"kind":"html","code":"<p>hi"}).json()["valid"]
    assert client.delete(f"/api/projects/{pid}").status_code==400
    assert client.delete(f"/api/projects/{pid}?confirm=true").json()["ok"]

def test_security_upload_backup_restore():
    m=client.get("/api/security/matrix").json(); assert m["permissions"] and "masked" in str(m["env_masked"])
    bad=client.post("/api/files/upload", files={"file":("x.exe",io.BytesIO(b"MZ"),"application/octet-stream")})
    assert bad.status_code==400
    ok=client.post("/api/files/upload", files={"file":("note.txt",io.BytesIO(b"hello"),"text/plain")}).json()
    assert ok["ok"] and ok["size"]==5
    b=client.post("/api/backup").json(); assert b["ok"] and b["size"]>0
    assert client.post("/api/backup/restore", json={"path":b["path"]}).status_code==400
    r=client.post("/api/backup/restore", json={"path":b["path"],"confirm":True}).json()
    assert r["ok"] and r["pre_restore_backup"]
    assert client.get("/api/audit/logs").json()["logs"] is not None

def test_performance_and_duplicate_guard():
    assert client.get("/api/system/performance").json()["counts"]
    assert "cached" in client.get("/api/system/ollama-cached").json()
    a=client.post("/api/tasks/guarded", json={"title":"Unique Phase3 Task XYZ"}).json(); assert a["ok"]
    b=client.post("/api/tasks/guarded", json={"title":"unique phase3 task xyz"}).json()
    assert b["duplicate"] is True
