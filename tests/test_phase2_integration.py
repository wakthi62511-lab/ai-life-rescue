from fastapi.testclient import TestClient
from backend.main import app
c=TestClient(app)
def test_health_alias():
    assert c.get("/health").status_code==200
    assert c.get("/health").json()["app"]=="AI LIFE RESCUE"
def test_orchestrate_reply_never_null():
    r=c.post("/api/orchestrate",json={"message":"plan my day"}).json()
    assert r["display_reply"]  # UI text never blank; reply stays null when no real AI
def test_skill_run_requires_active_then_runs():
    sid=c.post("/api/skills",json={"name":"greet","description":"d","steps":"1. Say hello politely"}).json()["id"]
    assert c.post(f"/api/skills/{sid}/run",json={}).status_code==400
    assert c.post(f"/api/skills/{sid}/test",json={}).json()["passed"]
    r=c.post(f"/api/skills/{sid}/run",json={}).json()
    assert r["status"]=="completed" and r["output"] and r["mode"]
def test_matrix_endpoints_alive():
    for g in ["/api/dashboard","/api/agents","/api/models","/api/emergency/resources","/api/browser/status","/api/studio/status","/api/builder/templates"]:
        assert c.get(g).status_code==200,g
