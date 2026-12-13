"""v9.6 research reliability. Mocked tests use injected getter/search;
live test is marked and only asserts when network actually returns."""
import pytest
from backend.websearch import (verify_claims, assess_source_quality,
                               detect_contradictions, research_live, _terms)

CIT = [{"n": 1, "url": "https://openai.com/index/gpt-4/", "fetch_ok": True,
        "title": "GPT-4", "published_date": "2023-03-14",
        "excerpt": "GPT-4 is 82% less likely to respond to requests for disallowed "
                   "content and 40% more likely to produce factual responses than "
                   "GPT-3.5 on internal evaluations. Over 50 experts gave feedback."}]

def test_correct_date_and_percent_pass():
    v = verify_claims("GPT-4 was published on March 14, 2023 [1]. "
                      "It is 82% less likely to respond to disallowed content requests [1].", CIT)
    assert not [u for u in v["unsupported_claims"] if "date" in u["reason"] or "percentage" in u["reason"]]
    assert "NOT semantic" in v["method"]

def test_incorrect_date_and_percent_flagged():
    v = verify_claims("GPT-4 was published on March 14, 2024 and is 95% safer overall.", CIT)
    reasons = " ".join(u["reason"] for u in v["unsupported_claims"])
    assert "date" in reasons and "percentage" in reasons and not v["passed"]

def test_unsupported_claim_and_wrong_name_flagged():
    v = verify_claims("The model was built by Quantum Zebras Corporation in Atlantis "
                      "using lunar computers for training.", CIT)
    assert not v["passed"] and v["claims"]

def test_bad_citation_flagged():
    v = verify_claims("GPT-4 is 82% less likely to respond to disallowed content [9].", CIT)
    assert any("citation" in u["reason"] for u in v["unsupported_claims"])

def test_outdated_latest_claim_flagged():
    v = verify_claims("This is the latest current model available today for everyone.", CIT)
    assert any("outdated" in u["reason"] for u in v["unsupported_claims"])

def test_contradicting_sources_detected():
    c2 = {**CIT[0], "n": 2, "url": "https://example.com/a",
          "excerpt": "GPT-4 is 50% less likely to respond to requests for disallowed content overall."}
    cons = detect_contradictions([CIT[0], c2])
    assert cons and set(cons[0]["values"]) == {"82%", "50%"}

def test_source_quality_official_not_auto_trusted():
    q = assess_source_quality({"url": "https://example.gov/report", "fetch_ok": True,
                               "title": "Report", "excerpt": "x" * 200, "published_date": None})
    assert q["kind"] == "official/institutional" and q["limitations"]
    assert "not a truth verdict" in q["note"]

def test_bangla_banglish_terms_map():
    assert "research" in _terms("কৃত্রিম বুদ্ধিমত্তা গবেষণা")
    assert "research" in _terms("kritrim buddhimotta gobeshona")
    assert "research" in _terms("artificial intelligence research")

class Resp:
    status_code = 200
    def __init__(self, text): self.text = text

def _page(title, body):
    return f"<html><head><title>{title}</title></head><body><p>{body}</p></body></html>"

def test_duplicate_missing_failed_malformed():
    body = ("Artificial intelligence research findings show measurable progress "
            "in language models and evaluation methods across many benchmarks today.")
    pages = {"https://a.example/1": _page("AI research one", body),
             "https://a.example/1?utm_source=x": _page("AI research one", body),
             "https://b.example/2": "<html><body><p>tiny</p>",  # malformed/short
             }
    def getter(url, timeout=15, headers=None):
        if url not in pages: raise ConnectionError("fetch failed")
        return Resp(pages[url])
    def search(q, n):
        return ([{"url": u, "title": "AI research", "snippet": "", "provider": "Mock"}
                 for u in list(pages) + ["https://c.example/3"]], [])
    out = research_live("artificial intelligence research", 5, search_fn=search, getter=getter)
    assert out["fetched_pages_count"] == 1
    assert out["insufficient_evidence"] is True
    assert out["rejected_sources"]  # duplicate/malformed/failed all rejected with reasons
    assert out["confidence"] == "insufficient evidence"

def test_frontend_badge_v96():
    html = open("frontend/index.html").read()
    assert ">v12.5.0<" in html

@pytest.mark.live
def test_live_gpt4_date_extraction():
    """REAL retrieval (not mocked): skipped honestly if network unavailable."""
    out = research_live("fetch https://openai.com/index/gpt-4/", 3)
    if not out["live"]:
        pytest.skip("live network unavailable in this environment")
    fetched = [c for c in out["citations"] if c["fetch_ok"]]
    assert fetched and fetched[0]["published_date"] == "2023-03-14"
