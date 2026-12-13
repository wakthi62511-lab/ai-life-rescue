"""v11.9 global search: find any feature/page from the header (EN + Bangla).

Owner could not find Recovery/Safety (2026-12-13: "their is no search
option to find"). The matcher is pure JS between GLOBAL SEARCH markers;
these tests run it for real under node, plus static UI wiring checks.
Windows/browser rendering itself is NOT VERIFIED in this Linux VM.
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.main import app

ROOT = Path(__file__).resolve().parent.parent
JS = (ROOT / "frontend/app.js").read_text(encoding="utf-8")
HTML = (ROOT / "frontend/index.html").read_text(encoding="utf-8")
CSS = (ROOT / "frontend/app.css").read_text(encoding="utf-8")


def _search(*queries):
    m = re.search(r"// GLOBAL SEARCH START.*?// GLOBAL SEARCH END", JS, re.S)
    assert m, "pure search module markers missing"
    script = m.group(0) + """
const qs = JSON.parse(process.argv[1]);
console.log(JSON.stringify(qs.map(q => searchFeatures(q).map(e => e.page + "|" + e.title))));
"""
    r = subprocess.run(["node", "-e", script, json.dumps(list(queries))],
                       capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


needs_node = pytest.mark.skipif(not shutil.which("node"), reason="node required")


@needs_node
def test_hacked_and_platforms_find_recovery():
    for q in ("hacked", "gmail", "facebook hack", "whatsapp", "হ্যাক"):
        assert _search(q)[0][0].startswith("Recovery|"), q


@needs_node
def test_safety_video_emergency_keywords():
    assert _search("scam")[0][0].startswith("Safety|")
    assert _search("password")[0][0].startswith("Safety|")
    assert _search("video edit")[0][0].startswith("Studio|")
    assert _search("999")[0][0].startswith("Emergency|")
    assert _search("ভিডিও")[0][0].startswith("Studio|")


@needs_node
def test_every_page_is_findable_and_empty_shows_popular():
    pages = ["Emergency", "Recovery", "Safety", "Dashboard", "Chat",
             "Research", "Agents", "Tasks", "Skills", "Models",
             "Automation", "Browser", "Builder", "Studio", "Files",
             "Memory", "Integrations", "Settings"]
    results = _search(*[p.lower() for p in pages])
    for page, hits in zip(pages, results):
        assert any(h.startswith(page + "|") for h in hits), page
    popular = _search("")[0]
    assert len(popular) == 5 and popular[0].startswith("Recovery|")
    assert _search("zzzzqqqq")[0] == []


def test_search_box_wiring_and_shortcuts():
    assert 'id="globalSearch"' in HTML and 'id="searchResults"' in HTML
    assert "Search features" in HTML and "Ctrl+K" in HTML
    assert "initGlobalSearch()" in JS
    assert "ArrowDown" in JS and "Enter" in JS and "Escape" in JS
    assert "ctrlKey" in JS and "highlightAnchor" in JS
    assert ".globalSearch" in CSS and ".searchResults" in CSS
    assert ".searchHighlight" in CSS


def test_version_badge_v116():
    assert ">v12.5.1<" in HTML
    c = TestClient(app)
    d = c.get("/api/health").json()
    assert d["version"] == "12.5.1"
