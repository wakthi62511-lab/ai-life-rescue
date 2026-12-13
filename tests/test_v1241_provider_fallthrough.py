"""v12.6.0: selected/default provider failure falls through chain to
Pollinations/OVH instead of offline. Masked key = no key. Mocked HTTP."""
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

def _fail():
    m = MagicMock(); m.raise_for_status.side_effect = RuntimeError("401")
    return m

def test_masked_openrouter_key_default_is_pollinations(monkeypatch):
    _clear(monkeypatch)
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-v1-ea0••••••••2dfb")
    st = providers.provider_status()
    assert st["provider"] == "pollinations" and st["usable_now"]
    assert st["default_model"] == "auto"
    assert st["available_models"][0]["id"] == "auto"
    assert st["available_models"][0]["available"]
    orow = [p for p in st["providers"] if p["id"] == "openrouter"][0]
    assert orow["key_invalid"] and not orow["usable_now"] and not orow["key_set"]

def test_selected_openrouter_fails_falls_to_pollinations(monkeypatch):
    _clear(monkeypatch); monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-valid-looking")
    with patch("backend.providers.requests.post",
               side_effect=[_fail(), _mock("Pollinations reply")]) as post:
        assert providers.generate("hi", model="openrouter:meta-llama/llama-3.3-70b-instruct:free") == "Pollinations reply"
        assert "openrouter.ai" in post.call_args_list[0][0][0]
        assert "pollinations" in post.call_args_list[1][0][0]

def test_selected_masked_not_tried_pollinations_answers(monkeypatch):
    _clear(monkeypatch)
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-v1-••••")
    with patch("backend.providers.requests.post", return_value=_mock("Free reply")) as post:
        assert providers.generate("hi", model="openrouter:x:free") == "Free reply"
        assert "pollinations" in post.call_args[0][0]

def test_auto_and_stream_fallthrough(monkeypatch):
    _clear(monkeypatch); monkeypatch.setenv("GROQ_API_KEY", "gsk-valid")
    with patch("backend.providers.requests.post",
               side_effect=[_fail(), _mock("Auto reply")]):
        assert providers.generate("hi", model="auto") == "Auto reply"
    # stream: first provider errors before tokens, second streams
    bad = MagicMock(); bad.__enter__ = MagicMock(side_effect=RuntimeError("down")); bad.__exit__ = MagicMock(return_value=False)
    good = MagicMock(); good.__enter__ = MagicMock(return_value=good); good.__exit__ = MagicMock(return_value=False)
    good.raise_for_status.return_value = None
    good.iter_lines.return_value = [b'data: {"choices":[{"delta":{"content":"Hi"}}]}', b"data: [DONE]"]
    with patch("backend.providers.requests.post", side_effect=[bad, good]):
        assert "".join(providers.generate_stream("hi", model="groq:llama-3.3-70b-versatile")) == "Hi"

def test_ollama_model_name_not_hijacked(monkeypatch):
    _clear(monkeypatch)
    assert providers._targets("llama3.2:3b") == []

def test_version():
    assert ">v12.6.0<" in open("frontend/index.html", encoding="utf-8").read()
