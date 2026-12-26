"""Bundle8 tests: research acceptance (official/trusted BD news),
Bangla-digit relevance, TinyFetch window rescue, diagnostic domains/
reject reasons, dashboard provider line Bangla.

Run: python3 tests/test_bundle8_research_accept_2026_12_26.py
(pytest-compatible too; no pytest fixtures, no network — mock TinyFish.)
"""
import importlib.util
import os
import sys
import types
from pathlib import Path

STAGE = Path(__file__).resolve().parents[1]
_pkg = types.ModuleType("backend"); _pkg.__path__ = []
sys.modules.setdefault("backend", _pkg)
_hard = types.ModuleType("backend.hardening")
_hard.safe_get = lambda *a, **k: None
_hard.safe_request = lambda *a, **k: None
sys.modules.setdefault("backend.hardening", _hard)


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


ws = _load("bundle8_websearch", STAGE / "backend" / "websearch.py")
APP = (STAGE / "frontend" / "app.js").read_text(encoding="utf-8")
SRC = (STAGE / "backend" / "websearch.py").read_text(encoding="utf-8")
Q = "Bangladesh e SSC 2026 exam kobe hobe?"
os.environ.setdefault("TINYFISH_API_KEY", "test-key-not-real")


class Resp:
    status_code = 200
    def __init__(self, data):
        self._data = data
    def json(self):
        return self._data


def make_http(search_results, fetch_texts):
    """Mock TinySearch (GET) + TinyFetch (POST). fetch_texts:
    url -> (title, text). Missing URL = TinyFetch returned nothing."""
    def http(method, url, headers, params=None, json_body=None, timeout=8):
        assert headers.get("X-API-Key"), "env key header missing"
        if method == "GET":
            return Resp({"results": search_results})
        out = []
        for u in (json_body or {}).get("urls", []):
            if u in fetch_texts:
                title, text = fetch_texts[u]
                out.append({"url": u, "title": title, "text": text})
        return Resp({"results": out})
    return http


def run(search_results, fetch_texts, query=Q):
    ws._TINYFISH_CACHE.clear()  # mock isolation between tests
    return ws.research_live(
        query,
        search_fn=lambda q, n: ([], []),
        getter=lambda *a, **k: (_ for _ in ()).throw(
            ConnectionError("existing fetch blocked in test")),
        _tinyfish_http=make_http(search_results, fetch_texts))


TEACHERS_URL = "https://teachers.gov.bd/blog/details/839125"
TEACHERS_TEXT = (
    ("Navigation menu home about contact notice archive gallery " * 80)
    + "এসএসসি ২০২৬ পরীক্ষার রুটিন প্রকাশিত। তত্ত্বীয় পরীক্ষা শুরু "
      "২১ এপ্রিল ২০২৬, শেষ ২০ মে ২০২৬। প্রতিদিন সকাল ১০টা থেকে "
      "দুপুর ১টা। ব্যবহারিক পরীক্ষা ৭ জুন থেকে ১৪ জুন ২০২৬। "
      "মাধ্যমিক ও উচ্চ মাধ্যমিক শিক্ষা বোর্ডের রুটিন অনুযায়ী। " * 3)


def test_teachers_gov_bangla_digits_accepted_official():
    res = run(
        [{"url": TEACHERS_URL, "title": "SSC 2026 পরীক্ষার রুটিন",
          "snippet": "এসএসসি ২০২৬ রুটিন শিক্ষা বোর্ড"},
         {"url": "https://ssc.org.na/ssc-2026", "title": "SSC 2026 exam",
          "snippet": "SSC 2026 routine April"},
         {"url": "https://ssc.gov.in/ssc-2026", "title": "SSC CGL 2026 notification",
          "snippet": "SSC 2026 routine April"}],
        {TEACHERS_URL: ("SSC 2026 পরীক্ষার রুটিন | শিক্ষক বাতায়ন",
                        TEACHERS_TEXT),
         "https://ssc.org.na/ssc-2026": ("SSC", "Bangladesh SSC 2026 "
                                         "routine 21 April 2026 exam " * 10),
         "https://ssc.gov.in/ssc-2026": ("SSC", "Bangladesh SSC 2026 "
                                         "routine 21 April 2026 exam " * 10)})
    hosts = [ws._host_of(c["url"]) for c in res["sources"]]
    assert hosts == ["teachers.gov.bd"], hosts
    assert res["sources"][0]["source_type"] == "official"
    assert res["insufficient_evidence"] is False
    diag = res["retrieval_diagnostic"]
    assert diag["tinyfish_env_present"] is True
    assert diag["tinyfish_attempted"] is True
    assert diag["tinyfish_accepted"] >= 1
    assert diag["tinyfish_candidate_domains"][0] == "teachers.gov.bd"
    assert "ssc.org.na" not in diag["tinyfish_candidate_domains"]
    assert "ssc.gov.in" not in diag["tinyfish_candidate_domains"]
    assert diag["reject_reasons"]["non_bd"] >= 2, diag["reject_reasons"]
    assert diag["tinyfish_fetch_returned"] >= 1
    assert diag["accepted_source_types"] == ["official"]
    # routine text survived nav prefix (window/chunk rescue)
    assert "২১ এপ্রিল" in res["sources"][0]["excerpt"]


def test_prothom_alo_accepted_secondary_labelled():
    url = "https://en.prothomalo.com/youth/education/ssc-2026-routine"
    text = ("The schedule for the 2026 Secondary School Certificate (SSC) "
            "examinations has been published. According to the routine "
            "issued by the Dhaka Board of Intermediate and Secondary "
            "Education, the 2026 SSC examinations will start on 21 April "
            "and conclude on 20 May. Each exam begins at 10:00 am. "
            "Practical examinations will be held from 7 to 14 June. ") * 3
    res = run(
        [{"url": url, "title": "SSC examination 2026 routine published",
          "snippet": "SSC 2026 exams start 21 April Dhaka Board routine"}],
        {url: ("SSC examination 2026: routine published", text)})
    assert len(res["sources"]) == 1, res["rejected_sources"]
    src = res["sources"][0]
    assert src["source_type"] == "trusted_bd_news"
    assert "Prothom Alo" in src["source_label"]
    assert "verify" in src["source_label"]
    assert res["insufficient_evidence"] is False
    assert res["verified_facts"][0]["source_type"] == "trusted_bd_news"


def test_irrelevant_bd_news_rejected():
    url = "https://en.prothomalo.com/sports/cricket/ssc-school-cup"
    text = ("School cricket cup 2026 final will be played in April at "
            "the stadium. Students cheered for their teams in the "
            "tournament match on Sunday afternoon in Dhaka city. ") * 4
    res = run(
        [{"url": url, "title": "SSC school cricket cup 2026",
          "snippet": "SSC school cricket final April 2026"}],
        {url: ("SSC school cricket cup 2026", text)})
    assert res["sources"] == []
    assert res["insufficient_evidence"] is True
    assert res["retrieval_diagnostic"]["reject_reasons"]["irrelevant"] >= 1


def test_challenge_and_fetch_empty_reasons():
    board = "https://dhakaeducationboard.gov.bd/ssc-routine-2026"
    res = run(
        [{"url": board, "title": "SSC 2026 routine",
          "snippet": "SSC 2026 routine education board"},
         {"url": TEACHERS_URL, "title": "SSC 2026 রুটিন",
          "snippet": "এসএসসি ২০২৬ রুটিন"}],
        {board: ("Just a moment", "Cloudflare captcha verify you are "
                                  "human. Checking your browser.")})
    diag = res["retrieval_diagnostic"]
    assert res["sources"] == []
    assert diag["reject_reasons"]["challenge"] >= 1, diag["reject_reasons"]
    assert diag["reject_reasons"]["fetch_empty"] >= 1, diag["reject_reasons"]
    assert diag["tinyfish_fetch_returned"] >= 1


def test_relevance_units_bangla_digits_and_months():
    ok, _ = ws._relevant(Q, "এসএসসি রুটিন",
                         "এসএসসি ২০২৬ পরীক্ষা শুরু ২১ এপ্রিল, শেষ ২০ মে।",
                         TEACHERS_URL)
    assert ok
    assert ws._bd_exam_evidence(Q, "রুটিন",
                                "এসএসসি ২০২৬ রুটিন ২১ এপ্রিল")
    assert not ws._bd_exam_evidence(
        Q, "cricket", "SSC cup 2026 April final", strict_news=True)
    assert ws._trusted_bd_news("https://www.bdnews24.com/x") == "bdnews24"
    assert ws._trusted_bd_news("https://fakeprothomalo.com/x") == ""
    assert ws._source_type("https://ssc.org.na/x") == "other"
    ok, _ = ws._relevant(Q, "SSC 2026 routine Bangladesh",
                         "SSC 2026 routine 21 April Bangladesh board",
                         "https://ssc.org.na/x")
    assert not ok  # non-BD ccTLD never accepted


def test_exam_variants_tinyfish_first_three():
    v = ws.expand_query(Q)
    assert "পরীক্ষার রুটিন শিক্ষা বোর্ড" in v[0]
    assert "teachers.gov.bd" in v[1]
    assert "Prothom Alo" in v[3]  # Bundle9: news before site:
    assert "dhakaeducationboard.gov.bd" in v[4]
    assert len(v) <= 7


def test_diagnostic_render_and_provider_line():
    assert APP.count("TF search") == 2
    assert APP.count("env names:") == 2
    assert "tinyfish_candidate_domains" in APP
    assert "reject_reasons" in APP
    assert "source_label" in APP
    assert "real AI provider is connected" not in APP
    assert "AI ready na hole honest fallback dekhabe" in APP
    assert "kilo" not in APP.lower()


if __name__ == "__main__":
    fns = [(n, f) for n, f in sorted(globals().items())
           if n.startswith("test_") and callable(f)]
    failed = 0
    for name, fn in fns:
        try:
            fn(); print(f"PASS {name}")
        except Exception as e:  # noqa: BLE001
            failed += 1; print(f"FAIL {name}: {e!r}")
    print(f"{len(fns) - failed}/{len(fns)} passed")
    sys.exit(1 if failed else 0)
