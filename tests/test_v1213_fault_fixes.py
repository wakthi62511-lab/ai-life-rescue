"""Fault fixes from real-user test 2026-12-16 ~19:02 Dhaka (15 PASS,
5 PARTIAL): emergency delete feedback, Builder preview iframe + 13-skill
count, Browser/Research CSS leak + empty links, elapsed feedback on slow
runs, Automation raw markdown/JSON. Local only — no deploy, no payments."""
import json
import re
import shutil
import subprocess
from pathlib import Path

from fastapi.testclient import TestClient

from backend.main import app
from backend.websearch import html_to_text_and_links

c = TestClient(app)
ROOT = Path(__file__).resolve().parent.parent
JS = (ROOT / "frontend" / "app.js").read_text()
CSS = (ROOT / "frontend" / "app.css").read_text()

EXAMPLE_HTML = """<!doctype html><html><head><title>Example Domain</title>
<style>body{background:#eee;width:60vw}h1{font-size:1.5em}</style>
<script>var secret="JSLEAK";</script></head>
<body><div><h1>Example Domain</h1>
<p>This domain is for use in illustrative examples.</p>
<p><a href="https://www.iana.org/domains/example">More information...</a>
<a href="/relative/path">Relative</a>
<a href='https://www.iana.org/domains/example'>Duplicate</a>
<a href="javascript:alert(1)">Bad</a><a href="#frag">Fragment</a></p>
</div></body></html>"""


# 1. Emergency delete: works, truthful 404, visible feedback wiring
def test_emergency_delete_works_and_reports_truthfully():
    r = c.post("/api/emergency/contacts", json={
        "name": "Delete Me", "phone": "+8801700000001", "relation": "test"})
    assert r.status_code == 200, r.text
    cid = r.json()["id"]
    # no confirm -> still refused, contact remains
    assert c.delete(f"/api/emergency/contacts/{cid}").status_code == 400
    assert any(x["id"] == cid for x in
               c.get("/api/emergency/contacts").json()["contacts"])
    # unknown id -> honest 404, not a fake ok
    assert c.delete("/api/emergency/contacts/nope123?confirm=true"
                    ).status_code == 404
    d = c.delete(f"/api/emergency/contacts/{cid}?confirm=true")
    assert d.status_code == 200 and d.json() == {"ok": True, "deleted": 1}
    assert all(x["id"] != cid for x in
               c.get("/api/emergency/contacts").json()["contacts"])
    # second delete of same id is a visible error, not silent success
    assert c.delete(f"/api/emergency/contacts/{cid}?confirm=true"
                    ).status_code == 404


def test_emergency_delete_frontend_feedback():
    assert 'toast("✅ Contact deleted")' in JS or "Contact deleted" in JS
    assert "Delete failed: " in JS  # error is shown, never swallowed
    assert 'encodeURIComponent(id)+"?confirm=true"' in JS
    assert "Contact saved" in JS


# 2. Builder preview iframe + 13 ready skills everywhere
def test_builder_preview_frameable_same_origin_only():
    r = c.post("/api/builder/website", json={
        "name": "Frame Test Co", "blocks": [
            {"type": "hero", "heading": "Hello", "text": "World"}]})
    assert r.status_code == 200, r.text
    prev = c.get(r.json()["preview"])
    assert prev.status_code == 200 and "Hello" in prev.text
    assert prev.headers["x-frame-options"] == "SAMEORIGIN"
    assert "frame-ancestors 'self'" in prev.headers["content-security-policy"]
    assert "sandbox" in prev.headers["content-security-policy"]
    # every other response stays unframeable
    other = c.get("/api/health")
    assert other.headers["x-frame-options"] == "DENY"
    assert "frame-ancestors 'none'" in other.headers["content-security-policy"]
    assert 'title="Preview of' in JS and "Open preview" in JS


def test_ready_skills_count_consistent_13():
    cat = c.get("/api/v128/skills/catalog").json()
    assert len(cat["skills"]) == 13
    assert "Hindi-Urdu Translator" in {s["name"] for s in cat["skills"]}
    r = c.post("/api/v128/skills/install", json={"skill_id": "all"}).json()
    assert r["total_ready"] == 13 and r["installed_total"] == 13
    assert len(r["added"]) + len(r["already_had"]) == 13
    feats = c.get("/api/v128/features").json()["features"]
    assert any("(13)" in f for f in feats), feats
    assert not any("(12)" in f for f in feats)
    # UI reports have/total (e.g. 12 newly added + 1 already had = 13/13),
    # never just the newly-added number against the 13 copy
    assert "skillsReport" in JS and "in your library" in JS
    assert "Skills added: ${d.skills" not in JS
    assert "13 ready skills" in JS and "Hindi-Urdu translator" in JS


# 3. Browser + Research fetch: no CSS/JS leak, links extracted
def test_html_extraction_strips_style_script_and_extracts_links():
    got = html_to_text_and_links(EXAMPLE_HTML, base_url="https://example.com/")
    assert got["title"] == "Example Domain"
    assert "Example Domain" in got["text"]
    for leak in ("background:#eee", "font-size", "JSLEAK", "60vw"):
        assert leak not in got["text"], leak
    hrefs = [l["href"] for l in got["links"]]
    assert "https://www.iana.org/domains/example" in hrefs
    assert "https://example.com/relative/path" in hrefs  # resolved
    assert hrefs.count("https://www.iana.org/domains/example") == 1  # dedupe
    assert not any(h.startswith(("javascript:", "#")) for h in hrefs)
    assert got["links"][0]["text"] == "More information..."


def test_research_fetch_endpoint_clean(monkeypatch):
    import backend.main as main

    class Resp:
        status_code = 200
        text = EXAMPLE_HTML

    monkeypatch.setattr(main, "safe_get", lambda *a, **k: Resp())
    d = c.get("/api/research/fetch",
              params={"url": "https://example.com/"}).json()
    assert "background:#eee" not in d["text"] and "JSLEAK" not in d["text"]
    assert d["title"] == "Example Domain"
    assert d["links"][0]["href"] == "https://www.iana.org/domains/example"


def test_browser_extract_endpoint_clean(monkeypatch):
    import backend.phase2 as phase2

    class Resp:
        status_code = 200
        text = EXAMPLE_HTML

    monkeypatch.setattr(phase2, "safe_get", lambda *a, **k: Resp())
    monkeypatch.setattr(phase2, "playwright_available", lambda: False)
    d = c.post("/api/browser/extract",
               json={"url": "https://example.com/"}).json()
    assert "background:#eee" not in d["text"] and "JSLEAK" not in d["text"]
    assert [l["href"] for l in d["links"]] == [
        "https://www.iana.org/domains/example",
        "https://example.com/relative/path"]
    # frontend renders clickable links + honest error, not a raw dump
    assert "linksHTML(d.links)" in JS
    assert "Could not open this page" in JS
    assert "No links found on this page." in JS


# 4. Latency feedback: honest elapsed timer on slow runs
def test_elapsed_feedback_wired_on_slow_runs():
    assert "function busy(el,label,hint)" in JS
    assert "s elapsed" in JS and "setInterval(draw,1000)" in JS
    assert "Still working — free AI can be slow" in JS
    for label in ("Running skill…", "Running task…",
                  "Deep research running…", "Running automation template…",
                  "Creating + planning task…", "Fetching page…",
                  "Opening page…"):
        assert label in JS, label
    # no fake percentage progress
    assert "busyLine" in CSS


# 5. Automation output readable, escaped (no XSS, no raw ** / JSON)
def test_automation_output_not_raw():
    assert 'mdSafe(d.output)' in JS  # template markdown rendered
    assert "<pre>${esc(d.output)}</pre>" not in JS
    for raw in ('$("cout").textContent=JSON.stringify',
                '$("bout").textContent=JSON.stringify',
                '$("wfout").textContent=JSON.stringify',
                '"Workflows (listing only — nothing executed):\\n"+JSON.stringify'):
        assert raw not in JS, raw
    assert "readableHTML(d)" in JS and ".readDl" in CSS and ".mdOut" in CSS


def test_readable_helpers_escape_xss_in_node():
    node = shutil.which("node")
    assert node, "node required"
    esc = re.search(r"const esc=.*?;\n", JS).group(0)
    core = JS.split("/*READABLE-CORE-START*/")[1].split(
        "/*READABLE-CORE-END*/")[0]
    script = esc + core + """
const out = {
  html: readableHTML({status:"<script>alert(1)</script>", ran:2, ok:true,
                      items:["<b>x</b>"]}),
  skills: skillsReport({added:Array(12), already_had:["Hindi-Urdu Translator"],
                        total_ready:13, installed_total:13}),
  links: linksHTML([{href:"javascript:alert(1)",text:"bad"},
                    {href:"https://example.com/",text:"<i>Ex</i>"}]),
  none: linksHTML([]),
};
console.log(JSON.stringify(out));
"""
    r = subprocess.run([node, "-e", script], capture_output=True, text=True,
                       timeout=30)
    assert r.returncode == 0, r.stderr
    out = json.loads(r.stdout)
    assert "<script>" not in out["html"] and "&lt;script&gt;" in out["html"]
    assert "<b>x</b>" not in out["html"]
    assert "13/13" in out["skills"] and "12 newly added" in out["skills"]
    assert "javascript:" not in out["links"]
    assert "&lt;i&gt;Ex&lt;/i&gt;" in out["links"]
    assert "No links found" in out["none"]


def test_voice_feature_preserved():
    for marker in ("voicePanel", "voiceChat,voiceStop", "VOICE-CORE-START"):
        assert marker in JS, marker
    assert ".voicePanel" in CSS
