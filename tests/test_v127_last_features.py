"""v12.7 LAST advance features: web-search chat, compare, OCR,
translator, automation templates. Providers mocked; no fake output."""
import io

from fastapi.testclient import TestClient

from backend.main import app
import backend.v127 as v127

c = TestClient(app)


def test_version_features_ui():
    assert c.get("/api/health").json()["version"] == "12.7.0"
    assert ">v12.7<" in open("frontend/index.html", encoding="utf-8").read()
    d = c.get("/api/v127/features").json()
    assert d["payments_activated"] is False and len(d["features"]) == 5
    js = open("frontend/app.js", encoding="utf-8").read()
    for label in ("Web search chat", "Compare models", "OCR — image to text",
                  "Translator Bangla", "Automation templates"):
        assert label in js
    # Chat card is before chatLayout (first card)
    assert js.index("Web search chat") < js.index('class="chatLayout"')


def test_web_chat_citations_and_fallback(monkeypatch):
    monkeypatch.setattr(v127, "search_web", lambda q, max_n=5: (
        [{"title": "Dhaka", "url": "https://example.com/dhaka", "snippet": "Capital of Bangladesh"}],
        ["bing"]))
    monkeypatch.setattr(v127, "provider_generate", lambda p, **kw: "Dhaka is the capital [1].")
    d = c.post("/api/v127/web-chat", json={"message": "capital?"}).json()
    assert d["real_ai"] and d["citations"][0]["url"].endswith("/dhaka")
    monkeypatch.setattr(v127, "provider_generate", lambda p, **kw: None)
    d = c.post("/api/v127/web-chat", json={"message": "capital?"}).json()
    assert d["real_ai"] is False and "extractive" in d["answer"]
    monkeypatch.setattr(v127, "search_web", lambda q, max_n=5: ([], ["bing"]))
    d = c.post("/api/v127/web-chat", json={"message": "x"}).json()
    assert d["citations"] == [] and "unavailable" in d["answer"]


def test_compare_two_models(monkeypatch):
    monkeypatch.setattr(v127, "provider_generate",
                        lambda p, model=None, **kw: f"answer from {model}")
    d = c.post("/api/v127/compare", json={"message": "hi"}).json()
    assert len(d["results"]) == 2 and all(r["ok"] for r in d["results"])
    monkeypatch.setattr(v127, "provider_generate", lambda p, **kw: None)
    d = c.post("/api/v127/compare", json={"message": "hi"}).json()
    assert all(not r["ok"] and r["note"] for r in d["results"])


def test_ocr_mocked_and_rejects(monkeypatch):
    monkeypatch.setattr(v127, "_ocr_vision", lambda raw, mime: ("HELLO 123", "ovh:test", []))
    r = c.post("/api/v127/ocr", files={"file": ("a.png", io.BytesIO(b"\x89PNG123"), "image/png")})
    assert r.status_code == 200 and r.json()["text"] == "HELLO 123"
    r = c.post("/api/v127/ocr", files={"file": ("a.txt", io.BytesIO(b"hello"), "text/plain")})
    assert r.status_code == 415
    monkeypatch.setattr(v127, "_ocr_vision", lambda raw, mime: (None, None, ["ovh: HTTP 429"]))
    monkeypatch.setattr(v127, "_ocr_tesseract", lambda raw: None)
    r = c.post("/api/v127/ocr", files={"file": ("a.png", io.BytesIO(b"\x89PNG123"), "image/png")})
    assert r.status_code == 503 and "429" in r.json()["detail"]


def test_translate_direction(monkeypatch):
    seen = {}
    def fake(p, **kw):
        seen["p"] = p
        return "Hello, how are you?"
    monkeypatch.setattr(v127, "provider_generate", fake)
    d = c.post("/api/v127/translate", json={"message": "আপনি কেমন আছেন?"}).json()
    assert d["direction"] == "bn-en" and "Bangla" in seen["p"]
    monkeypatch.setattr(v127, "provider_generate", lambda p, **kw: None)
    assert c.post("/api/v127/translate", json={"message": "hi"}).status_code == 503


def test_automation_templates(monkeypatch):
    assert len(c.get("/api/v127/templates").json()["templates"]) == 3
    monkeypatch.setattr(v127, "provider_generate", lambda p, **kw: "Done: summary")
    d = c.post("/api/v127/automation",
               json={"template": "daily-summary", "input": "worked"}).json()
    assert d["real_ai"] and "summary" in d["output"]
    monkeypatch.setattr(v127, "provider_generate", lambda p, **kw: None)
    d = c.post("/api/v127/automation",
               json={"template": "social-pack", "input": "launch"}).json()
    assert d["real_ai"] is False and "structure only" in d["output"]
    assert c.post("/api/v127/automation",
                  json={"template": "nope", "input": "x"}).status_code == 400
