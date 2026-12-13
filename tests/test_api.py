import os, tempfile
os.environ["ALR_DB"] = tempfile.mktemp(suffix=".db")
from fastapi.testclient import TestClient
from backend.main import app, plan_task, verify_output, safe_path
from fastapi import HTTPException
import pytest

client = TestClient(app)

def test_health(): assert client.get("/api/health").json()["status"] == "ok"
def test_dashboard(): d = client.get("/api/dashboard").json(); assert len(d["agents"]) == 7
def test_chat_honest_offline_or_model():
    d = client.post("/api/chat", json={"message": "build a website"}).json()
    assert d["reply"] and d["mode"]  # never empty/fake: offline mode names Ollama
    if d["mode"] == "offline-planner": assert "Ollama" in d["reply"]
def test_planner():
    steps = plan_task("research market and build website")
    agents = {s["agent"] for s in steps}; assert "research" in agents and "verification" in agents
def test_task_crud_run_verify():
    tid = client.post("/api/tasks", json={"title": "Write document", "description": "test"}).json()["id"]
    assert client.get(f"/api/tasks/{tid}").json()["subtasks"]
    r = client.post(f"/api/tasks/{tid}/run").json()
    assert r["status"] in ("completed", "failed") and r["verification"]
    assert client.delete(f"/api/tasks/{tid}").status_code == 400  # permission confirm
    assert client.delete(f"/api/tasks/{tid}?confirm=true").json()["ok"]
def test_memory_crud():
    client.post("/api/memory", json={"key": "name", "value": "Wakthi"})
    assert any(m["key"] == "name" for m in client.get("/api/memory").json()["memory"])
    assert client.delete("/api/memory/name").status_code == 400
    assert client.delete("/api/memory/name?confirm=true").json()["ok"]
def test_skill_test_gate():
    sid = client.post("/api/skills", json={"name": "summarize", "steps": "read then summarize", "permissions": "read"}).json()["id"]
    assert client.post(f"/api/skills/{sid}/test").json()["status"] == "active"
    bad = client.post("/api/skills", json={"name": "evil", "steps": "rm -rf /", "permissions": "execute"}).json()["id"]
    assert client.post(f"/api/skills/{bad}/test").json()["status"] == "rejected"
def test_file_sandbox():
    assert client.post("/api/files/write", json={"path": "hello.md", "content": "hi there world"}).json()["ok"]
    assert "hi" in client.get("/api/files/read?path=hello.md").json()["content"]
    with pytest.raises(HTTPException): safe_path("../secret.txt")
def test_document_and_csv():
    assert client.post("/api/documents", json={"title": "My Doc", "content": "hello"}).json()["ok"]
    r = client.post("/api/data/csv", files={"file": ("t.csv", "a,b\n1,x\n3,y\n", "text/csv")}).json()
    assert r["rows"] == 2 and r["summary"]["a"]["mean"] == 2.0
def test_scheduler_and_settings_security():
    client.post("/api/schedules", json={"title": "t", "action": "x", "run_at": "2000-01-01T00:00:00+00:00"})
    assert client.post("/api/schedules/run-due").json()["ran"] >= 1
    assert client.post("/api/settings", json={"key": "api_key", "value": "x"}).status_code == 400
    assert client.post("/api/settings", json={"key": "theme", "value": "dark"}).json()["ok"]
def test_verify(): assert verify_output("a complete result here")["passed"]; assert not verify_output("")["passed"]
def test_research_and_models():
    client.post("/api/research", json={"title": "niche", "notes": "dental"})
    assert client.get("/api/research").json()["research"]
    assert "recommended" in client.get("/api/models").json()
