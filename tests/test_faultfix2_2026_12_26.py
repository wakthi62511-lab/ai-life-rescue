"""Fault-fix bundle 2 (2026-12-26): algebra mirror, CV template,
research retrieval, owner wizard gate (frontend string checks).

Run: .venv/bin/python -m pytest \
  deploy-staging-2026-12-26-faultfix2/tests/test_faultfix2_2026_12_26.py -q
"""
import importlib.util
import sys
import types
from pathlib import Path

STAGE = Path(__file__).resolve().parents[1]

# Stub backend.hardening so staging websearch loads standalone
# (no repo code executed, no network in unit tests).
_pkg = types.ModuleType("backend"); _pkg.__path__ = []
sys.modules.setdefault("backend", _pkg)
_hard = types.ModuleType("backend.hardening")
_hard.safe_get = lambda *a, **k: None
_hard.safe_request = lambda *a, **k: None
sys.modules["backend.hardening"] = _hard


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


ti = _load("task_intent", STAGE / "backend" / "task_intent.py")
ws = _load("staging2_websearch", STAGE / "backend" / "websearch.py")
identity = _load("staging2_identity", STAGE / "backend" / "identity.py")
APP_JS = (STAGE / "frontend" / "app.js").read_text()

GARBLED = ["droughta", "abar admission echo", "thakbe na", "shorashon",
           "nishchota", "tumar", "tuar"]


# ---- FAULT 1: algebra language mirror ----
def test_algebra_banglish_exact_live_prompt():
    r, kind = ti.task_override("2x + 3 = 7 hole x er man koto?")
    assert kind == "math" and "x = 2" in r
    assert "Tahole" in r and "Here's" not in r and "Solve" not in r


def test_algebra_bangla():
    r, kind = ti.task_override("২x + ৩ = ৭ হলে x এর মান কত?")
    assert kind == "math" and "x = 2" in r and "সুতরাং" in r


def test_algebra_english_stays_english():
    r, kind = ti.task_override("If 2x + 3 = 7, what is the value of x?")
    assert kind == "math" and "x = 2" in r and "So x" in r
    assert "Tahole" not in r


def test_algebra_variants():
    assert "x = 5" in ti.math_reply("3x - 5 = 10 hole x koto?")
    assert "x = 4" in ti.math_reply("x + 6 = 10, find x")
    assert "x = 3" in ti.math_reply("5x = 15 solve koro")


def test_math_does_not_hijack_prose_or_cv():
    assert ti.math_reply("Ami HSC pass, amar kono job experience nai. "
                         "Ekta simple CV banai dao please.") is None
    assert ti.math_reply("my salary x = 5000 taka, is it enough?") is None
    assert ti.task_override("Assalamu alaikum, kemon acho?") is None


def test_identity_banglish_markers_hole_koto():
    assert identity.is_banglish("2x + 3 = 7 hole x er man koto?")
    assert not identity.is_banglish("What is the value of x in this hole?")


# ---- FAULT 2: CV template ----
def test_cv_banglish_exact_live_prompt():
    r, kind = ti.task_override(
        "Ami HSC pass, amar kono job experience nai. "
        "Ekta simple CV banai dao please.")
    assert kind == "cv"
    assert "HSC" in r and "fresher" in r.lower()
    assert "[Apnar naam]" in r and "[Apnar mobile number]" in r
    assert "apni" in r.lower() or "Apnar" in r
    for g in GARBLED:
        assert g not in r.lower(), g


def test_cv_bangla():
    r, kind = ti.task_override("আমি HSC পাস, অভিজ্ঞতা নেই। একটা CV বানিয়ে দাও।")
    assert kind == "cv" and "নাম:" in r and "HSC" in r and "ফ্রেশার" in r


def test_cv_english():
    r, kind = ti.task_override(
        "I passed HSC and I have no experience. Please make a simple CV.")
    assert kind == "cv" and "Name:" in r and "HSC" in r
    assert "fresher" in r.lower() and "Naam" not in r


def test_cv_fills_given_details_no_invention():
    r, _ = ti.task_override(
        "Amar naam Rahim Uddin, HSC pass, experience nai, "
        "mobile 01712345678. CV banai dao.")
    assert "Rahim Uddin" in r and "01712345678" in r
    assert "manager" not in r.lower() and "years" not in r.lower()


def test_cv_complex_or_long_stays_llm():
    assert ti.cv_reply("Please improve and rewrite my CV: " + "x" * 700) is None
    assert ti.cv_reply("CV ki jinish, bujhiye dao") is None


# ---- FAULT 3: research retrieval ----
Q = "Bangladesh e SSC 2026 exam kobe hobe?"


def test_core_terms_no_question_words():
    core = ws._core_terms(Q)
    assert "when" not in core and "ssc" in core and "exam" in core


def test_exam_variants_official_first():
    v = ws.expand_query(Q)
    assert any("education board" in x for x in v)
    assert any("dhakaeducationboard.gov.bd" in x for x in v)
    assert any("এসএসসি" in x for x in v)
    assert not any("announcement" in x or "release" in x for x in v)


def test_microsoft_exam_page_irrelevant():
    ok, _ = ws._relevant(Q, "Microsoft Certified: Azure Fundamentals exam",
                         "Schedule your certification exam with Microsoft Learn")
    assert ok is False


def test_bangla_board_page_relevant():
    ok, hits = ws._relevant(
        Q, "এসএসসি পরীক্ষার রুটিন ২০২৬ বাংলাদেশ বোর্ড",
        "ঢাকা বোর্ড এসএসসি পরীক্ষা রুটিন প্রকাশ করেছে")
    assert ok is True and hits


def test_candidate_rank_board_over_microsoft():
    board = {"url": "https://dhakaeducationboard.gov.bd/ssc-routine-2026",
             "title": "SSC routine 2026", "snippet": "SSC exam routine Bangladesh board"}
    ms = {"url": "https://learn.microsoft.com/certification/exam",
          "title": "Microsoft exam", "snippet": "certification exam schedule"}
    assert ws._candidate_rank(Q, board) < ws._candidate_rank(Q, ms)


def test_research_mocked_board_source_fetched():
    def fake_search(q, n):
        return ([{"url": "https://dhakaeducationboard.gov.bd/ssc-2026",
                  "title": "SSC exam routine 2026 Bangladesh board",
                  "snippet": "SSC পরীক্ষা রুটিন ২০২৬ ঢাকা বোর্ড",
                  "provider": "mock"},
                 {"url": "https://learn.microsoft.com/exam",
                  "title": "Microsoft exam", "snippet": "certification exam",
                  "provider": "mock"}], [])
    def fake_getter(url, timeout=5, headers=None):
        class P: status_code = 200
        P.text = ("<html><head><title>SSC exam routine 2026</title></head><body>"
                "<p>ঢাকা বোর্ড এসএসসি পরীক্ষা রুটিন ২০২৬ প্রকাশ করেছে। "
                "Bangladesh SSC exam routine 2026 board notice for all students "
                "with subject dates and exam centres across Bangladesh.</p>"
                "</body></html>")
        return P()
    out = ws.research_live(Q, 5, search_fn=fake_search, getter=fake_getter)
    assert out["fetched_pages_count"] >= 1
    urls = [c["url"] for c in out["citations"] if c["fetch_ok"]]
    assert any("educationboard" in u for u in urls)
    assert not any("microsoft" in u for u in urls)


def test_howto_expansion_preserved():
    v = ws.expand_query("Bangladesh e CV bananor niyom")
    assert any("how to write cv" in x for x in v)


# ---- FAULT 4: owner wizard gate (frontend) ----
def test_wizard_hidden_for_owner_and_dismissed():
    assert 'CURRENT_USER.username==="vendaje"' in APP_JS
    assert 'CURRENT_USER.role==="admin"' in APP_JS
    assert "alr_wiz_dismissed_" in APP_JS
    assert "!_isOwner&&!_wizDismissed" in APP_JS
    assert "setupDismiss" in APP_JS
    # new normal user path unchanged: wizard still rendered when gates pass
    assert "First-run setup" in APP_JS


def test_greeting_and_activity_not_regressed():
    assert "greeting()" in APP_JS and "_hasActivity" in APP_JS


# ---- ChatGPT audit cheap verified adds ----
def test_bangla_task_launcher():
    assert "আজ কী করতে চান?" in APP_JS and "taskGo" in APP_JS
    for card in ["CV বানাই", "পড়াশোনা", "প্রতারণা যাচাই", "গবেষণা"]:
        assert card in APP_JS


def test_send_disable_draft_preserve_bangla_error():
    assert "_sendBtn.disabled=true" in APP_JS
    assert "alr_chat_draft" in APP_JS
    assert "abar Send chap din" in APP_JS


def test_password_check_local_only():
    assert "password-strength" not in APP_JS  # no server POST of password
    assert "server-e pathano hoy nai" in APP_JS


def test_google_news_wrapper_ranked_last():
    wrap = {"url": "https://news.google.com/rss/articles/XYZ",
            "title": "SSC exam routine 2026 Bangladesh", "snippet": "SSC exam"}
    bd = {"url": "https://teachers.gov.bd/blog/details/838484",
          "title": "SSC 2026 routine", "snippet": "SSC exam routine Bangladesh"}
    assert ws._candidate_rank(Q, bd) < ws._candidate_rank(Q, wrap)
    # underscore URL boundary: SSC_2026_Routine.pdf counts as ssc hit
    assert "ssc" in ws._core_hits(Q, "", "", "https://dhakaeducationboard.gov.bd/data/SSC_2026_Routine.pdf")


# ---- TinyFish fallback (mocked; no key, no network) ----
class _Resp:
    def __init__(self, status, data):
        self.status_code = status
        self._data = data
    def json(self):
        return self._data


def _tf_http_factory(search_results, fetch_text, status=200):
    def http(method, url, headers, params=None, json_body=None, timeout=8):
        assert headers.get("X-API-Key") is not None
        assert "Authorization" not in headers
        if "api.search.tinyfish.ai" in url:
            return _Resp(status, {"query": params["query"],
                                  "results": search_results,
                                  "total_results": len(search_results), "page": 0})
        assert "api.fetch.tinyfish.ai" in url
        assert len(json_body["urls"]) <= 5
        return _Resp(status, {"results": [
            {"url": u, "final_url": u, "title": "Fetched page",
             "text": fetch_text, "published_date": None}
            for u in json_body["urls"]], "errors": []})
    return http


def _empty_search(q, n):
    return [], []


def test_tinyfish_board_source_accepted_and_cited(monkeypatch):
    monkeypatch.setenv("TINYFISH_API_KEY", "test-key-not-real")
    http = _tf_http_factory(
        [{"position": 1, "site_name": "dhakaeducationboard.gov.bd",
          "title": "SSC Routine 2026 - Dhaka Education Board",
          "snippet": "SSC exam routine 2026 Bangladesh board",
          "url": "https://dhakaeducationboard.gov.bd/ssc-routine-2026"}],
        "ঢাকা বোর্ড এসএসসি পরীক্ষা রুটিন ২০২৬ প্রকাশ করেছে। "
        "Bangladesh SSC exam routine 2026 education board notice with "
        "subject-wise exam dates for all SSC candidates in Bangladesh.")
    out = ws.research_live(Q, 5, search_fn=_empty_search, _tinyfish_http=http)
    assert out["fetched_pages_count"] >= 1
    assert any("educationboard" in c["url"] for c in out["citations"] if c["fetch_ok"])


def test_tinyfish_irrelevant_rejected_honest(monkeypatch):
    monkeypatch.setenv("TINYFISH_API_KEY", "test-key-not-real")
    http = _tf_http_factory(
        [{"position": 1, "site_name": "learn.microsoft.com",
          "title": "Microsoft certification exam",
          "snippet": "Schedule your Microsoft exam",
          "url": "https://learn.microsoft.com/certification/exam"}],
        "Microsoft certification exam scheduling, exam policies and "
        "exam retake rules for Microsoft Learn certification candidates "
        "worldwide. Book your exam appointment online today now.")
    out = ws.research_live(Q, 5, search_fn=_empty_search, _tinyfish_http=http)
    assert out["fetched_pages_count"] == 0
    assert out["insufficient_evidence"] is True


def test_tinyfish_429_and_no_key_fallback_no_crash(monkeypatch):
    monkeypatch.setenv("TINYFISH_API_KEY", "test-key-not-real")
    http429 = _tf_http_factory([], "", status=429)
    out = ws.research_live(Q, 5, search_fn=_empty_search, _tinyfish_http=http429)
    assert out["fetched_pages_count"] == 0 and out["insufficient_evidence"] is True
    monkeypatch.delenv("TINYFISH_API_KEY", raising=False)
    assert ws._tinyfish_search(Q) == []
    assert ws._tinyfish_fetch_map(["https://example.com"]) == {}
    out = ws.research_live(Q, 5, search_fn=_empty_search)
    assert out["fetched_pages_count"] == 0
