import pathlib, sys, types, importlib.util
_h = types.ModuleType("backend.hardening")
_h.safe_get = lambda *a, **k: (_ for _ in ()).throw(Exception("stub"))
_h.safe_request = _h.safe_get
_pkg = types.ModuleType("backend"); _pkg.__path__ = []
sys.modules.setdefault("backend", _pkg); sys.modules["backend.hardening"] = _h
spec = importlib.util.spec_from_file_location("ws", pathlib.Path(__file__).parents[1]/"backend/websearch.py")
ws = importlib.util.module_from_spec(spec); spec.loader.exec_module(ws)

class Page:
    status_code = 200
    text = ("<html><head><title>জাতীয় শিক্ষাক্রম ও পাঠ্যপুস্তক বোর্ড (এনসিটিবি)</title></head>"
            "<body><h1>২০২৬ শিক্ষাবর্ষের মাধ্যমিক স্তরের নবম-দশম শ্রেণির পাঠ্যপুস্তক</h1>"
            "<p>National Curriculum and Textbook Board Bangladesh official textbooks.</p></body></html>")

GENERIC = [
    {"url": "https://en.wikipedia.org/wiki/Bangladesh", "title": "Bangladesh SSC syllabus subjects", "snippet": "Bangladesh education class 10", "provider": "t"},
    {"url": "https://www.unicef.org/bangladesh/education", "title": "Bangladesh education", "snippet": "SSC class 10 subjects", "provider": "t"},
    {"url": "https://sscroutine.com/ssc-syllabus/", "title": "SSC Syllabus Bangladesh NCTB", "snippet": "subjects list", "provider": "t"},
]

def test_expand_nctb_first_no_site_duplication():
    v = ws.expand_query("site:nctb.gov.bd class 10 SSC syllabus Bangladesh")
    assert v[0].startswith("site:nctb.gov.bd") and "পাঠ্যপুস্তক" in v[0]
    assert all(vv.count("site:") <= 1 for vv in v)
    v2 = ws.expand_query("Bangladesh SSC class 10 syllabus 2026 subjects NCTB official sources")
    assert v2[0].startswith("site:nctb.gov.bd")

def test_official_gate_rejects_generic_seed_verified():
    out = ws.research_live(
        "Bangladesh SSC class 10 syllabus 2026 subjects NCTB official sources",
        search_fn=lambda q, n: (list(GENERIC), []),
        getter=lambda url, **k: Page())
    urls = [v["url"] for v in out["verified_facts"]]
    assert any("nctb.gov.bd" in u for u in urls), urls
    assert not any("wikipedia" in u or "unicef" in u or "sscroutine" in u for u in urls), urls
    assert out["rejected_reason_counts"].get("official-source gate", 0) >= 1
    fact = [v for v in out["verified_facts"] if v["n"] == 0][0]["fact_excerpt"]
    assert "class 10" in fact and "nctb.gov.bd" in fact
    assert not out["insufficient_evidence"]

def test_site_query_zero_search_still_official_seed():
    out = ws.research_live(
        "site:nctb.gov.bd class 10 SSC syllabus Bangladesh",
        search_fn=lambda q, n: ([], []),
        getter=lambda url, **k: Page())
    assert any("nctb.gov.bd" in v["url"] for v in out["verified_facts"])
    assert out["fetched_pages_count"] >= 1

def test_non_nctb_query_unaffected():
    assert not ws._nctb_intent("latest cricket news Bangladesh")
    assert ws._official_bd_url("https://nctb.gov.bd/x")
    assert not ws._official_bd_url("https://nctbbook.bd/x")
    assert not ws._official_bd_url("https://fake-gov.bd.evil.example/x")
