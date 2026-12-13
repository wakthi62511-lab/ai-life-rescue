"""v10.1 generic-query research rescue: expansion, merge, ranking,
meta/JSON-LD fallback, synonym relevance, variant retry. Mocked except
one live test that skips honestly offline."""
import pytest
import backend.websearch as ws
from backend.websearch import expand_query, extract_page, research_live, _relevant


class Page:
    def __init__(self, text, status=200):
        self.text, self.status_code = text, status


def test_expand_query_generic_news_date():
    v = expand_query("AI news December 12 2026")
    assert v[0] == "AI news December 12 2026"
    assert any("announcement december 2026" in x for x in v)
    assert len(v) <= 4


def test_meta_jsonld_fallback_for_js_homepage():
    html = """<html><head><title>ChatGPT</title>
    <meta name="description" content="ChatGPT is an AI assistant by OpenAI for
    writing, coding and analysis tasks for everyone.">
    <script type="application/ld+json">{"@type":"WebSite","description":"Official artificial intelligence research and deployment company page with product and safety information for users worldwide."}</script>
    <script>var secret="should-not-appear";</script></head>
    <body><div id="root"></div></body></html>"""
    info = extract_page(html)
    assert len(info["excerpt"]) >= 120
    assert "artificial intelligence" in info["excerpt"]
    assert "should-not-appear" not in info["excerpt"]
    assert "fallback" in info["excerpt_source"]


def test_relevance_synonyms_and_date_group():
    ok, hits = _relevant("AI news December 12 2026", "Model launch",
                         "The company announced a new artificial intelligence "
                         "model in December 2026 for developers.")
    assert ok and len(hits) >= 2
    ok2, _ = _relevant("AI news December 12 2026", "ChatGPT",
                       "ChatGPT is an AI assistant for writing and coding.")
    assert not ok2  # undated homepage: only one evidence group


def test_merge_collects_all_providers(monkeypatch):
    monkeypatch.delenv("SEARXNG_URL", raising=False)
    monkeypatch.setattr(ws, "_bing_rss", lambda q, n: [
        {"url": "https://home.example/", "title": "Home", "snippet": "", "provider": "Bing RSS"}])
    monkeypatch.setattr(ws, "_ddg_lite", lambda q, n: [
        {"url": "https://news.example/story/1", "title": "Story", "snippet": "", "provider": "DuckDuckGo Lite"}])
    monkeypatch.setattr(ws, "_ddg_html", lambda q, n: [])
    results, tried = ws.search_web("ai news", 20, merge=True)
    assert {r["provider"] for r in results} == {"Bing RSS", "DuckDuckGo Lite"}
    assert len(tried) == 3


BODY = ("December 2026 artificial intelligence announcement with model "
        "release evidence and analysis for researchers worldwide. ") * 2


def test_variant_retry_until_three_fetched():
    calls = []

    def search(q, n):
        calls.append(q)
        if len(calls) == 1:  # generic query: only homepages, unreadable
            return ([{"url": "https://home.example/", "title": "Home",
                      "snippet": "", "provider": "Bing RSS"}], [])
        return ([{"url": f"https://s{i}.example/news/story-{i}",
                  "title": f"AI story {i}", "snippet": "ai announcement",
                  "provider": "DuckDuckGo Lite"} for i in range(3)], [])

    def getter(url, timeout=15, headers=None):
        if "home" in url:
            return Page("<html><body><div id=root></div></body></html>")
        return Page(f"<html><head><title>{url}</title></head><body>"
                    f"<p>{BODY} unique {url} extra evidence words here.</p></body></html>")

    out = research_live("AI news December 12 2026", 5, search_fn=search, getter=getter)
    assert len(calls) >= 2  # retried with expanded variant
    assert out["fetched_pages_count"] == 3
    assert out["insufficient_evidence"] is False
    assert "DuckDuckGo Lite" in out["provider"]


def test_badge_v101():
    assert ">v12.6.0<" in open("frontend/index.html", encoding="utf-8").read()


@pytest.mark.live
def test_live_generic_ai_news_query():
    """REAL retrieval: aim >=3 fetched for the owner's failing query."""
    out = research_live("AI news December 12 2026", 5)
    if not out["live"]:
        pytest.skip("live network unavailable in this environment")
    assert out["fetched_pages_count"] >= 3, out["rejected_sources"]
    assert out["insufficient_evidence"] is False
