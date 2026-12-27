"""Sidebar P1 fixes 2026-12-27 (backend only, mocked, no network).

1. Research SSC2027: rejected-sources noise capped/deduped with count,
   junk nav never a verified fact, .gov.bd/board source prioritised.
2. Studio AI image: provider cooldown/backoff + same-prompt cache +
   deterministic seed, honest fallback.
3. Browser extract: example.com link parsed in fallback (Links != 0).
"""
import base64

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from backend import phase2, v125
from backend.main import app
from backend.websearch import (expand_query, extract_page,
                               html_to_text_and_links, is_junk_excerpt,
                               research_live, summarize_rejected,
                               _candidate_rank)

c = TestClient(app)

EXAMPLE_HTML = """<!doctype html><html><head><title>Example Domain</title>
<style>body{background:#eee}</style></head><body><div>
<h1>Example Domain</h1>
<p>This domain is for use in illustrative examples in documents.</p>
<p><a href="https://www.iana.org/domains/example">More information...</a></p>
</div></body></html>"""

SSC_BODY = ("The SSC 2027 examination will begin in February 2027 according "
            "to the Bangladesh education board notice for all boards. "
            "Students must complete registration before the deadline "
            "announced by their respective education board office. ")


class Page:
    def __init__(self, text, status=200):
        self.text, self.status_code = text, status


def html(title, body):
    return f"<html><head><title>{title}</title></head><body>{body}</body></html>"


# ---------- 3. Browser extract links ----------
def test_example_com_link_parsed():
    got = html_to_text_and_links(EXAMPLE_HTML, base_url="https://example.com/")
    assert got["title"] == "Example Domain"
    assert [l["href"] for l in got["links"]] == [
        "https://www.iana.org/domains/example"]
    assert got["links"][0]["text"] == "More information..."


def test_link_parser_unclosed_nested_relative_base():
    raw = ('<html><head><base href="https://example.com/sub/"></head><body>'
           '<a href="page1"><span>Nested</span> text'
           '<a HREF=/abs>Absolute path</a>'
           "<a href='https://iana.org/x?a=1&amp;b=2'>Entities</a>"
           '<a href="javascript:void(0)">Nope</a><a href="#frag">Frag</a>'
           "</body></html>")
    hrefs = [l["href"] for l in
             html_to_text_and_links(raw, base_url="https://example.com/")["links"]]
    assert hrefs == ["https://example.com/sub/page1",
                     "https://example.com/abs",
                     "https://iana.org/x?a=1&b=2"]


def test_browser_extract_fallback_links_not_zero(monkeypatch):
    monkeypatch.setattr(phase2, "safe_get",
                        lambda *a, **k: Page(EXAMPLE_HTML))
    monkeypatch.setattr(phase2, "playwright_available", lambda: False)
    d = c.post("/api/browser/extract",
               json={"url": "https://example.com/"}).json()
    assert d["engine"] == "requests-fallback"
    assert d["links_count"] == 1
    assert d["links"][0]["href"] == "https://www.iana.org/domains/example"


# ---------- 1a. Rejected sources cap/dedupe/count ----------
def test_summarize_rejected_caps_and_dedupes():
    rejected = ([{"url": f"https://s{i}.example/x", "title": f"S{i}",
                  "reason": "fetch failed: HTTP 403"} for i in range(15)]
                + [{"url": "https://s0.example/x", "title": "dup",
                    "reason": "fetch failed: HTTP 403"}] * 5
                + [{"url": "https://d.example/y", "title": "D",
                    "reason": "duplicate (canonical URL or normalized title)"}])
    out = summarize_rejected(rejected)
    assert len(out["rejected_sources"]) == 5
    assert out["rejected_sources_count"] == 16  # deduped total
    assert out["rejected_sources_omitted"] == 11
    assert out["rejected_reason_counts"]["fetch failed"] == 15


def test_research_rejected_noise_capped_in_response():
    results = [{"url": f"https://bad{i}.example/ssc", "title": f"Bad {i}",
                "snippet": "SSC 2027", "provider": "Bing RSS"}
               for i in range(18)]
    out = research_live(
        "SSC 2027 exam date Bangladesh", 5,
        search_fn=lambda q, n: (results, []),
        getter=lambda url, timeout=15, headers=None: Page("nope", 403))
    assert len(out["rejected_sources"]) <= 5
    assert out["rejected_sources_count"] >= len(out["rejected_sources"])
    assert (out["rejected_sources_omitted"]
            == out["rejected_sources_count"] - len(out["rejected_sources"]))


# ---------- 1b. Junk nav never a verified fact ----------
def test_junk_nav_detection():
    assert is_junk_excerpt("Home | About Us | Notice | Result | Routine | Contact")
    assert is_junk_excerpt("Skip to main content Screen reader Font size")
    assert is_junk_excerpt("Home About Notice Result Admission Gallery Contact Login")
    assert not is_junk_excerpt(SSC_BODY)


def test_fact_excerpt_excludes_nav():
    body = ("<p>Home | About Us | Notice | Result | Routine | Admission | "
            "Contact | Login</p>"
            "<p><a href='/'>Home</a> <a href='/notice'>Notice</a> "
            "<a href='/result'>Result</a> <a href='/routine'>Routine</a></p>"
            f"<p>{SSC_BODY}</p>")
    info = extract_page(html("SSC 2027 Notice", body))
    assert all("Home |" not in p for p in info["paragraphs"])
    assert any("February 2027" in p for p in info["paragraphs"])

    results = [{"url": "https://dhakaeducationboard.gov.bd/ssc-2027",
                "title": "SSC 2027", "snippet": "SSC 2027 exam",
                "provider": "Bing RSS"}]
    out = research_live(
        "SSC 2027 exam date Bangladesh", 5,
        search_fn=lambda q, n: (results, []),
        getter=lambda url, timeout=15, headers=None:
            Page(html("SSC 2027 Notice", body)))
    assert out["verified_facts"], out
    fact = out["verified_facts"][0]["fact_excerpt"]
    assert "February 2027" in fact
    assert "Home |" not in fact and "Login" not in fact


# ---------- 1c. Official board prioritised ----------
def test_official_board_ranking_and_variant():
    q = "SSC 2027 exam date Bangladesh board"
    official = {"url": "https://dhakaeducationboard.gov.bd/notice/ssc-2027",
                "title": "SSC 2027", "snippet": "SSC 2027 exam date"}
    aggregator = {"url": "https://ssc-result-blog.example/ssc-2027-exam-date",
                  "title": "SSC 2027 exam date Bangladesh board",
                  "snippet": "SSC 2027 exam date Bangladesh board"}
    assert _candidate_rank(q, official) < _candidate_rank(q, aggregator)
    assert any("site:gov.bd" in v for v in expand_query(q))
    assert any("site:gov.bd" in v
               for v in expand_query("এসএসসি ২০২৭ পরীক্ষা বোর্ড"))


def test_official_source_not_crowded_out():
    # 20 aggregators listed first, official board last: ranking +
    # admission must still fetch the official source.
    results = [{"url": f"https://blog{i}.example/ssc-2027",
                "title": f"SSC 2027 blog {i}", "snippet": "SSC 2027 exam",
                "provider": "Bing RSS"} for i in range(20)]
    results.append({"url": "https://educationboard.gov.bd/ssc-2027",
                    "title": "SSC 2027 official", "snippet": "SSC 2027 exam",
                    "provider": "Bing RSS"})

    def getter(url, timeout=15, headers=None):
        return Page(html("SSC 2027", f"<p>{SSC_BODY} Source {url} "
                                     "unique evidence words follow here.</p>"))

    out = research_live("SSC 2027 exam date Bangladesh", 5,
                        search_fn=lambda q, n: (results, []), getter=getter)
    urls = [v["url"] for v in out["verified_facts"]]
    assert "https://educationboard.gov.bd/ssc-2027" in urls, urls


# ---------- 2. Studio AI image cooldown/cache ----------
PNG = b"\x89PNG\r\n\x1a\n" + b"x" * 5000
JPG = b"\xff\xd8\xff" + b"x" * 5000


class Resp:
    def __init__(self, status=200, content=b"", headers=None, json=None):
        self.status_code = status
        self.ok = status < 400
        self.content = content
        self.headers = headers or {"content-type": "image/jpeg"}
        self._json = json or {}

    def json(self):
        return self._json


@pytest.fixture(autouse=True)
def _reset_image_state():
    v125._reset_image_provider_state()
    yield
    v125._reset_image_provider_state()


def test_retry_after_cooldown_skips_provider(monkeypatch):
    posts = {"n": 0}

    def post(*a, **k):
        posts["n"] += 1
        return Resp(status=429, headers={"retry-after": "90"})

    monkeypatch.setattr(v125.requests, "post", post)
    monkeypatch.setattr(v125.requests, "get",
                        lambda *a, **k: Resp(content=JPG))
    _, _, engine = v125._fetch_ai_image("a blue kite p1", 512, 512, "auto")
    assert "turbo" in engine and posts["n"] == 1
    # Second call: OVH is resting, must not be hammered again.
    v125._fetch_ai_image("a blue kite p1 again", 512, 512, "auto")
    assert posts["n"] == 1
    st = v125.image_ai_status()
    ovh = [p for p in st["providers"] if p["id"] == "ovh-sdxl"][0]
    assert ovh["cooling_down"] and ovh["cooldown_seconds_left"] > 0


def test_all_cooled_honest_error_no_calls(monkeypatch):
    for pid in ("ovh-sdxl", "pollinations-turbo", "pollinations-sana"):
        v125._image_record(pid, v125._ImageProviderError(
            f"{pid} 429", status=429, retry_after=60))
    monkeypatch.setattr(v125.requests, "post",
                        lambda *a, **k: pytest.fail("provider hammered"))
    monkeypatch.setattr(v125.requests, "get",
                        lambda *a, **k: pytest.fail("provider hammered"))
    with pytest.raises(HTTPException) as e:
        v125._fetch_ai_image("a red boat p1", 512, 512, "auto")
    assert e.value.status_code == 502
    assert "cooling down" in e.value.detail
    assert "local art" in e.value.detail


def test_pollinations_seed_deterministic(monkeypatch):
    urls = []
    monkeypatch.setattr(v125.requests, "post",
                        lambda *a, **k: Resp(status=429))
    def get(url, **k):
        urls.append(url)
        return Resp(content=JPG)
    monkeypatch.setattr(v125.requests, "get", get)
    v125._fetch_ai_image("same prompt p1", 512, 512, "auto")
    v125._fetch_ai_image("same prompt p1", 512, 512, "auto")
    assert urls[0] == urls[1] and "seed=" in urls[0]


def test_endpoint_same_prompt_cached(monkeypatch):
    calls = {"n": 0}

    def fake_fetch(prompt, w, h, m):
        calls["n"] += 1
        return JPG, "image/jpeg", "Pollinations AI image (turbo, free, no key)"

    monkeypatch.setattr(v125, "_fetch_ai_image", fake_fetch)
    body = {"prompt": "a calm lake at dawn p1 cache", "model": "auto"}
    r1 = c.post("/api/studio/image-ai", json=body)
    assert r1.status_code == 200, r1.text
    r2 = c.post("/api/studio/image-ai", json=body)
    assert r2.status_code == 200, r2.text
    assert calls["n"] == 1  # second served from cache, no provider call
    assert r2.json()["cached"] is True
    assert r2.json()["path"] == r1.json()["path"]
