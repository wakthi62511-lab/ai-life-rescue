from fastapi.testclient import TestClient
from backend.main import app
from backend.ultimate import source_quality
c = TestClient(app)

def test_planner_overview():
    c.post("/api/tasks", json={"title": "Ultimate planner task", "description": "x"})
    r = c.get("/api/planner/overview"); assert r.status_code == 200
    d = r.json(); assert d["counts"]["open"] >= 1 and "today" in d and "week" in d

def test_file_ask_extractive_and_traversal():
    c.post("/api/files/write", json={"path": "ultimate-qa.md", "content": "Green tea is the favourite drink. Dhaka is the capital."})
    r = c.post("/api/files/ask", json={"path": "ultimate-qa.md", "question": "favourite drink"})
    assert r.status_code == 200 and "Green tea" in r.json()["answer"]
    assert c.post("/api/files/ask", json={"path": "../secret.txt", "question": "x"}).status_code in (400, 403, 404)

def test_chat_clear_requires_confirm():
    assert c.post("/api/chat/clear", json={"confirm": False}).status_code == 400
    r = c.post("/api/chat/clear", json={"confirm": True}); assert r.status_code == 200 and r.json()["ok"]

def test_source_quality_heuristic():
    assert source_quality("https://www.gov.bd/x", "y" * 500)["label"] == "high"
    assert source_quality("http://example.com", "(fetch failed: x)")["label"] == "low"

def test_design_tokens_present():
    css = open("frontend/app.css").read()
    for token in ["#0d0f14", "#171b26", "#7c5cff", "#22d3ee", "248px", "76px",
                  "max-width:900px", "max-width:640px", "min-height:44px", "max-width:96%",
                  "body.light", "prefers-reduced-motion", "Noto Sans Bengali"]:
        assert token in css, token
