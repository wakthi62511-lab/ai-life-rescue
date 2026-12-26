"""Bundle10 tests: official-label tightening, aggregator supersede,
visible publication dates, diagnostic accepted domains.
Live pool 26 Dec 20:15: accepted 5, alleducationboardresults.com
mislabelled official + conflicting 10 Apr, metadata tarikh dewa nai,
diagnostic/displayed domain mismatch. Mock only, no network."""
import importlib.util, os, sys, types
from pathlib import Path
STAGE = Path(__file__).resolve().parents[1]
_pkg = types.ModuleType("backend"); _pkg.__path__ = []
sys.modules.setdefault("backend", _pkg)
_hard = types.ModuleType("backend.hardening")
_hard.safe_get = lambda *a, **k: None
_hard.safe_request = lambda *a, **k: None
sys.modules.setdefault("backend.hardening", _hard)
spec = importlib.util.spec_from_file_location(
    "bundle10_websearch", STAGE / "backend" / "websearch.py")
ws = importlib.util.module_from_spec(spec)
sys.modules["bundle10_websearch"] = ws
spec.loader.exec_module(ws)
Q = "Bangladesh e SSC 2026 exam kobe hobe?"
os.environ.setdefault("TINYFISH_API_KEY", "test-key-not-real")

class Resp:
    status_code = 200
    def __init__(self, data): self._data = data
    def json(self): return self._data

def make_http(search_results, fetch_texts):
    def http(method, url, headers, params=None, json_body=None, timeout=8):
        if method == "GET":
            return Resp({"results": search_results})
        urls = (json_body or {}).get("urls", [])
        return Resp({"results": [
            {"url": u, "title": fetch_texts[u][0], "text": fetch_texts[u][1]}
            for u in urls if u in fetch_texts]})
    return http

def boom(*a, **k): raise ConnectionError("plain fetch blocked")

def test_official_host_exact_gov_bd_only():
    assert ws._official_bd_source("https://teachers.gov.bd/blog/1")
    assert ws._official_bd_source("https://rajshahieducationboard.gov.bd/n")
    assert ws._official_bd_source("https://nctb.gov.bd/")
    assert ws._official_bd_source("https://educationboardresults.gov.bd/")
    assert not ws._official_bd_source(
        "https://alleducationboardresults.com/ssc-result/ssc-routine")
    assert not ws._official_bd_source("https://nctb.example.com/")
    assert not ws._official_bd_source("https://students.bd/notice")
    assert ws._source_label(
        "https://alleducationboardresults.com/x") == "secondary source"
    assert ws._source_type(
        "https://alleducationboardresults.com/x") == "other"

def test_visible_publication_dates_honest():
    bn = ws.extract_page(
        "<html><head><title>রুটিন</title></head><body>"
        "<p>পরিচালক ১৬ মার্চ, ২০২৬ ০২:৪৫ অপরাহ্ণ</p>"
        "<p>এসএসসি ২০২৬ রুটিন পরীক্ষা শুরু ২১ এপ্রিল ২০২৬ শেষ ২০ মে। "
        "শিক্ষা বোর্ড সময়সূচি প্রকাশ করেছে সবার জন্য।</p></body></html>")
    assert bn["published_date"] == "2026-03-16", bn
    iso = ws.extract_page(
        "<html><body><p>Published Date 2026-01-15</p>"
        "<p>SSC 2026 routine exams begin April 21 2026 in Bangladesh "
        "education board schedule for all students here.</p></body></html>")
    assert iso["published_date"] == "2026-01-15", iso
    # Exam date alone is NOT a publication date.
    exam_only = ws.extract_page(
        "<html><body><p>SSC 2026 routine Bangladesh education board "
        "exams begin 21 April 2026 and conclude 20 May 2026 for all "
        "students in every board across the country this year.</p>"
        "</body></html>")
    assert exam_only["published_date"] is None, exam_only

def test_live_pool_aggregator_superseded_diag_matches():
    t1 = "https://teachers.gov.bd/blog/details/838635"
    t2 = "https://teachers.gov.bd/blog/details/839123"
    raj = "https://rajshahieducationboard.gov.bd/notice/ssc-2026"
    agg = "https://alleducationboardresults.com/ssc-result/ssc-routine"
    stu = "https://students.bd/en/notice/ssc-exam-routine-2026"
    news = "https://bdnews24.com/education/ssc-2026-routine"
    routine_bn = ("এসএসসি ২০২৬ পরীক্ষার রুটিন শিক্ষা বোর্ড। তত্ত্বীয় "
                  "পরীক্ষা শুরু ২১ এপ্রিল ২০২৬ শেষ ২০ মে ২০২৬। "
                  "সময়সূচি অনুযায়ী সকল বোর্ডে একই তারিখে পরীক্ষা। ") * 3
    texts = {
        t1: ("SSC Routine 2026 রুটিন",
             "পরিচালক ১৬ মার্চ, ২০২৬ ০২:৪৫ অপরাহ্ণ\n" + routine_bn),
        t2: ("SSC 2026 পরীক্ষার রুটিন",
             "সহকারী শিক্ষক ২৭ মার্চ, ২০২৬ ০৯:২০ পূর্বাহ্ণ\n" + routine_bn),
        raj: ("এসএসসি ২০২৬ সময়সূচি রাজশাহী বোর্ড", routine_bn),
        agg: ("SSC Routine 2026 All Education Board of Bangladesh",
              ("SSC 2026 routine Bangladesh education board examinations "
               "will begin on April 10, 2026 and conclude May 20, 2026. "
               "SSC Routine 2026 was released on August 08, 2026. ") * 3),
        stu: ("SSC Exam Routine 2026 Bangladesh",
              "Published Date 2026-01-15\n" +
              ("SSC 2026 routine Bangladesh education board theory exams "
               "begin April 21, 2026 continue until May 20, 2026. ") * 3),
        news: ("SSC 2026 routine bdnews24",
               ("SSC 2026 examinations routine Dhaka Board start 21 April "
                "2026 conclude 20 May 2026 practical June. ") * 3),
    }
    results = [{"url": u, "title": texts[u][0],
                "snippet": "SSC 2026 routine Bangladesh board"}
               for u in (t1, t2, raj, agg, stu, news)]
    ws._TINYFISH_CACHE.clear()
    res = ws.research_live(
        Q, search_fn=lambda q, n: ([], []), getter=boom,
        _tinyfish_http=make_http(results, texts))
    hosts = [ws._host_of(c["url"]) for c in res["sources"]]
    assert "alleducationboardresults.com" not in hosts, hosts
    assert "students.bd" not in hosts, hosts
    assert "teachers.gov.bd" in hosts and "bdnews24.com" in hosts, hosts
    for c in res["sources"]:
        if ws._host_of(c["url"]).endswith(".gov.bd"):
            assert c["source_type"] == "official", c
            assert c["source_label"] == "official board/gov source", c
        else:
            assert c["source_label"] != "official board/gov source", c
    teachers = [c for c in res["sources"]
                if ws._host_of(c["url"]) == "teachers.gov.bd"]
    assert teachers and all(c["published_date"] for c in teachers), teachers
    assert {c["published_date"] for c in teachers} <= {
        "2026-03-16", "2026-03-27"}, teachers
    diag = res["retrieval_diagnostic"]
    assert diag["accepted_domains"] == hosts, (diag, hosts)
    assert diag["accepted_source_types"] == [
        c["source_type"] for c in res["sources"]]
    assert res["insufficient_evidence"] is False
    assert any("superseded" in (r.get("reason") or "")
               for r in res["rejected_sources"]), res["rejected_sources"]
    shown = " ".join(c["excerpt"] for c in res["sources"])
    assert "April 10" not in shown

def test_no_official_secondary_unchanged():
    # Without official accepted, secondary path behaves as before
    # (labelled secondary, never official).
    stu = "https://students.bd/en/notice/ssc-exam-routine-2026"
    text = ("Published Date 2026-01-15\n" +
            ("SSC 2026 routine Bangladesh education board theory exams "
             "begin April 21, 2026 continue until May 20, 2026. ") * 3)
    ws._TINYFISH_CACHE.clear()
    res = ws.research_live(
        Q, search_fn=lambda q, n: ([], []), getter=boom,
        _tinyfish_http=make_http(
            [{"url": stu, "title": "SSC 2026 routine Bangladesh",
              "snippet": "SSC 2026 routine board"}],
            {stu: ("SSC 2026 routine Bangladesh", text)}))
    if res["sources"]:
        assert res["sources"][0]["source_label"] == "secondary source"
        assert res["sources"][0]["published_date"] == "2026-01-15"

def test_app_js_diag_labels():
    app = (STAGE / "frontend" / "app.js").read_text()
    assert "candidate domains:" in app and "accepted domains:" in app
    assert "accepted_domains" in app and "date_source" in app

if __name__ == "__main__":
    fns = [(n, f) for n, f in sorted(globals().items())
           if n.startswith("test_") and callable(f)]
    failed = 0
    for name, fn in fns:
        try: fn(); print(f"PASS {name}")
        except Exception as e: failed += 1; print(f"FAIL {name}: {e!r}")
    print(f"{len(fns)-failed}/{len(fns)} passed")
    sys.exit(1 if failed else 0)
