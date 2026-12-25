"""Bundle6 UX text/logic tests (TinyFish live-test findings). Run: python3 -m pytest tests/test_bundle6_ux_2026_12_26.py -q
Paths relative to repo root; in staging, set ALR_BUNDLE6_ROOT to staging dir."""
import os, pathlib
ROOT = pathlib.Path(os.environ.get("ALR_BUNDLE6_ROOT", "."))
def read(p): return (ROOT / p).read_text(encoding="utf-8")
APP = read("frontend/app.js"); IDX = read("frontend/index.html")
LAND = read("frontend/landing.html"); SW = read("frontend/sw.js")
PAGES = read("deploy/cloudflare-pages/site/index.html")
ALL = APP + IDX + LAND + PAGES

def test_no_pricing_confusion():
    for bad in ["Premium (planned)", "$9.99", "9.99/mo"]:
        assert bad not in ALL, bad
    assert "Payments are OFF" in LAND
    assert "Card lagbe na, auto charge hobe na" in LAND and "Card lagbe na, auto charge hobe na" in PAGES

def test_no_version_or_checking_jargon():
    assert "v12.7" not in ALL + SW
    assert "Checking AI" not in ALL
    assert "AI ready hocche" in IDX and "AI ready — Banglay likhun" in APP

def test_bangla_first_hero():
    assert "Card chara. Banglay." in PAGES and "Ek app-e shob kaj." in PAGES
    assert "Card chara. Banglay. Ek app-e shob kaj." in LAND
    assert "Your Personal AI Operating System" in PAGES  # English sub retained
    assert "Wakthi Anam Sakin, CEO" in LAND
    assert "never ask for your OTP" in PAGES or "never ask" in PAGES

def test_signup_default_equal_tabs():
    # default register unless explicit ?login=1 or forceMode login
    assert '_q.get("login")==="1"?false:true' in APP
    assert 'data-act="authTab" data-arg="register"' in APP
    assert 'data-act="authTab" data-arg="login"' in APP
    assert "authTab:mode=>showAuth(mode)" in APP
    assert "Already have an account? Login</a>" not in APP  # no small-link-only path
    assert "?signup=1" in PAGES and "?login=1" in PAGES

def test_search_bilingual_and_functional():
    assert "ফিচার খুঁজুন / Search features" in IDX
    assert "globalSearch" in APP and "searchResults" in APP  # handler retained
