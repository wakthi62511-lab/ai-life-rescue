"""v12.4 no-key free fallbacks: Pollinations + OVHcloud anonymous.
Mocked HTTP. Limit text must be an error, never a fake AI reply."""
import os, tempfile
os.environ.setdefault("ALR_DB", tempfile.mktemp(suffix=".db"))
from unittest.mock import patch, MagicMock
from backend import providers

KEYS = ["GROQ_API_KEY","GEMINI_API_KEY","GOOGLE_API_KEY","OPENROUTER_API_KEY",
        "MODEL_API_KEY","GITHUB_MODELS_TOKEN","GITHUB_TOKEN"]

def _clear(mp):
    for k in KEYS: mp.delenv(k, raising=False)
    mp.delenv("ALR_NOKEY_PROVIDERS", raising=False)

def _mock(text):
    m = MagicMock(); m.raise_for_status.return_value = None
    m.json.return_value = {"choices":[{"message":{"content":text}}]}
    return m

def test_nokey_usable_without_any_key(monkeypatch):
    _clear(monkeypatch)
    st = providers.provider_status()
    assert st["usable_now"] and st["provider"] == "kilo"
    assert not st["key_set"] and "no key" in st["note"]
    assert "Kilo" in st["note"]
    avail = [m for m in st["available_models"] if m["available"]]
    assert {m["provider"] for m in avail} == {"auto", "kilo", "pollinations", "ovh"}

def test_pollinations_call_no_auth_header(monkeypatch):
    _clear(monkeypatch)
    with patch("backend.providers.requests.post", return_value=_mock("Real reply")) as post:
        assert providers.generate("hi") == "Real reply"
        assert post.call_args[0][0] == "https://api.kilo.ai/api/gateway/chat/completions"
        assert "Authorization" not in post.call_args[1]["headers"]
        assert post.call_args[1]["json"]["model"] == "nvidia/nemotron-3.5-lightning:free"

def test_limit_message_is_error_falls_to_next_model(monkeypatch):
    _clear(monkeypatch)
    limit = _mock("Free limit reached: 100 replies a day per IP. get unlimited replies")
    with patch("backend.providers.requests.post",
               side_effect=[limit, _mock("Next reply")]) as post:
        assert providers.generate("hi") == "Next reply"
        assert "kilo.ai" in post.call_args_list[1][0][0]
        assert "Authorization" not in post.call_args_list[1][1]["headers"]

def test_both_limited_raises_not_fake(monkeypatch):
    _clear(monkeypatch)
    limit = _mock("Free limit reached: 100 replies a day per IP")
    with patch("backend.providers.requests.post", side_effect=[limit]*20):
        try:
            providers.generate("hi"); assert False
        except RuntimeError as e:
            assert "provider_error" in str(e)

def test_kill_switch(monkeypatch):
    _clear(monkeypatch); monkeypatch.setenv("ALR_NOKEY_PROVIDERS", "0")
    assert not providers.provider_status()["usable_now"]
    assert providers.generate("hi") is None

def test_key_provider_still_primary(monkeypatch):
    _clear(monkeypatch); monkeypatch.setenv("GROQ_API_KEY", "test-not-real")
    assert providers.provider_status()["provider"] == "groq"
