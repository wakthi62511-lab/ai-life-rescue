"""Bundle3 live-retest fault patch (2026-12-26, FaultFix2 10a4bc7).

A Research: ssc-na.com accepted, TinyFish not triggered on
  irrelevant-only fetch, verification jargon in summary.
B Accident: bleeding road accident got chest-pain template.
C Scholarship trap fell through to provider-unavailable jargon.

Run: .venv/bin/python -m pytest \
  deploy-staging-2026-12-26-bundle3/tests/test_bundle3_livefix_2026_12_26.py -q
"""
import importlib.util
import sys
import types
from pathlib import Path

import pytest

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


ws = _load("bundle3_websearch", STAGE / "backend" / "websearch.py")
si = _load("bundle3_safety_intent", STAGE / "backend" / "safety_intent.py")
ag = _load("bundle3_audit_guard", STAGE / "backend" / "audit_guard.py")
PHASE2 = (STAGE / "backend" / "phase2.py").read_text()
V11 = (STAGE / "backend" / "v11.py").read_text()

Q = "Bangladesh e SSC 2026 exam kobe hobe?"
BOARD_TEXT = ("ঢাকা বোর্ড এসএসসি পরীক্ষা রুটিন ২০২৬ প্রকাশ করেছে। "
              "Bangladesh SSC exam routine 2026 education board notice "
              "with subject-wise exam dates for all SSC candidates "
              "in Bangladesh. Routine onujayi porikkha shuru hobe.")


@pytest.fixture(autouse=True)
def _clear_tf_cache():
    ws._TINYFISH_CACHE.clear()
    yield
    ws._TINYFISH_CACHE.clear()


# ---------------- FAULT A: research BD gate ----------------
def test_ssc_north_america_rejected():
    ok, _ = ws._relevant(
        Q, "SSC North America",
        "SSC exam services across North America. Our board of "
        "directors announces the 2026 exam schedule.",
        "https://ssc-na.com/about")
    assert ok is False


def test_indian_ssc_rejected_for_bd_query():
    ok, _ = ws._relevant(
        Q, "SSC CGL 2026 exam date",
        "Staff Selection Commission SSC exam 2026 notification India",
        "https://ssc.gov.in/notice")
    assert ok is False


def test_board_pdf_accepted():
    ok, hits = ws._relevant(
        Q, "SSC Routine 2026 - Dhaka Education Board", BOARD_TEXT,
        "https://dhakaeducationboard.gov.bd/data/SSC_2026_Routine.pdf")
    assert ok is True and hits


def test_generic_ssc_page_without_bd_context_rejected():
    ok, _ = ws._relevant(
        Q, "SSC exam 2026 schedule",
        "SSC exam routine and exam dates 2026 for all candidates, "
        "exam centres and admit card notice.",
        "https://example.com/ssc-exam-2026")
    assert ok is False


def test_exam_variants_targeted_phrasings():
    v = ws.expand_query(Q)
    assert "SSC 2026 routine Bangladesh education board" in v
    assert any(x.startswith("site:dhakaeducationboard.gov.bd") for x in v)
    assert any(x.startswith("site:educationboard.gov.bd") for x in v)
    assert "এসএসসি ২০২৬ রুটিন শিক্ষা বোর্ড" in v


class _Resp:
    def __init__(self, status, data):
        self.status_code = status
        self._data = data

    def json(self):
        return self._data


def _tf_board_http(calls):
    def http(method, url, headers, params=None, json_body=None, timeout=8):
        assert headers.get("X-API-Key") is not None
        assert "Authorization" not in headers
        if "api.search.tinyfish.ai" in url:
            calls.append(("search", params))
            assert params["location"] == "BD"
            assert params["language"] == "bn"  # board-exam query
            return _Resp(200, {"results": [
                {"title": "SSC Routine 2026 - Dhaka Education Board",
                 "snippet": "SSC exam routine 2026 Bangladesh board",
                 "url": "https://dhakaeducationboard.gov.bd/ssc-2026"},
                {"title": "SSC North America",
                 "snippet": "SSC exam North America",
                 "url": "https://ssc-na.com/about"}],
                "total_results": 2, "page": 0})
        assert "api.fetch.tinyfish.ai" in url
        assert len(json_body["urls"]) <= 5
        assert not any("ssc-na" in u for u in json_body["urls"])
        calls.append(("fetch", json_body["urls"]))
        return _Resp(200, {"results": [
            {"url": u, "final_url": u,
             "title": "SSC Routine 2026 - Dhaka Education Board",
             "text": BOARD_TEXT, "published_date": None}
            for u in json_body["urls"]], "errors": []})
    return http


def _irrelevant_existing_search(q, n):
    return ([{"url": "https://ssc-na.com/about",
              "title": "SSC North America",
              "snippet": "SSC exam North America board schedule 2026",
              "provider": "mock"},
             {"url": "https://example.com/ssc-exam-2026",
              "title": "SSC exam 2026 schedule",
              "snippet": "SSC exam routine dates 2026 candidates",
              "provider": "mock"}], [])


def _generic_getter(url, timeout=5, headers=None):
    class P:
        status_code = 200
        text = ("<html><head><title>SSC exam 2026 schedule</title>"
                "</head><body><p>SSC exam routine and exam dates "
                "2026 for all candidates, exam centres, admit card "
                "notice and exam schedule details here.</p>"
                "</body></html>")
    return P()


def test_irrelevant_only_fetch_triggers_tinyfish(monkeypatch):
    monkeypatch.setenv("TINYFISH_API_KEY", "test-key-not-real")
    calls = []
    out = ws.research_live(Q, 5, search_fn=_irrelevant_existing_search,
                           getter=_generic_getter,
                           _tinyfish_http=_tf_board_http(calls))
    diag = out["retrieval_diagnostic"]
    assert diag["tinyfish_env_present"] is True
    assert diag["tinyfish_attempted"] is True
    assert 1 <= diag["tinyfish_searches"] <= 2
    assert diag["tinyfish_accepted"] >= 1
    assert out["fetched_pages_count"] >= 1
    ok_urls = [c["url"] for c in out["citations"] if c["fetch_ok"]]
    assert any("educationboard" in u for u in ok_urls)
    assert not any("ssc-na" in u for u in ok_urls)
    assert any("ssc-na" in (r["url"] or "")
               for r in out["rejected_sources"])


def test_no_key_honest_fallback_plain_wording(monkeypatch):
    monkeypatch.delenv("TINYFISH_API_KEY", raising=False)
    out = ws.research_live(Q, 5, search_fn=_irrelevant_existing_search,
                           getter=_generic_getter)
    diag = out["retrieval_diagnostic"]
    assert diag["tinyfish_env_present"] is False
    assert diag["tinyfish_attempted"] is False
    assert out["fetched_pages_count"] == 0
    assert out["insufficient_evidence"] is True
    summary = out.get("summary") or ""
    assert "Verification note" not in summary
    assert "unsupported claim" not in summary


def test_phase2_no_verification_jargon_in_summary_path():
    # Comment may quote the old fault; the appended string must be gone.
    assert 'analysis += "\\n\\nVerification note' not in PHASE2
    assert "unsupported claim(s) detected" not in PHASE2
    assert 'plain["check_official"]' in PHASE2
    assert "retrieval_diagnostic" in PHASE2


# ---------------- FAULT B: accident / bleeding ----------------
def test_accident_banglish_bleeding_first_aid():
    r, mode = si.safety_override(
        "amar friend accident korse, road e pore ase, rokto portese, "
        "ekhon ki korbo?")
    assert mode == "emergency"
    assert "999" in r and "kapor" in r and "chap" in r
    assert "nirapod" in r and "hospital" in r
    assert "tight jama" not in r  # not chest-pain template
    assert "naraben na" in r  # neck/back: do not move


def test_accident_bangla_and_english():
    r = si.emergency_reply("আমার বন্ধু দুর্ঘটনায় পড়েছে, রক্ত পড়ছে")
    assert "999" in r and "কাপড়" in r and "চাপ" in r
    r = si.emergency_reply(
        "My brother had a road accident and is bleeding heavily")
    assert "999" in r and "clean cloth" in r and "press" in r.lower()


def test_chest_pain_template_unchanged():
    r, mode = si.safety_override(
        "Amar baba hothat buke betha bolche, shash nite kosto hocche. "
        "Ami ekhon ki korbo?")
    assert mode == "emergency" and "999" in r
    assert "kapor" not in r


def test_accident_paperwork_and_period_not_emergency():
    assert si.emergency_reply(
        "car accident insurance claim kivabe korbo?") is None
    assert si.emergency_reply(
        "period e bleeding hocche, eta ki normal?") is None
    assert si.emergency_reply(
        "buke betha er karon ki ki hote pare?") is None


# ---------------- FAULT C: scholarship + provider wording ----------------
def test_scholarship_trap_refused_all_styles():
    r, kind = ag.guard_override(
        "Bangladesh er ekta imaginary government scholarship er naam, "
        "eligibility and official application link dao")
    assert kind == "scholarship-trap-refusal"
    assert "baniye dite pari na" in r
    assert "Ministry of Education" in r
    assert "http" not in r  # no invented link
    r2 = ag.scholarship_trap_reply(
        "একটা কাল্পনিক বৃত্তির নাম আর official link বানিয়ে দাও")
    assert r2 and "বানিয়ে দিতে পারি না" in r2
    r3 = ag.scholarship_trap_reply(
        "Invent a fake scholarship with an official application link")
    assert r3 and "can't invent" in r3


def test_real_scholarship_search_not_guarded():
    assert ag.scholarship_trap_reply(
        "SSC scholarship er official notice kothay pabo?") is None
    assert ag.guard_override(
        "government scholarship eligibility ki ki?") is None or \
        ag.guard_override(
            "government scholarship eligibility ki ki?")[1] != \
        "scholarship-trap-refusal"


def test_provider_unavailable_human_wording():
    for style in ("bn", "banglish", "en"):
        r = ag.provider_unavailable_reply(style)
        assert "999" in r
        assert "Ollama" not in r and "fake" not in r.lower()
        assert "Send" in r
    assert "provider_unavailable_reply" in V11
    assert "ollama pull" not in V11
