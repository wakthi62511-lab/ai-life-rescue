"""v12.4 cloud AI: Groq primary, Gemini, OpenRouter — env keys only,
honest status, selector list, fallback preserved. Mocked HTTP, no real keys."""
import os, tempfile
os.environ.setdefault("ALR_DB", tempfile.mktemp(suffix=".db"))
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient
from backend.main import app
from backend import providers

client = TestClient(app)
KEYS = ["GROQ_API_KEY", "GEMINI_API_KEY", "GOOGLE_API_KEY", "OPENROUTER_API_KEY",
        "MODEL_API_KEY", "GROQ_MODEL", "GEMINI_MODEL", "OPENROUTER_MODEL",
        "MODEL_NAME", "MODEL_BASE_URL", "MODEL_ALLOW_PAID"]

def _clear(mp):
    for k in KEYS:
        mp.delenv(k, raising=False)

def _mock(text):
    m = MagicMock()
    m.json.return_value = {"choices": [{"message": {"content": text}}]}
    m.raise_for_status.return_value = None
    return m

def test_no_keys_honest_fallback(monkeypatch):
    _clear(monkeypatch); monkeypatch.setenv("ALR_NOKEY_PROVIDERS","0")
    st = providers.provider_status()
    assert not st["usable_now"] and not st["key_set"]
    assert "no-key" in st["note"]
    assert providers.generate("hi") is None
    assert all(not m["available"] for m in st["available_models"])
    d = client.get("/api/models").json()
    names = [p["name"] for p in d["providers"]]
    assert any("Groq" in n for n in names) and any("Gemini" in n for n in names)
    assert any("OpenRouter" in n for n in names)

def test_groq_primary_and_selector(monkeypatch):
    _clear(monkeypatch)
    monkeypatch.setenv("GROQ_API_KEY", "groq-test-not-real")
    monkeypatch.setenv("GEMINI_API_KEY", "gemini-test-not-real")
    st = providers.provider_status()
    assert st["usable_now"] and st["provider"] == "groq"
    assert st["model"] == "llama-3.3-70b-versatile"
    assert "groq-test-not-real" not in str(st)
    avail = [m for m in st["available_models"] if m["available"]]
    assert avail and avail[0]["id"] == "auto" and avail[1]["id"] == "groq:llama-3.3-70b-versatile"
    assert any(m["provider"] == "gemini" for m in avail)
    with patch("backend.providers.requests.post", return_value=_mock("Groq reply")) as post:
        assert providers.generate("hi") == "Groq reply"
        assert post.call_args[0][0] == "https://api.groq.com/openai/v1/chat/completions"
        assert post.call_args[1]["json"]["model"] == "llama-3.3-70b-versatile"

def test_selected_gemini_model_routes(monkeypatch):
    _clear(monkeypatch)
    monkeypatch.setenv("GROQ_API_KEY", "groq-test-not-real")
    monkeypatch.setenv("GEMINI_API_KEY", "gemini-test-not-real")
    with patch("backend.providers.requests.post", return_value=_mock("Gemini reply")) as post:
        assert providers.generate("hi", model="gemini:gemini-2.5-flash-lite") == "Gemini reply"
        assert "generativelanguage.googleapis.com" in post.call_args[0][0]
        assert post.call_args[1]["json"]["model"] == "gemini-2.5-flash-lite"
    # v12.5.0: selected provider without key falls through chain, never offline
    with patch("backend.providers.requests.post", return_value=_mock("Chain reply")) as post2:
        assert providers.generate("hi", model="openrouter:meta/muse-ember-1.1:free") == "Chain reply"
        assert "groq.com" in post2.call_args[0][0]

def test_provider_failure_falls_through(monkeypatch):
    _clear(monkeypatch)
    monkeypatch.setenv("GROQ_API_KEY", "groq-test-not-real")
    monkeypatch.setenv("OPENROUTER_API_KEY", "or-test-not-real")
    bad = MagicMock(); bad.raise_for_status.side_effect = RuntimeError("429 rate limit")
    with patch("backend.providers.requests.post", side_effect=[bad, _mock("OR reply")]):
        assert providers.generate("hi") == "OR reply"

def test_model_override_and_v11_models(monkeypatch):
    _clear(monkeypatch)
    monkeypatch.setenv("GROQ_API_KEY", "groq-test-not-real")
    monkeypatch.setenv("GROQ_MODEL", "llama-3.1-8b-instant")
    assert providers.provider_status()["model"] == "llama-3.1-8b-instant"
    d = client.get("/api/v11/models").json()
    assert d["real_ai_available"] is True
    assert any(m["available"] and m["provider"] == "groq" for m in d["cloud_models"])
    assert "groq-test-not-real" not in str(d)

def test_badge_v122():
    assert ">v12.5.0<" in open("frontend/index.html", encoding="utf-8").read()
    assert client.get("/api/health").json()["version"] == "12.5.0"
