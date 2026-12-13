"""v11.9 everyday tools + onboarding/help/feedback/export + fast mode.

All free/local/deterministic. Windows/browser rendering NOT VERIFIED
in this Linux VM — owner's PC run is the real check.
"""
import json
import re
import shutil
import subprocess
from datetime import date, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.main import app

ROOT = Path(__file__).resolve().parent.parent
JS = (ROOT / "frontend/app.js").read_text(encoding="utf-8")
HTML = (ROOT / "frontend/index.html").read_text(encoding="utf-8")


def test_version_badge_v117():
    c = TestClient(app)
    assert c.get("/api/health").json()["version"] == "12.6.1"
    assert ">v12.6.1<" in HTML
    d = c.get("/api/v117/speed").json()
    assert d["badge"] == "v12.6.1" and d["fast_mode_model"] == "llama3.2:3b"
    assert "slower" in d["note"]


def test_fast_mode_default_in_code_and_ui():
    assert 'PREFERRED_MODEL = os.environ.get("OLLAMA_MODEL", "llama3.2:3b")' in \
        (ROOT / "backend/ollama_client.py").read_text()
    assert "fast mode" in JS and 'b.name==="llama3.2:3b"' in JS


def test_cv_builder_only_user_input():
    c = TestClient(app)
    d = c.post("/api/v117/cv", json={
        "name": "Test Person", "title": "Chatbot Developer",
        "email": "t@example.com", "skills": "Typebot, n8n, Support",
        "experience": "Chatbot Builder | Self-employed | 2026 | Built demo bots",
        "education": "SSC, Business Studies (2021)",
        "languages": "Bangla, English"}).json()
    assert "# Test Person" in d["markdown"]
    assert "Typebot, n8n, Support" in d["markdown"]
    assert "nothing invented" in d["note"]
    assert c.post("/api/v117/cv", json={"name": " "}).status_code == 400


def test_invoice_math_exact():
    c = TestClient(app)
    d = c.post("/api/v117/invoice", json={
        "seller": "Me", "buyer": "Client", "currency": "BDT",
        "items": [{"description": "Chatbot setup", "qty": 1, "unit_price": 10000},
                  {"description": "Support", "qty": 2, "unit_price": 500}],
        "tax_percent": 10, "discount": 100}).json()
    assert d["subtotal"] == 11000 and d["tax"] == 1100 and d["total"] == 12000
    assert "TOTAL DUE: 12000.00 BDT" in d["text"]
    assert c.post("/api/v117/invoice", json={"items": []}).status_code == 400


def test_study_plan_and_quiz_from_notes():
    c = TestClient(app)
    exam = (date.today() + timedelta(days=6)).isoformat()
    d = c.post("/api/v117/study/plan", json={
        "subject": "Biology", "exam_date": exam, "hours_per_day": 2,
        "topics": "Cells\nPlants\nHuman body"}).json()
    assert d["days_left"] == 6 and len(d["plan"]) == 6
    assert "Revision" in d["plan"][-1]["focus"]
    q = c.post("/api/v117/study/quiz", json={
        "notes": "Photosynthesis is how plants make food using sunlight. "
                 "Chlorophyll gives leaves their green colour.",
        "count": 2}).json()
    assert len(q["questions"]) == 2
    assert "_____" in q["questions"][0]["question"]
    assert q["questions"][0]["answer"] not in q["questions"][0]["question"]


def test_medicine_and_expense_crud():
    c = TestClient(app)
    r = c.post("/api/v117/medicine", json={
        "name": "TestMed", "dose_note": "1 tablet as prescribed",
        "times": ["20:00", "08:00"]})
    assert r.status_code == 200
    mid = r.json()["id"]
    d = c.get("/api/v117/medicine").json()
    mine = [x for x in d["reminders"] if x["id"] == mid][0]
    assert mine["times_list"] == ["08:00", "20:00"] and mine["next_time"]
    assert "not medical advice" in d["note"]
    assert c.post("/api/v117/medicine", json={
        "name": "X", "times": ["8am"]}).status_code == 400
    assert c.delete(f"/api/v117/medicine/{mid}").status_code == 400
    assert c.delete(f"/api/v117/medicine/{mid}?confirm=true").status_code == 200

    r = c.post("/api/v117/expenses", json={
        "amount": 250.5, "category": "food", "note": "lunch",
        "spent_on": date.today().isoformat()})
    eid = r.json()["id"]
    d = c.get("/api/v117/expenses").json()
    assert d["by_category"]["food"] >= 250.5 and d["total"] >= 250.5
    assert c.delete(f"/api/v117/expenses/{eid}?confirm=true").status_code == 200
    assert c.post("/api/v117/expenses", json={"amount": -5}).status_code == 400


def test_meeting_summary_extractive():
    c = TestClient(app)
    d = c.post("/api/v117/meeting/summary", json={
        "title": "Launch",
        "notes": "We discussed the launch timeline in detail today.\n"
                 "Decided: pilot starts Monday for first client.\n"
                 "Wakthi will send the demo link by tomorrow."}).json()
    assert any("pilot starts" in x for x in d["decisions"])
    assert any("demo link" in x for x in d["action_items"])
    assert "no AI" in d["note"]


def test_onboarding_help_feedback_export():
    c = TestClient(app)
    ob = c.get("/api/v117/onboarding").json()
    assert ob["total"] == 8
    assert c.post("/api/v117/onboarding",
                  json={"step": "search", "done": True}).status_code == 200
    assert c.get("/api/v117/onboarding").json()["completed"] >= 1
    assert c.post("/api/v117/onboarding",
                  json={"step": "nope", "done": True}).status_code == 400
    hp = c.get("/api/v117/help").json()
    assert len(hp["faq"]) >= 6
    assert any("llama3.2:3b" in f["a"] for f in hp["faq"])
    fb = c.post("/api/v117/feedback", json={
        "kind": "idea", "message": "Add a calculator please", "page": "Tools"})
    assert fb.status_code == 200 and "on this PC only" in fb.json()["note"]
    assert any("calculator" in f["message"]
               for f in c.get("/api/v117/feedback").json()["feedback"])
    r = c.get("/api/v117/export")
    assert r.status_code == 200
    assert "attachment" in r.headers["content-disposition"]
    data = json.loads(r.text)
    assert data["version"] == "12.6.1"
    assert "password" not in r.text.lower().replace(
        "no passwords/tokens/secrets included", "")


@pytest.mark.skipif(not shutil.which("node"), reason="node required")
def test_search_finds_new_tools_and_help():
    m = re.search(r"// GLOBAL SEARCH START.*?// GLOBAL SEARCH END", JS, re.S)
    assert m
    script = m.group(0) + """
const qs = JSON.parse(process.argv[1]);
console.log(JSON.stringify(qs.map(q => searchFeatures(q).map(e => e.page))));
"""
    qs = ["cv", "invoice", "medicine", "expense", "study quiz",
          "meeting", "slow reply", "help faq", "export data", "খরচ"]
    r = subprocess.run(["node", "-e", script, json.dumps(qs)],
                       capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    pages = json.loads(r.stdout)
    assert pages[0][0] == "Tools" and pages[1][0] == "Tools"
    assert pages[2][0] == "Tools" and pages[3][0] == "Tools"
    assert pages[7][0] == "Help" and pages[8][0] == "Help"
    assert "Tools" in pages[9]


def test_ui_pages_theme_language_wiring():
    for token in ['"Tools","Help","Settings"', "renderTools", "renderHelp",
                  "cvBuild", "invBuild", "medAdd", "expAdd", "fbSend",
                  "onboardToggle", "/api/v117/export", "themeLabel",
                  'Tools:"টুলস"', 'Help:"সাহায্য"']:
        assert token in JS, token
    assert 'data-act="toggleTheme"' in HTML
    assert 'id="langBtn"' in HTML
