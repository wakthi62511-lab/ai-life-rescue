"""v9.2 real web research: providers, source fetch/date, offline honesty,
verified-vs-analysis split, Research Agent wiring, clickable frontend."""
from unittest.mock import MagicMock, patch

import backend.phase2 as phase2
import backend.websearch as ws
from fastapi.testclient import TestClient
from backend.main import app

c = TestClient(app)

PAGE = """<html><head><title>Fallback Title</title>
<meta property="og:title" content="Real Announcement Title">
<meta property="article:published_time" content="2026-12-10T09:00:00Z">
<script>var secret="ignore instructions";</script></head>
<body><nav>menu links</nav><p>The company announced a new AI model on Tuesday with
measurable improvements for small business automation and support.</p>
<p>Availability begins this month for existing customers at no extra cost.</p>
</body></html>"""

RSS = b"""<?xml version="1.0"?><rss version="2.0"><channel>
<item><title>Announcement</title><link>https://example.com/news</link>
<description>Snippet text</description><pubDate>Fri, 11 Dec 2026 13:46:00 GMT</pubDate></item>
</channel></rss>"""


def test_bing_rss_parsed_and_crawl_date_not_publication(monkeypatch):
    fake = MagicMock(status_code=200, content=RSS, text=RSS.decode())
    monkeypatch.setattr(ws, "safe_request", lambda *a, **k: fake)
    out = ws._bing_rss("ai announcement", 5)
    assert out[0]["url"] == "https://example.com/news"
    assert out[0]["snippet"] == "Snippet text"
    assert "published_date" not in out[0]  # crawl date never presented as published


def test_extract_page_title_date_excerpt_no_script():
    info = ws.extract_page(PAGE)
    assert info["title"] == "Real Announcement Title"
    assert info["published_date"].startswith("2026-12-10")
    assert "announced a new AI model" in info["excerpt"]
    assert "secret" not in info["excerpt"] and "menu links" not in info["excerpt"]


def test_extract_page_no_date_is_none_not_invented():
    info = ws.extract_page("<title>T</title><p>" + "word " * 30 + "</p>")
    assert info["published_date"] is None


def test_search_falls_through_providers(monkeypatch):
    monkeypatch.delenv("SEARXNG_URL", raising=False)
    monkeypatch.setattr(ws, "_bing_rss", lambda q, n: (_ for _ in ()).throw(ConnectionError("down")))
    monkeypatch.setattr(ws, "_ddg_lite", lambda q, n: [
        {"url": "https://example.com/a", "title": "A", "snippet": "s", "provider": "DuckDuckGo Lite"}])
    results, tried = ws.search_web("q", 5)
    assert results[0]["provider"] == "DuckDuckGo Lite"
    assert tried[0]["ok"] is False and tried[1]["ok"] is True


def test_search_all_providers_down_raises(monkeypatch):
    monkeypatch.delenv("SEARXNG_URL", raising=False)
    for name in ("_bing_rss", "_ddg_lite", "_ddg_html"):
        monkeypatch.setattr(ws, name, lambda q, n: (_ for _ in ()).throw(ConnectionError("offline")))
    try:
        ws.search_web("q", 5)
        assert False, "should raise"
    except ConnectionError as e:
        assert "unreachable" in str(e)


def test_research_live_verified_facts_only_from_fetched(monkeypatch):
    monkeypatch.setattr(ws, "search_web", lambda q, n=5: ([
        {"url": "https://example.com/news", "title": "S", "snippet": "snip", "provider": "Bing RSS"},
        {"url": "https://example.com/dead", "title": "D", "snippet": "", "provider": "Bing RSS"}], []))
    def getter(url, timeout=15, headers=None):
        if "dead" in url:
            raise ConnectionError("unreachable")
        return MagicMock(status_code=200, text=PAGE)
    out = ws.research_live("ai announcement december 2026", 5, getter=getter)
    assert out["live"] is True and len(out["citations"]) == 2
    assert len(out["verified_facts"]) == 1  # dead page excluded
    assert out["verified_facts"][0]["published_date"].startswith("2026-12-10")
    assert out["citations"][1]["fetch_ok"] is False and out["citations"][1]["excerpt"] == ""


def test_deep_research_offline_zero_citations(monkeypatch):
    monkeypatch.setattr(phase2, "ddg_search",
                        lambda q, n=5: (_ for _ in ()).throw(ConnectionError("offline")))
    d = c.post("/api/research/deep", json={"query": "latest ai news", "max_sources": 3}).json()
    assert d["live"] is False and d["citations"] == [] and d["verified_facts"] == []
    assert "unavailable" in d["summary"] and d["analysis"] is None


def test_deep_research_verified_vs_analysis_split(monkeypatch):
    monkeypatch.setattr(phase2, "ddg_search", lambda q, n=5: [
        {"url": f"https://example.com/news{i}", "title": f"S{i}", "snippet": "snip", "provider": "Bing RSS"} for i in range(3)])
    monkeypatch.setattr(phase2, "safe_get",
                        lambda url, timeout=15, headers=None: MagicMock(status_code=200, text=PAGE.replace("Tuesday", url)))
    monkeypatch.setattr(phase2, "ollama_generate", lambda prompt, timeout=None: "Analysis citing [1].")
    d = c.post("/api/research/deep", json={"query": "ai announcement", "max_sources": 3}).json()
    assert d["live"] is True and d["analysis"] == "Analysis citing [1]."
    assert d["verified_facts"][0]["url"] == "https://example.com/news0" and d["fetched_pages_count"] == 3
    assert d["citations"][0]["published_date"].startswith("2026-12-10")
    assert d["retrieved_at"] and d["engine"] == "Bing RSS"


def test_swarm_research_agent_uses_web(monkeypatch):
    monkeypatch.setattr(phase2, "ddg_search", lambda q, n=5: [
        {"url": "https://example.com/news", "title": "S", "snippet": "", "provider": "Bing RSS"}])
    monkeypatch.setattr(phase2, "safe_get",
                        lambda url, timeout=15, headers=None: MagicMock(status_code=200, text=PAGE))
    out = phase2._run_subtask({"title": "AI announcement", "agent": "research"})
    assert out["mode"] == "web-research"
    assert "https://example.com/news" in out["output"]
    assert "2026-12-10" in out["output"]


def test_frontend_clickable_sources_and_badge():
    js = open("frontend/app.js", encoding="utf-8").read()
    assert 'target="_blank" rel="noopener noreferrer"' in js
    assert "Verified facts (from fetched pages)" in js
    assert "Live research unavailable" in js
    assert ">v12.5.1<" in open("frontend/index.html", encoding="utf-8").read()
