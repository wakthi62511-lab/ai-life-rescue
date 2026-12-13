"""v9.3 research QC tests."""
from backend.websearch import canonical_url, research_live, extract_page

class Page:
    def __init__(self, text, status=200): self.text, self.status_code = text, status

def html(title, body, date=None):
    meta = f'<meta property="article:published_time" content="{date}">' if date else ""
    return f"<html><head><title>{title}</title>{meta}</head><body><p>{body}</p></body></html>"

BODY = ("December 2026 AI announcement details with model release evidence "
        "and analysis of the announcement for researchers worldwide today. ") * 2

def run(results, pages, query="December 2026 AI announcement"):
    def getter(url, timeout=15, headers=None):
        v = pages[url]
        if isinstance(v, Exception): raise v
        return v
    return research_live(query, 5, search_fn=lambda q, n: (results, [{"provider": "Bing RSS", "ok": True}]), getter=getter)

def R(url, title, provider="Bing RSS", snippet="snippet"):
    return {"url": url, "title": title, "snippet": snippet, "provider": provider}

def test_canonical_dedupe_and_counts():
    results = [R("https://www.a.com/x/?utm_source=z", "AI News One"),
               R("http://a.com/x", "AI News One copy"),
               R("https://b.com/y", "AI News One"),
               R("https://c.com/z", "Other AI Story"),
               R("https://d.com/w", "Third AI Story")]
    pages = {r["url"]: Page(html(r["title"], BODY + (" unique evidence alpha beta gamma delta epsilon zeta eta theta iota kappa lambda mu nu xi omicron pi rho sigma tau " * (i+1)))) for i, r in enumerate(results)}
    out = run(results, pages)
    assert out["search_results_count"] == 5
    assert out["unique_sources_count"] == 3, out
    assert out["fetched_pages_count"] == 3
    assert out["provider"] == "Bing RSS" and "Google" not in out["engine"]
    assert any("duplicate" in r["reason"] for r in out["rejected_sources"])
    assert out["insufficient_evidence"] is False

def test_missing_date_never_today_and_visible_date():
    assert extract_page(html("T", BODY))["published_date"] is None
    vis = html("T", "Published 11 December 2026. " + BODY)
    assert extract_page(vis)["published_date"] == "2026-12-11"
    results = [R(f"https://s{i}.com/a", f"Story {i}") for i in range(3)]
    pages = {r["url"]: Page(html(r["title"], BODY + str(i))) for i, r in enumerate(results)}
    out = run(results, pages)
    assert all(v["published_date"] is None for v in out["verified_facts"])

def test_repeated_snippet_excerpt_rejected():
    results = [R(f"https://s{i}.com/a", f"Story {i}", snippet="same snippet") for i in range(4)]
    pages = {r["url"]: Page(html(r["title"], BODY)) for r in results}  # identical page content
    out = run(results, pages)
    assert out["fetched_pages_count"] == 1
    assert out["insufficient_evidence"] is True
    assert "Insufficient evidence" in out["summary"]
    assert any("duplicate page content" in r["reason"] for r in out["rejected_sources"])

def test_failed_fetch_not_counted_and_irrelevant_rejected():
    results = [R("https://ok.com/a", "Good"), R("https://bad.com/a", "Bad"),
               R("https://irr.com/a", "Cooking"), R("https://ok2.com/a", "Good2"),
               R("https://ok3.com/a", "Good3")]
    pages = {"https://ok.com/a": Page(html("Good", BODY + " alpha evidence one two three four five six seven")),
             "https://bad.com/a": Page("nope", 403),
             "https://irr.com/a": Page(html("Cooking", "Recipes for pasta and salads with fresh herbs and olive oil for dinner parties at home. " * 3)),
             "https://ok2.com/a": Page(html("Good2", BODY + " beta different findings eight nine ten eleven twelve")),
             "https://ok3.com/a": Page(html("Good3", BODY + " gamma separate report thirteen fourteen fifteen sixteen"))}
    out = run(results, pages)
    assert out["fetched_pages_count"] == 3
    reasons = " ".join(r["reason"] for r in out["rejected_sources"])
    assert "fetch failed" in reasons and "irrelevant" in reasons
    assert all(v["url"] != "https://bad.com/a" for v in out["verified_facts"])

def test_provider_label_exact_not_google():
    results = [R(f"https://s{i}.com/a", f"S{i}", provider="DuckDuckGo Lite") for i in range(3)]
    pages = {r["url"]: Page(html(r["title"], BODY + str(i))) for i, r in enumerate(results)}
    out = research_live("December 2026 AI announcement", 5,
                        search_fn=lambda q, n: (results, []),
                        getter=lambda url, timeout=15, headers=None: pages[url])
    assert out["provider"] == "DuckDuckGo Lite" and out["engine"] == "DuckDuckGo Lite"

def test_facts_from_page_not_snippet():
    results = [R(f"https://s{i}.com/a", f"S{i}", snippet="SNIPPETONLY claim") for i in range(3)]
    pages = {r["url"]: Page(html(r["title"], BODY + str(i))) for i, r in enumerate(results)}
    out = run(results, pages)
    assert all("SNIPPETONLY" not in v["fact_excerpt"] for v in out["verified_facts"])
