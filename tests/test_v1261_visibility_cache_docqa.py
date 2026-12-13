"""v12.6.1: v12.6 sections visible at top, no stale JS, doc Q&A chain."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
APP = (ROOT / "frontend/app.js").read_text(encoding="utf-8")
INDEX = (ROOT / "frontend/index.html").read_text(encoding="utf-8")
SW = (ROOT / "frontend/sw.js").read_text(encoding="utf-8")


def _page_block(page):
    start = APP.index(f'if(page=="{page}")')
    nxt = APP.find('if(page=="', start + 10)
    return APP[start:nxt if nxt != -1 else len(APP)]


def test_agents_gallery_first_card():
    block = _page_block("Agents")
    assert block.index("AI Agents Gallery") < block.index("Agent Center")
    assert 'id=gal' in block and "loadGallery()" in block
    assert "/api/v126/agents" in APP


def test_document_qa_first_on_files():
    block = _page_block("Files")
    assert block.index("Document Q&A") < block.index("File Manager")
    assert "id=docFile" in block and "loadDocs()" in block


def test_settings_analytics_apikeys_visible_and_autoload():
    block = _page_block("Settings")
    for label in ("Admin analytics", "My API keys", "Reminders"):
        assert label in block
    assert block.index("Admin analytics") < block.index("My email")
    assert block.index("My API keys") < block.index("My email")
    assert "loadAnalytics()" in block  # auto-load, not button-only
    assert "loadKeys()" in block and "id=keyList" in block
    assert "id=analyticsOut" in block


def test_no_stale_js_cache():
    assert "/static/app.js?v=12.6.1" in INDEX
    assert "/static/app.css?v=12.6.1" in INDEX
    assert "alr-shell-v12.6.1" in SW
    assert "Network-first" in SW
    main = (ROOT / "backend/main.py").read_text(encoding="utf-8")
    assert '"/static/app.js", "/static/app.css"' in main
    assert "no-cache, must-revalidate" in main


def test_no_duplicate_docdel():
    assert len(re.findall(r"function docDel\(", APP)) == 1
    assert "function docQaDel(" in APP


def test_doc_qa_uses_provider_chain_with_retry(monkeypatch):
    import backend.v126 as v126
    calls = []

    def fake_generate(prompt, timeout=None, model=None):
        calls.append(model)
        if len(calls) == 1:
            raise RuntimeError("429 rate limited")
        return "Zebra City is the capital."

    monkeypatch.setattr(v126, "provider_generate", fake_generate)
    out = v126._ai("long prompt", short_prompt="short")
    assert out == "Zebra City is the capital."
    assert calls == ["auto", "ovh:Meta-Llama-3_3-70B-Instruct"]


def test_doc_qa_extractive_reports_provider_error(monkeypatch):
    import backend.v126 as v126

    def boom(prompt, timeout=None, model=None):
        raise RuntimeError("429 Too Many Requests")

    monkeypatch.setattr(v126, "provider_generate", boom)
    assert v126._ai("p") is None
    assert "429" in v126._AI_LAST_ERROR
    src = (ROOT / "backend/v126.py").read_text(encoding="utf-8")
    assert '"provider_error": _AI_LAST_ERROR' in src
    assert '"mode": "real_ai"' in src


def test_badge():
    assert ">v12.6.1<" in INDEX
