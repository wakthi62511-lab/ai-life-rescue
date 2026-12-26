"""Bundle9 tests: TinyFish fetch starvation fix (live 26 Dec 20:05
fetch 1->1, accepted 0), best evidence window, date formats.
Mock only, no network. Run: python3 tests/test_bundle9_*.py"""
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
    "bundle9_websearch", STAGE / "backend" / "websearch.py")
ws = importlib.util.module_from_spec(spec)
sys.modules["bundle9_websearch"] = ws
spec.loader.exec_module(ws)
Q = "Bangladesh e SSC 2026 exam kobe hobe?"
os.environ.setdefault("TINYFISH_API_KEY", "test-key-not-real")
TEACHERS = "https://teachers.gov.bd/blog/details/839125"
TEACHERS_TEXT = (("Navigation SSC 2026 menu home notice archive " * 300)
    + "এসএসসি ২০২৬ পরীক্ষার রুটিন প্রকাশিত। তত্ত্বীয় পরীক্ষা শুরু "
      "২১ এপ্রিলের সকালে, শেষ ২০ মে ২০২৬। ব্যবহারিক ৭ জুন থেকে "
      "১৪ জুন ২০২৬। শিক্ষা বোর্ডের সময়সূচি অনুযায়ী। " * 3)

class Resp:
    status_code = 200
    def __init__(self, data): self._data = data
    def json(self): return self._data

def make_http(search_results, fetch_texts, fetched_urls=None):
    def http(method, url, headers, params=None, json_body=None, timeout=8):
        if method == "GET":
            return Resp({"results": search_results})
        urls = (json_body or {}).get("urls", [])
        if fetched_urls is not None: fetched_urls.extend(urls)
        return Resp({"results": [
            {"url": u, "title": fetch_texts[u][0], "text": fetch_texts[u][1]}
            for u in urls if u in fetch_texts]})
    return http

def boom(*a, **k): raise ConnectionError("plain fetch blocked")

def test_live_shape_seen_starvation_fixed():
    # Existing search fills MAX_CANDIDATES=20 seen keys incl. teachers
    # URL; plain fetch fails for all. Bundle8 then fetched only the
    # injected homepage (1->1). Bundle9 must TinyFetch teachers too.
    existing = [{"url": TEACHERS, "title": "SSC 2026 রুটিন",
                 "snippet": "এসএসসি ২০২৬ রুটিন", "provider": "Bing"}] + [
        {"url": f"https://example{i}.com/ssc-2026-exam",
         "title": f"SSC 2026 exam page {i}",
         "snippet": "SSC 2026 exam routine", "provider": "Bing"}
        for i in range(19)]
    tf_results = [
        {"url": TEACHERS, "title": "SSC 2026 পরীক্ষার রুটিন",
         "snippet": "এসএসসি ২০২৬ রুটিন শিক্ষা বোর্ড"},
        {"url": "https://rajshahieducationboard.gov.bd/",
         "title": "Rajshahi Board", "snippet": "SSC routine board"},
        {"url": "https://dhakaeducationboard.gov.bd/",
         "title": "Dhaka Board", "snippet": "SSC routine board"},
        {"url": "https://sylhetboard.gov.bd/",
         "title": "Sylhet Board", "snippet": "SSC routine board"},
        {"url": "https://bangladeshgov.org/ssc",
         "title": "SSC Bangladesh", "snippet": "SSC 2026 exam"},
        {"url": "https://ssc.org.na/ssc-2026", "title": "SSC 2026",
         "snippet": "SSC 2026 routine April"}]
    fetched = []
    ws._TINYFISH_CACHE.clear()
    res = ws.research_live(
        Q, search_fn=lambda q, n: (existing, []), getter=boom,
        _tinyfish_http=make_http(
            tf_results,
            {TEACHERS: ("SSC 2026 রুটিন | শিক্ষক বাতায়ন", TEACHERS_TEXT)},
            fetched))
    diag = res["retrieval_diagnostic"]
    assert diag["tinyfish_fetch_urls"] > 1, diag
    assert TEACHERS in fetched, fetched
    hosts = [ws._host_of(c["url"]) for c in res["sources"]]
    assert hosts == ["teachers.gov.bd"], (hosts, res["rejected_sources"])
    assert res["sources"][0]["source_type"] == "official"
    assert res["insufficient_evidence"] is False
    assert "২১ এপ্রিল" in res["sources"][0]["excerpt"]
    assert "ssc.org.na" not in diag["tinyfish_candidate_domains"]
    assert diag["tinyfish_accepted"] >= 1

def test_best_window_beats_nav_anchor():
    text = (("SSC 2026 menu notice archive gallery contact " * 400)
            + "এসএসসি ২০২৬ রুটিন শুরু ২১ এপ্রিল ২০২৬ শেষ ২০ মে। " * 5)
    win = ws._relevant_window(Q, text)
    assert "২১ এপ্রিল" in win, win[:200]
    assert ws._bd_exam_evidence(Q, "রুটিন", win)

def test_date_formats_and_suffix():
    assert ws._has_date_evidence("পরীক্ষা ২১ এপ্রিলের সকালে")
    assert ws._has_date_evidence("exam 2026-04-21 start")
    assert ws._has_date_evidence("exam 21.04.2026 start")
    assert ws._has_date_evidence("মে মাসে শেষ")
    assert not ws._has_date_evidence("মেয়ে মেধাবী ছাত্রী")
    assert ws._bd_exam_evidence(
        Q, "সময়সূচি",
        "মাধ্যমিক স্কুল সার্টিফিকেট ২০২৬ সময়সূচি ২১ এপ্রিল")

def test_title_only_still_rejected():
    # Gate not weakened: title evidence + nav excerpt, no date in text.
    ws._TINYFISH_CACHE.clear()
    res = ws.research_live(
        Q, search_fn=lambda q, n: ([], []), getter=boom,
        _tinyfish_http=make_http(
            [{"url": TEACHERS, "title": "SSC 2026 routine April",
              "snippet": "SSC 2026 routine"}],
            {TEACHERS: ("SSC 2026 routine April",
                        "Home about contact notice archive gallery "
                        "menu login register search. " * 10)}))
    assert res["sources"] == [], res["sources"]
    assert res["insufficient_evidence"] is True

def test_variant_order_news_before_site():
    v = ws.expand_query(Q)
    assert "পরীক্ষার রুটিন" in v[0] and "teachers.gov.bd" in v[1]
    assert "Prothom Alo" in v[3] and "site:" in v[4], v

def test_homepages_do_not_crowd_articles():
    news = "https://en.prothomalo.com/youth/education/ssc-2026-routine"
    text = ("SSC 2026 examinations routine Dhaka Board start 21 April "
            "2026 conclude 20 May 2026 practical 7 to 14 June. ") * 3
    results = [{"url": f"https://board{i}educationboard.gov.bd/",
                "title": "Board SSC", "snippet": "SSC 2026 routine board"}
               for i in range(6)] + [
        {"url": news, "title": "SSC 2026 routine published",
         "snippet": "SSC 2026 routine 21 April Dhaka Board"}]
    fetched = []
    ws._TINYFISH_CACHE.clear()
    res = ws.research_live(
        Q, search_fn=lambda q, n: ([], []), getter=boom,
        _tinyfish_http=make_http(results, {news: ("SSC routine", text)},
                                 fetched))
    assert news in fetched, fetched
    assert [c["source_type"] for c in res["sources"]] == ["trusted_bd_news"]

if __name__ == "__main__":
    fns = [(n, f) for n, f in sorted(globals().items())
           if n.startswith("test_") and callable(f)]
    failed = 0
    for name, fn in fns:
        try: fn(); print(f"PASS {name}")
        except Exception as e: failed += 1; print(f"FAIL {name}: {e!r}")
    print(f"{len(fns)-failed}/{len(fns)} passed")
    sys.exit(1 if failed else 0)
