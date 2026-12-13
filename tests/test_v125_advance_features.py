"""v12.5 advance features: OAuth (env-gated), SMTP notifications,
Pollinations AI image, stronger free models, PWA/TWA readiness.
All external calls mocked; nothing paid, nothing faked."""
import json, os
import pytest
from fastapi.testclient import TestClient

from backend.main import app
import backend.v125 as v125

c = TestClient(app)


def test_version_and_badge():
    assert c.get("/api/health").json()["version"] == "12.6.1"
    assert ">v12.6.1<" in open("frontend/index.html", encoding="utf-8").read()


def test_oauth_not_configured_honest(monkeypatch):
    for k in ("GOOGLE_CLIENT_ID", "GOOGLE_CLIENT_SECRET",
              "FACEBOOK_CLIENT_ID", "FACEBOOK_CLIENT_SECRET"):
        monkeypatch.delenv(k, raising=False)
    d = c.get("/api/auth/oauth/status").json()
    assert d["providers"]["google"]["configured"] is False
    assert d["providers"]["facebook"]["configured"] is False
    assert "console.cloud.google.com" in d["providers"]["google"]["setup"]
    assert c.get("/api/auth/oauth/google/start",
                 follow_redirects=False).status_code == 503
    assert c.get("/api/auth/oauth/nope/start",
                 follow_redirects=False).status_code == 404


def test_oauth_start_redirects_with_state(monkeypatch):
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "gid")
    monkeypatch.setenv("GOOGLE_CLIENT_SECRET", "gsecret")
    r = c.get("/api/auth/oauth/google/start", follow_redirects=False)
    assert r.status_code == 302
    loc = r.headers["location"]
    assert loc.startswith("https://accounts.google.com/o/oauth2/v2/auth?")
    assert "state=" in loc and "gsecret" not in loc


def test_oauth_callback_creates_and_links(monkeypatch):
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "gid")
    monkeypatch.setenv("GOOGLE_CLIENT_SECRET", "gsecret")
    monkeypatch.setattr(v125, "_exchange_code",
                        lambda p, code, req: ("sub-123", "oauthuser@example.com",
                                              True, "OAuth User"))
    r = c.get("/api/auth/oauth/google/start", follow_redirects=False)
    state = r.headers["location"].split("state=")[1].split("&")[0]
    fresh = TestClient(app)
    fresh.cookies.clear()
    r = fresh.get(f"/api/auth/oauth/google/callback?code=x&state={state}",
                  follow_redirects=False)
    assert r.status_code == 302 and "oauth=" in r.headers["location"]
    st = fresh.get("/api/auth/status").json()
    assert st["authenticated"] and st["user"]["email"] == "oauthuser@example.com"
    linked = fresh.get("/api/auth/oauth/accounts").json()["linked"]
    assert linked and linked[0]["provider"] == "google"
    # Bad state rejected
    assert fresh.get("/api/auth/oauth/google/callback?code=x&state=bad",
                     follow_redirects=False).status_code == 400


def test_oauth_links_existing_email_account():
    # testuser (conftest) has no email; register one with email, then link.
    uid1, created1 = v125.link_or_create_user(
        "facebook", "fb-1", "linkme@example.com", True, "Link Me")
    uid2, created2 = v125.link_or_create_user(
        "google", "g-1", "linkme@example.com", True, "Link Me")
    assert created1 and not created2 and uid1 == uid2
    # Same subject again -> same user, no duplicate
    uid3, created3 = v125.link_or_create_user(
        "facebook", "fb-1", "linkme@example.com", True, "Link Me")
    assert uid3 == uid1 and not created3


def test_email_disabled_honest_and_feedback_saved(monkeypatch):
    for k in ("SMTP_HOST", "SMTP_USER", "SMTP_PASSWORD", "SMTP_FROM",
              "ALR_FEEDBACK_EMAIL"):
        monkeypatch.delenv(k, raising=False)
    assert v125.smtp_configured() is False
    ok, detail = v125.send_email("a@b.com", "s", "b")
    assert ok is False and "not configured" in detail
    d = c.get("/api/v125/email/status").json()
    assert d["configured"] is False and "SMTP_HOST" in d["setup"]
    r = c.post("/api/v125/feedback", json={"message": "Add Bangla voice please"})
    assert r.status_code == 200 and r.json()["email_notification"] is False
    # Admin test endpoint reports not configured (conftest user is admin)
    r = c.post("/api/v125/email/test", json={})
    assert r.json()["ok"] is False


def test_email_send_mocked_smtp(monkeypatch):
    monkeypatch.setenv("SMTP_HOST", "smtp.example.com")
    monkeypatch.setenv("SMTP_USER", "u@example.com")
    monkeypatch.setenv("SMTP_PASSWORD", "app-password")
    monkeypatch.setenv("SMTP_FROM", "u@example.com")
    sent = {}

    class FakeSMTP:
        def __init__(self, host, port, timeout=0): sent["host"] = host
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def starttls(self): sent["tls"] = True
        def login(self, u, p): sent["login"] = u
        def send_message(self, msg): sent["to"] = msg["To"]

    monkeypatch.setattr(v125.smtplib, "SMTP", FakeSMTP)
    ok, detail = v125.send_email("dest@example.com", "Hi", "Body")
    assert ok and sent["to"] == "dest@example.com" and sent["tls"]


def test_ai_image_mocked_and_limits(monkeypatch):
    monkeypatch.setattr(v125, "_fetch_ai_image",
                        lambda prompt, w, h, m: (b"\xff\xd8\xff" + b"x" * 5000,
                                                 "image/jpeg",
                                                 "OVHcloud SDXL AI image (free, no key)"))
    r = c.post("/api/studio/image-ai",
               json={"prompt": "a calm spa poster", "model": "flux"})
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["ok"] and "SDXL" in d["engine"] and d["download"]
    assert c.post("/api/studio/image-ai",
                  json={"prompt": "x", "model": "flux"}).status_code == 400
    assert c.post("/api/studio/image-ai",
                  json={"prompt": "valid prompt", "model": "paid"}).status_code == 400
    st = c.get("/api/studio/image-ai/status").json()
    assert st["available"] and "rate-limited" in st["note"]


def test_ai_image_kill_switch(monkeypatch):
    monkeypatch.setenv("ALR_IMAGE_AI", "0")
    assert c.post("/api/studio/image-ai",
                  json={"prompt": "valid prompt"}).status_code == 503


def test_stronger_free_models_listed():
    from backend.providers import CATALOG
    by_id = {x["id"]: x for x in CATALOG}
    assert "openai-large" in by_id["pollinations"]["models"]
    assert by_id["pollinations"]["models"][0] == "openai-fast"  # verified default
    assert "gpt-oss-120b" in by_id["ovh"]["models"]
    assert "Meta-Llama-3_3-70B-Instruct" in by_id["ovh"]["models"]


def test_pwa_manifest_sw_and_twa(monkeypatch):
    r = c.get("/manifest.webmanifest")
    assert r.status_code == 200
    m = r.json()
    assert m["display"] == "standalone" and len(m["shortcuts"]) >= 3
    assert m["screenshots"] and m["icons"]
    assert c.get("/sw.js").status_code == 200
    html = open("frontend/index.html", encoding="utf-8").read()
    assert 'rel="manifest"' in html
    js = open("frontend/app.js", encoding="utf-8").read()
    assert "serviceWorker" in js and "voiceChat" in js and "makeAiImage" in js
    assert "loadOAuthButtons" in js
    monkeypatch.delenv("ALR_ANDROID_PACKAGE", raising=False)
    monkeypatch.delenv("ALR_ANDROID_SHA256", raising=False)
    assert c.get("/.well-known/assetlinks.json").status_code == 404
    monkeypatch.setenv("ALR_ANDROID_PACKAGE", "app.ailiferescue.twa")
    monkeypatch.setenv("ALR_ANDROID_SHA256", "AA:BB")
    d = c.get("/.well-known/assetlinks.json").json()
    assert d[0]["target"]["package_name"] == "app.ailiferescue.twa"


def test_features_status_no_payments():
    d = c.get("/api/v125/features").json()
    assert d["version"] == "12.6.1" and "NOT activated" in d["payments"]
