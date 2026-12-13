"""v6 premium upgrade: real agent stats, task timeline, model selection."""
from fastapi.testclient import TestClient
from backend.main import app

c = TestClient(app)


def test_dashboard_agents_real_stats():
    d = c.get("/api/dashboard").json()
    assert len(d["agents"]) == 7
    for a in d["agents"]:
        assert set(a["task_counts"]) == {"pending", "running", "completed", "failed"}
        assert a["total_tasks"] == sum(a["task_counts"].values())
        assert a["status"] in ("idle", "running")
        assert isinstance(a["recent_tasks"], list)


def test_agents_endpoint_matches():
    d = c.get("/api/agents").json()
    assert len(d["agents"]) == 7
    assert all("task_counts" in a for a in d["agents"])


def test_task_timeline_real_events():
    t = c.post("/api/tasks", json={"title": "Research market v6", "description": "test"}).json()
    d = c.get(f"/api/tasks/{t['id']}/timeline").json()
    stages = [e["stage"] for e in d["events"]]
    assert stages[:3] == ["received", "planning", "assigned"]
    assert "execution" in stages
    assert d["events"][2]["detail"] == t["agent"]


def test_timeline_404_unknown():
    assert c.get("/api/tasks/nope123/timeline").status_code == 404


def test_stream_accepts_model_field():
    # No Ollama in VM: honest offline token, but model field must not 422.
    r = c.post("/api/chat/stream", json={"message": "hello v6", "language": "en",
                                         "model": "llama3.2:3b"})
    assert r.status_code == 200
    assert "data:" in r.text
