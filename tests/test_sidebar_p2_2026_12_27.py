"""P2 UI fixes 2026-12-27 — static checks (no server/browser needed)."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
JS = (ROOT / "frontend/app.js").read_text()
CSS = (ROOT / "frontend/app.css").read_text()
V117 = (ROOT / "backend/v117.py").read_text()


def test_tasks_and_cv_preview_render_markdown_not_raw():
    # Tasks output/description go through mdSafe, not <pre>esc(...)
    assert "mdSafe(t.output)" in JS and "mdSafe(t.description)" in JS
    assert "<pre>${esc(t.output)}</pre>" not in JS
    # CV (and invoice/meeting) preview via preOut renders mdSafe
    assert 'class="mdOut preOut">${mdSafe(text)}' in JS
    assert "<pre>${esc(text)}</pre>" not in JS
    # other raw AI previews found in the sweep
    for raw in ("<pre>${esc(d.reply)}</pre>", "<pre>${esc(d.answer)}</pre>",
                "<pre>${esc(r.answer||r.note)}</pre>"):
        assert raw not in JS, raw


def test_greeting_night_hours_asia_dhaka():
    assert 'timeZone:"Asia/Dhaka"' in JS and "Intl.DateTimeFormat" in JS
    assert '(h<5||h>=21)?"Good night"' in JS
    assert 'h<12?"Good morning"' in JS  # morning only from 05:00 Dhaka
    assert '"Good night":"শুভ রাত্রি"' in JS


def test_models_cards_wrap_and_status_honest():
    assert "providerGrid" in JS and "providerCard" in JS
    assert ".providerGrid{" in CSS and "minmax(min(260px,100%),1fr)" in CSS
    assert ".providerCard{min-width:0;overflow-wrap:anywhere" in CSS
    assert "table td,table th{overflow-wrap:anywhere" in CSS
    # WORKING/reachable is not sold as a quality guarantee
    assert "not a quality guarantee" in JS


def test_help_language_claim_best_effort():
    assert "English, Bangla or Banglish all work" not in V117
    assert "best-effort only: quality varies by free model" in V117
    assert "Chat in Bangla/Banglish is best-effort" in V117


def test_research_rejected_sources_collapsed_capped_counted():
    assert "<details class=rejectedSources>" in JS
    assert "Rejected sources (${d.rejected_sources.length})" in JS
    assert "d.rejected_sources.slice(0,5)" in JS
    assert "more not shown" in JS
    assert "<h3>Rejected sources</h3>" not in JS
    assert ".rejectedSources{" in CSS
