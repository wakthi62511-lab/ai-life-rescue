"""v11.5 Account Recovery Assistant tests.

Safety contract: official links only, never accepts/stores passwords or
codes, checklist progress per user, no hacking/bypass content.
"""
from pathlib import Path
from urllib.parse import urlparse

from fastapi.testclient import TestClient

from backend.main import app
from backend.v115 import PLATFORMS, OFFICIAL_DOMAINS, NEVER_SHARE

ROOT = Path(__file__).resolve().parent.parent
EXPECTED = {"gmail", "facebook", "whatsapp", "instagram", "youtube"}


def test_platforms_listed_with_safety_promise():
    c = TestClient(app)
    r = c.get("/api/v115/recovery/platforms")
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["badge"] == "v12.4.1" and d["version"] == "12.4.1"
    assert {p["id"] for p in d["platforms"]} == EXPECTED
    assert "never asks for your password" in d["promise"]
    assert any("scam" in x.lower() for x in d["never_share"])
    assert d["scam_red_flags"]


def test_each_guide_has_steps_checklist_and_official_links_only():
    c = TestClient(app)
    for pid in EXPECTED:
        r = c.get(f"/api/v115/recovery/{pid}")
        assert r.status_code == 200, (pid, r.text)
        g = r.json()
        assert len(g["before"]) >= 3 and len(g["steps"]) >= 5 and len(g["after"]) >= 3
        assert len(g["checklist"]) >= 5
        assert g["official_links"]
        for link in g["official_links"]:
            u = urlparse(link["url"])
            assert u.scheme == "https", link
            assert u.hostname in OFFICIAL_DOMAINS, link
        assert "Only the platform" in g["honest_limit"]


def test_no_hacking_or_bypass_instructions():
    blob = (str(PLATFORMS) + str(NEVER_SHARE)).lower()
    for banned in ("brute force", "phishing kit", "keylogger", "bypass two",
                   "hack back", "password cracker", "session hijack"):
        # 'hack back' appears only inside the anti-scam warning
        if banned == "hack back":
            assert "promises to 'hack back'" in blob
        else:
            assert banned not in blob, banned


def test_checklist_toggle_persists_and_resets():
    c = TestClient(app)
    c.post("/api/v115/recovery/gmail/reset", json={})
    item = PLATFORMS["gmail"]["checklist"][0]["id"]
    r = c.post("/api/v115/recovery/gmail/checklist", json={"item": item, "done": True})
    assert r.status_code == 200, r.text
    assert r.json()["progress"]["completed"] == 1
    g = c.get("/api/v115/recovery/gmail").json()
    assert item in g["progress"]["done"]
    r = c.post("/api/v115/recovery/gmail/checklist", json={"item": item, "done": False})
    assert r.json()["progress"]["completed"] == 0
    c.post("/api/v115/recovery/gmail/checklist", json={"item": item, "done": True})
    r = c.post("/api/v115/recovery/gmail/reset", json={})
    assert r.json()["progress"]["completed"] == 0


def test_passwords_and_codes_are_rejected_never_stored():
    c = TestClient(app)
    item = PLATFORMS["facebook"]["checklist"][0]["id"]
    for field in ("password", "otp", "pin", "recovery_code", "verification_code"):
        r = c.post("/api/v115/recovery/facebook/checklist",
                   json={"item": item, "done": True, field: "123456"})
        assert r.status_code == 400, (field, r.text)
        assert "Never send passwords or codes" in r.json()["detail"]


def test_invalid_platform_and_item_rejected():
    c = TestClient(app)
    assert c.get("/api/v115/recovery/tiktok").status_code == 404
    assert c.post("/api/v115/recovery/gmail/checklist",
                  json={"item": "nope", "done": True}).status_code == 400
    item = PLATFORMS["gmail"]["checklist"][0]["id"]
    assert c.post("/api/v115/recovery/gmail/checklist",
                  json={"item": item, "done": "yes"}).status_code == 400


def test_recovery_requires_login():
    c = TestClient(app)
    c.cookies.clear()
    c.headers.pop("X-CSRF-Token", None)
    assert c.get("/api/v115/recovery/platforms").status_code == 401


def test_frontend_recovery_page_wired_and_version_badge():
    js = (ROOT / "frontend/app.js").read_text()
    assert '"Recovery"' in js and "/api/v115/recovery/platforms" in js
    assert "recOpen" in js and "recToggle" in js
    # No password/code input in the recovery UI
    start = js.index('page=="Recovery"')
    end = js.index('page=="Safety"')
    assert 'type="password"' not in js[start:end]
    assert ">v12.4.1<" in (ROOT / "frontend/index.html").read_text()
    c = TestClient(app)
    assert c.get("/api/health").json()["version"] == "12.4.1"
