"""Sidebar P0 faults, 27 Dec 2026 (live user test):
1. Chat Banglish definition -> nonsense (detect_language missed bolte/bujhay)
2. Skills Bangla-English Translator -> garbled Bangla for Bangla input
3. CV Writer invented complaints/loyalty, dropped "2 years"
4. Files/Document Ask -> extractive fallback, English-only prompt
5. Analytics Documents 0 after Files createDoc (workspace file, not v126 row)
No network: provider calls are injected/monkeypatched.
"""
import re

from backend.orchestration import (detect_language, glossary_answer,
                                   cv_grounding_issues, _answer_prompt,
                                   orchestrate, OrchestrateIn, SSC_GLOSSARY)
from backend import phase2, v126

BN = re.compile(r"[\u0980-\u09FF]")


# 1. Banglish detection + glossary guard -------------------------------------
def test_live_fault_sentence_is_banglish():
    q = "Salinity bolte ki bujhay SSC level e Banglish e 3 line"
    assert detect_language(q) == "banglish"


def test_banglish_variants_and_english_not_misread():
    assert detect_language("photosynthesis mane ki sohoj kore bolo") == "banglish"
    assert detect_language("bujhiye dao eta") == "banglish"  # strong marker
    assert detect_language("ami kalke asbo, tumi thakba to") == "banglish"
    assert detect_language("Hello, what is the plan for our customers?") == "en"
    assert detect_language("Explain the water cycle in 3 lines") == "en"
    assert detect_language("আমি ভালো আছি") == "bn"
    assert detect_language("আমার plan টা বলো") == "mixed-bn-en"


def test_glossary_salinity_exactly_3_roman_lines():
    term, ans = glossary_answer(
        "Salinity bolte ki bujhay SSC level e Banglish e 3 line")
    assert term == "salinity"
    lines = ans.split("\n")
    assert len(lines) == 3
    assert not BN.search(ans)  # Roman Bangla only, no Bengali script
    assert "lobon" in ans.lower()


def test_glossary_english_and_bangla_script():
    term, ans = glossary_answer("What is photosynthesis?")
    assert term == "photosynthesis" and "glucose" in ans
    term, ans = glossary_answer("সালোকসংশ্লেষণ বলতে কী বোঝায়")
    assert term == "photosynthesis" and BN.search(ans)
    term, ans = glossary_answer("photosynthesis মানে কী")
    assert term == "photosynthesis" and BN.search(ans)


def test_glossary_refuses_complex_or_unknown():
    assert glossary_answer("osmosis ar diffusion er parthokko ki") is None
    assert glossary_answer("What is the difference between acid and alkali?") is None
    assert glossary_answer("quantum entanglement bolte ki bujhay") is None
    assert glossary_answer("salinity diye ekta golpo lekho") is None


def test_every_glossary_entry_well_formed():
    for term, (roman, en, bn) in SSC_GLOSSARY.items():
        assert len(roman) == 3, term
        assert not BN.search(" ".join(roman)), term
        assert en.strip() and BN.search(bn), term


def test_answer_prompt_banglish_accuracy_rules():
    p = _answer_prompt("Salinity bolte ki bujhay 3 line", "banglish", [])
    assert "Roman Bangla" in p and "NO Bengali script" in p
    assert "FIRST sentence" in p and "not sure" in p and "3 line" in p


def test_orchestrate_glossary_short_circuit_no_provider():
    out = orchestrate(OrchestrateIn(
        message="Salinity bolte ki bujhay SSC level e Banglish e 3 line"))
    assert out["mode"] == "glossary" and out["real_ai"] is False
    assert out["language"] == "banglish"
    assert len(out["reply"].split("\n")) == 3
    assert not BN.search(out["reply"])


# 2. Skills translator direction enforcement ---------------------------------
def test_translator_direction():
    assert phase2._translator_direction("আমি ভালো আছি") == ("bn", "en")
    assert phase2._translator_direction("ami bhalo achi") == ("bn", "en")
    assert phase2._translator_direction("I am well") == ("en", "bn")
    assert phase2._translator_direction("Translate to English: আমি ভালো") == ("bn", "en")
    assert phase2._translator_direction("Translate to Bangla: I am well") == ("en", "bn")
    assert phase2._strip_translate_instruction(
        "Translate to English: আমি ভালো আছি") == "আমি ভালো আছি"


def test_translator_bangla_input_english_only_output():
    seen = []
    def gen(prompt):
        seen.append(prompt)
        return "I am well."
    out, mode = phase2._run_bangla_translator("আমি ভালো আছি", gen)
    assert out == "I am well." and mode == "free-cloud-ai-translate-en"
    assert "Translate this Bangla text to natural English" in seen[0]
    assert "translation only" in seen[0]


def test_translator_garbled_bangla_echo_retried_then_honest():
    calls = {"n": 0}
    def gen(prompt):
        calls["n"] += 1
        return "আমি ভালো আছি"  # same-language echo = the live fault
    out, mode = phase2._run_bangla_translator("আমি ভালো আছি", gen)
    assert calls["n"] == 2  # one correction retry
    assert mode == "translation-script-check-failed"
    assert "not showing it as a translation" in out


def test_translator_retry_can_recover():
    answers = iter(["আমি ভালো আছি", "I am well."])
    out, mode = phase2._run_bangla_translator(
        "আমি ভালো আছি", lambda p: next(answers))
    assert out == "I am well." and mode == "free-cloud-ai-translate-en"


def test_translator_english_input_bangla_script_output():
    out, mode = phase2._run_bangla_translator(
        "I am well", lambda p: "আমি ভালো আছি।")
    assert BN.search(out) and mode == "free-cloud-ai-translate-bn"


def test_translator_no_provider_returns_empty_for_offline_plan():
    assert phase2._run_bangla_translator("আমি ভালো", lambda p: "") == ("", "")


def test_catalog_steps_pin_direction_and_cv_grounding():
    skills = {s["id"]: s for s in phase2.READY_SKILLS}
    assert "English output ONLY" in skills["bangla-translator"]["steps"]
    assert "2 years" in skills["cv-writer"]["steps"]
    assert "complaints" in skills["cv-writer"]["steps"]


# 3. CV grounding -------------------------------------------------------------
FAULT_INPUT = "I helped customers on WhatsApp for 2 years"
FAULT_OUTPUT = ("Handled customer complaints on WhatsApp and built strong "
                "customer loyalty through friendly support.")


def test_cv_grounding_catches_live_fault():
    issues = cv_grounding_issues(FAULT_INPUT, FAULT_OUTPUT)
    assert any("2 years" in i for i in issues)
    assert any("complaints" in i for i in issues)
    assert any("loyalty" in i for i in issues)


def test_cv_grounding_clean_output_passes():
    assert cv_grounding_issues(
        FAULT_INPUT, "2 years of WhatsApp customer support experience.") == []
    # Mentioned claims are allowed; word-number durations count.
    assert cv_grounding_issues(
        "handled complaints for two years",
        "Handled complaints for 2 years.") == []


def test_cv_post_check_retry_fixes():
    out, mode = phase2._cv_post_check(
        FAULT_INPUT, FAULT_OUTPUT,
        regenerate=lambda p: "2 years of WhatsApp customer support.")
    assert mode == "free-cloud-ai-cv-grounded"
    assert "complaints" not in out and "2 years" in out


def test_cv_post_check_unfixable_warns_honestly():
    out, mode = phase2._cv_post_check(
        FAULT_INPUT, FAULT_OUTPUT, regenerate=lambda p: FAULT_OUTPUT)
    assert mode == "free-cloud-ai-cv-check"
    assert "Check before use" in out and "loyalty" in out


def test_v126_cv_preset_grounding_instruction():
    preset = next(a for a in v126.AGENT_PRESETS if a["id"] == "cv-writer")
    assert "2 years" in preset["instruction"]
    assert "complaints" in preset["instruction"]
    assert "loyalty" in preset["instruction"]


# 4. Document ask -------------------------------------------------------------
def test_doc_ask_banglish_question_roman_bangla_prompt():
    prompt, short, shortest, lang = v126._doc_ask_prompts(
        "notes.md", "ei file e ki ache sohoj kore bolo", "x" * 5000)
    assert lang == "banglish"
    assert "Roman Bangla" in prompt
    assert len(short) < len(prompt) and len(shortest) < len(short)
    # Short prompts keep the question (not blind truncation of the head).
    assert "ki ache" in shortest


def test_doc_ask_english_and_bangla_prompts():
    assert v126._doc_ask_prompts("a.md", "What is this about?", "ctx")[3] == "en"
    p, _, _, lang = v126._doc_ask_prompts("a.md", "এই ফাইলে কী আছে?", "ctx")
    assert lang in ("bn", "mixed-bn-en") and BN.search(p)


def test_doc_ask_ai_third_pass_only_when_asked(monkeypatch):
    calls = []
    def fake_generate(prompt, timeout=60, model="auto"):
        calls.append(model)
        return "answer" if model.startswith("pollinations") else None
    monkeypatch.setattr(v126, "provider_generate", fake_generate)
    assert v126._ai("p", short_prompt="s", extra_prompt="xs") == "answer"
    assert calls == ["auto", "ovh:Meta-Llama-3_3-70B-Instruct",
                     "pollinations:openai-fast"]
    calls.clear()
    assert v126._ai("p", short_prompt="s") is None
    assert len(calls) == 2  # other v126 callers unchanged


# 5. Analytics workspace documents -------------------------------------------
def test_workspace_document_count(tmp_path):
    u1 = tmp_path / "user1"; u1.mkdir()
    (u1 / "My-Doc.md").write_text("# hi")          # Files createDoc
    (u1 / "report.pdf").write_bytes(b"%PDF")       # Files makePdf
    (u1 / "page.html").write_text("<html>")        # not a document
    sites = u1 / "sites"; sites.mkdir()
    (sites / "index.md").write_text("generated")   # subdir artefact
    u2 = tmp_path / "user2"; u2.mkdir()
    (u2 / "notes.txt").write_text("hi")
    assert v126._workspace_document_count(tmp_path) == 3
    assert v126._workspace_document_count(tmp_path / "missing") == 0
