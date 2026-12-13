"""v12.4 GitHub Models: RETIRED upstream (2026-07-30, GitHub Docs).

Provider code exists for legacy/testing only, disabled by default even
with a token, never shown available/free, token never leaked. Mocked HTTP.
"""
import os, tempfile
os.environ.setdefault("ALR_DB", tempfile.mktemp(suffix=".db"))
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient
from backend.main import app
from backend import providers

client = TestClient(app)
KEYS = ["GROQ_API_KEY", "GEMINI_API_KEY", "GOOGLE_API_KEY", "OPENROUTER_API_KEY",
        "MODEL_API_KEY", "GITHUB_MODELS_TOKEN", "GITHUB_TOKEN",
        "ALR_ENABLE_GITHUB_MODELS", "GITHUB_MODELS_MODEL"]

def _clear(mp):
    for k in KEYS:
        mp.delenv(k, raising=False)

def _mock(text):
    m = MagicMock()
    m.json.return_value = {"choices": [{"message": {"content": text}}]}
    m.raise_for_status.return_value = None
    return m

def test_github_models_retired_disabled_by_default(monkeypatch):
    _clear(monkeypatch)
    monkeypatch.setenv("GITHUB_MODELS_TOKEN", "gh-test-not-real")
    st = providers.provider_status()
    gh = [p for p in st["providers"] if p["id"] == "github"][0]
    assert gh["retired"] is True and gh["key_set"] is True
    assert gh["usable_now"] is False  # token alone never enables a dead API
    assert "gh-test-not-real" not in str(st)
    models = [m for m in st["available_models"] if m["provider"] == "github"]
    assert models and all(not m["available"] and m["retired"] and not m["free"]
                          for m in models)
    # order: after OpenRouter, before Ember
    ids = [p["id"] for p in st["providers"]]
    assert ids.index("openrouter") < ids.index("github") < ids.index("meta")
    # v12.6.0: retired selection falls through to no-key Pollinations
    with patch("backend.providers.requests.post", return_value=_mock("Free reply")) as post:
        assert providers.generate("hi", model="github:openai/gpt-4o-mini") == "Free reply"
        assert "pollinations" in post.call_args[0][0]

def test_github_token_alias_and_explicit_enable_only(monkeypatch):
    _clear(monkeypatch)
    monkeypatch.setenv("GITHUB_TOKEN", "gh-alias-not-real")
    monkeypatch.setenv("ALR_ENABLE_GITHUB_MODELS", "1")
    with patch("backend.providers.requests.post", return_value=_mock("legacy")) as post:
        assert providers.generate("hi", model="github:openai/gpt-4o-mini") == "legacy"
        assert post.call_args[0][0] == \
            "https://models.github.ai/inference/chat/completions"
        assert post.call_args[1]["headers"]["X-GitHub-Api-Version"] == "2026-03-10"
        assert post.call_args[1]["json"]["model"] == "openai/gpt-4o-mini"

def test_badge_v123():
    assert ">v12.6.0<" in open("frontend/index.html", encoding="utf-8").read()
    assert client.get("/api/health").json()["version"] == "12.6.0"
    html = open("frontend/app.js", encoding="utf-8").read()
    assert "(retired)" in html
