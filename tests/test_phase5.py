"""Phase 5 polish regression tests."""
from pathlib import Path
from fastapi.testclient import TestClient
from backend.main import app
JS=Path("frontend/app.js").read_text(encoding="utf-8")
CSS=Path("frontend/app.css").read_text(encoding="utf-8")
HTML=Path("frontend/index.html").read_text(encoding="utf-8")
c=TestClient(app)

def test_full_bangla_i18n_centralized():
    assert "const BN={" in JS and "function translateDOM" in JS and "MutationObserver" in JS
    for bn in ["কাজ ব্যবস্থাপক","AI চ্যাট কর্মক্ষেত্র","স্মৃতি সংরক্ষণ","জরুরি নম্বর","লোড হচ্ছে"]:
        assert bn in JS
    assert 'api("/api/prefs/language"' in JS  # persist server-side

def test_header_shows_ollama_and_ember():
    assert "Cloud AI not configured" in JS and "fallback (not real AI)" in JS
    h=c.get("/api/health").json()
    assert "provider" in h and "real_ai_available" in h and "response_mode" in h
    assert "key" not in h["provider"]  # no secret value field, only key_set bool

def test_mobile_nav_compact():
    assert "toggleNav" in JS and "menuBtnTop" in HTML
    assert "@media(max-width:900px)" in CSS and "body.navOpen .sidebar" in CSS
    assert "toggleSidebar" in JS and "ICONS" in JS  # premium collapsible sidebar

def test_provider_status_screen_data():
    d=c.get("/api/models").json()
    assert len(d["providers"])==6  # Ollama + Groq/Gemini/OpenRouter/GitHub(retired)/Ember
    for p in d["providers"]:
        assert p["classification"] in {"WORKING","PARTIALLY WORKING","REQUIRES CREDENTIALS","REQUIRES EXTERNAL SERVER","PLACEHOLDER","NOT IMPLEMENTED"}
        assert p["scope"] in {"local","external"} and p["last_checked"] and p["instructions"]
    assert "AI Provider Status" in JS

def test_integration_transparency_labels():
    d=c.get("/api/integrations").json()["integrations"]
    labels={"WORKING","PARTIALLY WORKING","REQUIRES CREDENTIALS","REQUIRES EXTERNAL SERVER","PLACEHOLDER","NOT IMPLEMENTED"}
    assert all(i["status"] in labels for i in d)
    names=" ".join(i["name"] for i in d)
    for n in ["Email","Social","MCP","Browser","Voice","Scheduler","Studio image","Studio video","Ollama","Cloud AI"]:
        assert n in names
    assert 'class="badge"' in JS
