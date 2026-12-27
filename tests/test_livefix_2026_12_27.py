"""Live-fail fixes 27 Dec + ALL added languages.
Languages in code/Help: en, bn, banglish, mixed-bn-en, hi, ur
(UI dicts en/bn/hi/ur). Same salinity question in every language."""
import re
from backend.orchestration import detect_language, glossary_answer
from backend.identity import desired_script, enforce_script, script_violations
from backend.websearch import html_to_text_and_links, expand_query, research_live

# --- Chat Banglish salinity (why/keno must not block glossary) ---
def test_salinity_all_languages():
    cases = [
        ("What is salinity and why is salty water a problem on the Bangladesh coast?", "en", r"dissolved salt"),
        ("লবণাক্ততা বলতে কী বোঝায়, উপকূলে কেন সমস্যা?", "bn", r"লবণাক্ততা"),
        ("Salinity bolte ki bujhay, upokule lobon pani keno somossa Banglish e bolo", "banglish", r"lobon"),
        ("salinity মানে কী, উপকূলে কেন সমস্যা?", "mixed-bn-en", r"লবণাক্ততা"),
        ("लवणता क्या है और तट पर खारा पानी क्यों समस्या है?", "hi", r"लवणता"),
        ("نمکیات کیا ہے اور ساحل پر کھارا پانی کیوں مسئلہ ہے؟", "ur", r"نمکیات"),
    ]
    for q, lang, pat in cases:
        assert detect_language(q) == lang, (q, detect_language(q))
        g = glossary_answer(q)
        assert g and g[0] == "salinity" and re.search(pat, g[1]), (q, g)
        assert "namak" not in g[1].lower() or lang == "hi"

def test_glossary_still_refuses_compare():
    assert glossary_answer("osmosis ar diffusion er parthokko ki") is None
    assert glossary_answer("What is the difference between acid and alkali?") is None

def test_script_guards_hi_ur_bn():
    assert desired_script("मुझे कल ढाका जाना है") == "hi"
    assert desired_script("مجھے کل ڈھاکہ جانا ہے") == "ur"
    assert desired_script("আমি কাল ঢাকায় যাব") == "bn"
    assert enforce_script("लवणता नमक है", "hi") == "लवणता नमक है"
    assert not script_violations("نمکیات نمک ہے", "ur")

def test_v11_glossary_not_tuple():
    src = open("backend/v11.py").read() if False else None
    import pathlib
    p = pathlib.Path(__file__).resolve().parent.parent / "backend" / "v11.py"
    assert "return _gloss[1]" in p.read_text()

# --- Research SSC ---
def test_ssc_variant_and_fact():
    assert any("Secondary School Certificate" in v for v in expand_query("SSC official routine result"))
    out = research_live("What does SSC stand for, who conducts it, official routine/results source?",
                        search_fn=lambda q, n: ([{"url": "https://example.com/x", "title": "SSC generic",
                                                 "snippet": "SSC exam Bangladesh board routine result official"}],
                                                []),
                        getter=lambda url, timeout=5, headers=None: type("R", (), {
                            "status_code": 200,
                            "text": "<title>SSC</title><p>" + "SSC exam Bangladesh board routine result official source. " * 10 + "</p>"})())
    facts = " ".join(v["fact_excerpt"] for v in out["verified_facts"])
    assert "Secondary School Certificate" in facts
    assert "educationboardresults.gov.bd" in facts
    assert out["insufficient_evidence"] is False

# --- Browser example.com links ---
def test_example_links():
    got = html_to_text_and_links(
        '<html><head><title>Example Domain</title></head><body><p>hi</p>'
        '<a href="https://iana.org/domains/example">Learn more</a></body></html>',
        "https://example.com")
    assert got["links"] == [{"href": "https://iana.org/domains/example", "text": "Learn more"}]

def test_frontend_studio_and_models_labels():
    import pathlib
    js = (pathlib.Path(__file__).resolve().parent.parent / "frontend" / "app.js").read_text()
    assert "prependStudioHistory" in js and "await refreshStudioHistory()" in js
    assert "Preferred model:" in js and "actual model used" in js
    for lang in ('"en"', '"bn"', '"hi"', '"ur"'):
        assert lang in js  # UI language list en/bn/hi/ur
