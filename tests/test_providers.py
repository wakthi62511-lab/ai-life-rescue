"""Ember/OpenRouter provider: env-only key, free-window guard, mock API."""
import os, tempfile
os.environ.setdefault("ALR_DB", tempfile.mktemp(suffix=".db"))
from datetime import datetime, timezone
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient
from backend.main import app
from backend import providers

client = TestClient(app)
BEFORE = datetime(2026, 12, 14, tzinfo=timezone.utc)
AFTER = datetime(2026, 12, 20, tzinfo=timezone.utc)

def test_no_key_honest_status(monkeypatch):
    monkeypatch.setenv("ALR_NOKEY_PROVIDERS","0")
    monkeypatch.delenv("MODEL_API_KEY", raising=False)
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    st = providers.provider_status(BEFORE)
    assert not st["configured"] and not st["usable_now"]
    assert providers.generate("hi", now=BEFORE) is None
    d = client.get("/api/models").json()
    assert "provider" in d and d["provider"]["key_set"] is False
    assert "$0.07" in d["provider"]["paid_after_warning"]

def test_meta_defaults_and_mock_generate(monkeypatch):
    [monkeypatch.delenv(k,raising=False) for k in ("GROQ_API_KEY","GEMINI_API_KEY","GOOGLE_API_KEY")]
    monkeypatch.setenv("MODEL_API_KEY", "test-key-not-real")
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    monkeypatch.delenv("MODEL_BASE_URL", raising=False)
    monkeypatch.delenv("MODEL_NAME", raising=False)
    cfg = providers.provider_config()
    assert cfg["base_url"] == "https://api.meta.ai/v1" and cfg["model"] == "muse-ember-1.1"
    mock = MagicMock(); mock.json.return_value = {"choices": [{"message": {"content": "Hello from Ember"}}]}
    mock.raise_for_status.return_value = None
    with patch("backend.providers.requests.post", return_value=mock) as post:
        assert providers.generate("hi", now=BEFORE) == "Hello from Ember"
        args, kwargs = post.call_args
        assert args[0] == "https://api.meta.ai/v1/chat/completions"
        assert kwargs["headers"]["Authorization"] == "Bearer test-key-not-real"
        assert kwargs["json"]["model"] == "muse-ember-1.1"

def test_openrouter_defaults(monkeypatch):
    monkeypatch.delenv("MODEL_API_KEY", raising=False)
    monkeypatch.setenv("OPENROUTER_API_KEY", "or-test-key")
    monkeypatch.delenv("MODEL_BASE_URL", raising=False)
    monkeypatch.delenv("MODEL_NAME", raising=False)
    cfg = providers.provider_config()
    assert cfg["base_url"] == "https://openrouter.ai/api/v1"
    assert cfg["model"] == "meta/muse-ember-1.1:free"

def test_paid_guard_after_free_window(monkeypatch):
    monkeypatch.setenv("ALR_NOKEY_PROVIDERS","0")
    monkeypatch.setenv("MODEL_API_KEY", "test-key-not-real")
    monkeypatch.delenv("MODEL_ALLOW_PAID", raising=False)
    st = providers.provider_status(AFTER)
    assert not st["free_window"] and not st["usable_now"]
    assert "paused" in st["note"]
    assert providers.generate("hi", now=AFTER) is None
    monkeypatch.setenv("MODEL_ALLOW_PAID", "1")
    assert providers.provider_status(AFTER)["usable_now"]

def test_key_never_in_settings_or_status(monkeypatch):
    monkeypatch.setenv("MODEL_API_KEY", "super-secret-test-value")
    assert "super-secret-test-value" not in str(providers.provider_status(BEFORE))
    assert client.post("/api/settings", json={"key": "MODEL_API_KEY", "value": "x"}).status_code == 400
