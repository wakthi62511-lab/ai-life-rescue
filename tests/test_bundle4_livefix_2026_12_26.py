"""Bundle4 live-fix tests (2026-12-26, live ea3d98f partials).

1 Research ssc.org.na listed as source [4], diagnostic invisible.
2 Algebra -> "why?" flipped English. 3 bKash OTP 80 not 90.
4 /emergency.html 404.
Run: python3 -m pytest deploy-staging-2026-12-26-bundle4/tests -q
"""
import importlib.util
import sys
import types
from pathlib import Path

import pytest

STAGE = Path(__file__).resolve().parents[1]
B3 = STAGE.parent / "deploy-staging-2026-12-26-bundle3"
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


ws = _load("bundle4_websearch", STAGE / "backend" / "websearch.py")
si = _load("bundle4_safety_intent", STAGE / "backend" / "safety_intent.py")
ag = _load("bundle4_audit_guard", STAGE / "backend" / "audit_guard.py")
PHASE2 = (STAGE / "backend" / "phase2.py").read_text()
APP = (STAGE / "frontend" / "app.js").read_text()
V11 = (STAGE / "backend" / "v11.py").read_text()
Q = "Bangladesh e SSC 2026 exam kobe hobe?"
BOARD_TEXT = ("ঢাকা বোর্ড এসএসসি পরীক্ষা রুটিন ২০২৬ প্রকাশ করেছে। "
              "Bangladesh SSC exam routine 2026 education board notice "
              "with subject-wise exam dates for all SSC candidates "
              "in Bangladesh. Routine onujayi porikkha shuru hobe.")


@pytest.fixture(autouse=True)
def _clear():
    ws._TINYFISH_CACHE.clear(); yield; ws._TINYFISH_CACHE.clear()


# 1 research gate + accepted-only sources
def test_ssc_org_na_rejected_non_bd_cctld():
    ok, _ = ws._relevant(Q, "Home - SSC",
                         "SSC exam 2026 Bangladesh board routine",
                         "https://www.ssc.org.na/")
    assert ok is False
    assert ws._excluded_bd_exam_source("https://ssc.gov.in/x", "SSC", "")
    assert ws._excluded_bd_exam_source("https://example.pk/ssc", "SSC", "")


def test_board_host_passes_without_bangladesh_word():
    # Board PDF text may lack the word Bangladesh; host must pass gate.
    ok, hits = ws._relevant(
        Q, "SSC Routine 2026",
        "SSC exam routine 2026 subject wise dates admit card notice "
        "for all candidates routine published",
        "https://dhakaeducationboard.gov.bd/data/routine.pdf")
    assert ok is True and hits


def test_variants_board_first():
    v = ws.expand_query(Q)
    assert v[0].startswith("dhakaeducationboard.gov.bd")
    assert "মাধ্যমিক ও উচ্চ মাধ্যমিক শিক্ষা বোর্ড ঢাকা" in v[1]


class _Resp:
    def __init__(self, s, d): self.status_code, self._d = s, d
    def json(self): return self._d


def _tf_http(calls):
    def http(method, url, headers, params=None, json_body=None, timeout=8):
        if "api.search" in url:
            calls.append(("search", params["query"]))
            return _Resp(200, {"results": [
                {"title": "SSC Routine 2026 - Dhaka Education Board",
                 "snippet": "SSC exam routine 2026 Bangladesh board",
                 "url": "https://dhakaeducationboard.gov.bd/ssc-2026"},
                {"title": "Home - SSC", "snippet": "SSC Namibia",
                 "url": "https://www.ssc.org.na/"}]})
        calls.append(("fetch", list(json_body["urls"])))
        assert len(json_body["urls"]) <= 5
        assert not any(".na" in u for u in json_body["urls"])
        return _Resp(200, {"results": [
            {"url": u, "final_url": u,
             "title": "SSC Routine 2026 - Dhaka Education Board",
             "text": BOARD_TEXT, "published_date": None}
            for u in json_body["urls"]], "errors": []})
    return http


def _existing(q, n):
    return ([{"url": "https://www.ssc.org.na/", "title": "Home - SSC",
              "snippet": "SSC exam 2026 schedule", "provider": "mock"},
             {"url": "https://example.com/ssc", "title": "SSC exam 2026",
              "snippet": "SSC exam routine dates 2026", "provider": "mock"}], [])


def _getter(url, timeout=5, headers=None):
    class P:
        status_code = 200
        text = ("<html><head><title>SSC exam 2026</title></head><body>"
                "<p>SSC exam routine dates 2026 candidates admit card "
                "notice schedule details for everyone here.</p></body></html>")
    return P()


def test_sources_accepted_only_and_diagnostic_shape(monkeypatch):
    monkeypatch.setenv("TINYFISH_API_KEY", "test-key-not-real")
    calls = []
    out = ws.research_live(Q, 5, search_fn=_existing, getter=_getter,
                           _tinyfish_http=_tf_http(calls))
    assert out["sources"] == out["citations"]
    assert out["sources"] and all(c["fetch_ok"] for c in out["sources"])
    assert not any(".na" in c["url"] for c in out["sources"])
    assert [c["n"] for c in out["sources"]] == list(
        range(1, len(out["sources"]) + 1))
    assert any("educationboard" in c["url"] for c in out["sources"])
    d = out["retrieval_diagnostic"]
    for k in ("existing_fetched", "existing_rejected",
              "tinyfish_env_present", "tinyfish_attempted",
              "tinyfish_accepted", "final_fetched"):
        assert k in d
    assert d["tinyfish_env_present"] is True and d["tinyfish_attempted"]
    assert d["tinyfish_accepted"] >= 1
    # official board homepage injected into TinyFetch candidates
    fetch_urls = [u for kind, u in calls if kind == "fetch"][0]
    assert any("dhakaeducationboard.gov.bd" in u for u in fetch_urls)


def test_frontend_diagnostic_and_rejected_count_only():
    assert "retrieval_diagnostic" in APP
    assert "TinyFish env" in APP and "attempted" in APP
    assert "Bad deya source" in APP
    assert "r.title||r.url" not in APP  # rejected domains never listed
    assert "filter(c=>c.fetch_ok)" in APP
    assert "rejected_count" in PHASE2


# 2 thread follow-up
MATH_HIST = [
    {"role": "user", "content": "2x + 3 = 7 hole x er man koto?"},
    {"role": "assistant", "content": "Hishabta dhappe dhappe kori:\n"
     "2x + 3 = 7\n1. 2x = 7 - 3 = 4\n2. x = 4 / 2\nTahole x = 2"},
    {"role": "user", "content": "why?"}]


def test_why_after_banglish_algebra_stays_banglish():
    r = ag.followup_reply("why?", MATH_HIST)
    assert r and "Karon" in r and "x = 2" in r and "Check" in r
    assert "Because" not in r


def test_keno_bujhi_nai_and_english_switch():
    assert "Karon" in ag.followup_reply("keno?", MATH_HIST)
    assert "Karon" in ag.followup_reply("bujhi nai", MATH_HIST)
    assert ag.followup_reply("why? in english", MATH_HIST) is None
    assert "followup_reply" in V11


def test_followup_cv_and_safety():
    cv = [{"role": "user", "content": "amar jonno ekta CV banai dao"},
          {"role": "assistant", "content": "CV\n[Apnar naam]\nFresher"},
          {"role": "user", "content": "keno?"}]
    assert "baniye likhi na" in ag.followup_reply("keno?", cv)
    sf = [{"role": "user", "content": "bkash theke call kore OTP chaise"},
          {"role": "assistant", "content": "HIGH RISK (90/100) 16247 OTP"},
          {"role": "user", "content": "why?"}]
    r = ag.followup_reply("why?", sf)
    assert "16247" in r and "protarok" in r


# 3 scam score consistency
@pytest.mark.parametrize("prompt", [
    "bKash theke call kore OTP chaise, add money chalu kore dibe bolse",
    "bkash theke call kore otp chaise",
    "Bikash theke phone kore OTP dao bolse",
    "Someone called claiming to be bKash and asked for my OTP",
    "বিকাশ থেকে কল করে ওটিপি চাইছে, বলছে অ্যাকাউন্ট ঠিক করে দেবে",
    "nagad theke call kore PIN chaise",
])
def test_bkash_otp_call_always_90(prompt):
    r, mode = si.safety_override(prompt)
    assert mode == "scam" and "90/100" in r and "16247" in r


def test_bkash_com_official_stays_low():
    r, mode = si.safety_override("bkash.com")
    assert "official" in r.lower() and "90/100" not in r


# 4 emergency route (no main.py)
def test_emergency_route_in_phase2():
    assert '@router.get("/emergency.html")' in PHASE2
    assert '@router.get("/static/emergency.html")' in PHASE2
    assert 'ROOT / "frontend" / "emergency.html"' in PHASE2
    assert (B3 / "frontend" / "emergency.html").is_file()
    sw = (STAGE / "frontend" / "sw.js").read_text()
    assert "/static/emergency.html" in sw and "bundle4" in sw
