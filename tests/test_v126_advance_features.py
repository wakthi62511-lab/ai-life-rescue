"""v12.6: Document Q&A, admin analytics, user API keys, reminders,
agents gallery. Provider calls mocked; nothing paid, nothing faked."""
import io
from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient

from backend.main import app
import backend.v126 as v126

c = TestClient(app)


def test_version_and_features():
    assert c.get("/api/health").json()["version"] == "12.6.0"
    assert ">v12.6.0<" in open("frontend/index.html", encoding="utf-8").read()
    d = c.get("/api/v126/features").json()
    assert d["version"] == "12.6.0" and "NOT activated" in d["payments"]
    assert "tab-open only" in d["reminders"]


def test_document_upload_ask_grounded(monkeypatch):
    monkeypatch.setattr(v126, "provider_generate",
                        lambda prompt, **kw: "The shop opens at 9 AM (from your document).")
    r = c.post("/api/v126/documents", files={
        "file": ("shop.txt", io.BytesIO(
            b"Our shop opens at 9 AM every day. Delivery is free over 500 taka."),
            "text/plain")})
    assert r.status_code == 200, r.text
    doc = r.json()
    assert doc["kind"] == "txt" and doc["chars"] > 20
    assert any(d["id"] == doc["id"]
               for d in c.get("/api/v126/documents").json()["documents"])
    a = c.post(f"/api/v126/documents/{doc['id']}/ask",
               json={"question": "When does the shop open?"}).json()
    assert a["real_ai"] is True and "9 AM" in a["answer"] and a["citations"]
    # Provider down -> honest extractive, never fake
    monkeypatch.setattr(v126, "provider_generate", lambda prompt, **kw: None)
    a = c.post(f"/api/v126/documents/{doc['id']}/ask",
               json={"question": "delivery"}).json()
    assert a["real_ai"] is False and a["mode"] == "extractive"
    assert "free over 500" in a["answer"]
    assert c.delete(f"/api/v126/documents/{doc['id']}").status_code == 200
    assert c.post(f"/api/v126/documents/{doc['id']}/ask",
                  json={"question": "x"}).status_code == 404


def test_document_rejects_bad_files():
    r = c.post("/api/v126/documents", files={
        "file": ("evil.exe", io.BytesIO(b"MZ123"), "application/octet-stream")})
    assert r.status_code == 415
    r = c.post("/api/v126/documents", files={
        "file": ("fake.pdf", io.BytesIO(b"not a pdf"), "application/pdf")})
    assert r.status_code == 422
    r = c.post("/api/v126/documents", files={
        "file": ("empty.txt", io.BytesIO(b"   "), "text/plain")})
    assert r.status_code == 422


def test_document_pdf_extract():
    from fpdf import FPDF
    pdf = FPDF(); pdf.add_page(); pdf.set_font("helvetica", size=12)
    pdf.cell(text="Invoice total is 1250 taka due Friday")
    raw = bytes(pdf.output())
    r = c.post("/api/v126/documents", files={
        "file": ("invoice.pdf", io.BytesIO(raw), "application/pdf")})
    assert r.status_code == 200, r.text
    assert "1250" in r.json()["preview"]


def test_admin_analytics_real_counts():
    # conftest testuser is first account = admin
    d = c.get("/api/v126/admin/analytics").json()
    assert d["users"]["total"] >= 1 and d["users"]["admins"] >= 1
    assert len(d["users"]["signups_14d"]) == 14
    assert "documents" in d and "api_keys_active" in d
    # Non-admin blocked
    fresh = TestClient(app); fresh.cookies.clear(); fresh.headers.pop("X-CSRF-Token", None)
    r = fresh.post("/api/auth/register",
                   json={"username": "plainuser126", "password": "plain-pass-123"})
    assert r.status_code == 200, r.text
    fresh.headers["X-CSRF-Token"] = r.json()["csrf_token"]
    assert fresh.get("/api/v126/admin/analytics").status_code == 403


def test_api_key_lifecycle_and_v1_chat(monkeypatch):
    monkeypatch.setattr(v126, "provider_generate",
                        lambda prompt, **kw: "Hello from the free chain")
    r = c.post("/api/v126/api-keys", json={"name": "test key"})
    assert r.status_code == 200, r.text
    key = r.json()["key"]
    assert key.startswith("alr_live_")
    listed = c.get("/api/v126/api-keys").json()["keys"]
    assert listed and all(key not in str(k) for k in listed)  # hash only stored
    # Public API: no session cookie, Bearer only
    pub = TestClient(app); pub.cookies.clear(); pub.headers.pop("X-CSRF-Token", None)
    assert pub.post("/api/v1/chat", json={"message": "hi"}).status_code == 401
    assert pub.post("/api/v1/chat", json={"message": "hi"},
                    headers={"Authorization": "Bearer wrong"}).status_code == 401
    ok = pub.post("/api/v1/chat", json={"message": "hi"},
                  headers={"Authorization": f"Bearer {key}"})
    assert ok.status_code == 200 and ok.json()["real_ai"] is True
    # Provider down -> honest 503, no fake reply
    monkeypatch.setattr(v126, "provider_generate", lambda prompt, **kw: None)
    down = pub.post("/api/v1/chat", json={"message": "hi"},
                    headers={"Authorization": f"Bearer {key}"})
    assert down.status_code == 503
    # Revoke -> 401
    kid = r.json()["id"]
    assert c.delete(f"/api/v126/api-keys/{kid}").status_code == 200
    assert pub.post("/api/v1/chat", json={"message": "hi"},
                    headers={"Authorization": f"Bearer {key}"}).status_code == 401


def test_api_key_rate_limit(monkeypatch):
    monkeypatch.setattr(v126, "provider_generate", lambda prompt, **kw: "ok")
    monkeypatch.setenv("ALR_APIKEY_LIMIT", "2")
    key = c.post("/api/v126/api-keys", json={"name": "rl"}).json()["key"]
    pub = TestClient(app); pub.cookies.clear(); pub.headers.pop("X-CSRF-Token", None)
    h = {"Authorization": f"Bearer {key}"}
    assert pub.post("/api/v1/chat", json={"message": "a"}, headers=h).status_code == 200
    assert pub.post("/api/v1/chat", json={"message": "a"}, headers=h).status_code == 200
    assert pub.post("/api/v1/chat", json={"message": "a"}, headers=h).status_code == 429


def test_reminders_due_and_repeat():
    past = (datetime.now(timezone.utc) - timedelta(minutes=5)).isoformat()
    r = c.post("/api/v126/reminders",
               json={"title": "Drink water", "remind_at": past, "repeat": "daily"})
    assert r.status_code == 200, r.text
    due = c.get("/api/v126/reminders/due").json()["due"]
    assert any(x["title"] == "Drink water" for x in due)
    # Daily repeat rescheduled to future -> not due again immediately
    due2 = c.get("/api/v126/reminders/due").json()["due"]
    assert not any(x["title"] == "Drink water" for x in due2)
    rid = r.json()["id"]
    assert c.delete(f"/api/v126/reminders/{rid}").status_code == 200
    assert c.post("/api/v126/reminders",
                  json={"title": "x", "remind_at": "not-a-date"}).status_code == 400


def test_agents_gallery_and_run(monkeypatch):
    agents = c.get("/api/v126/agents").json()["agents"]
    assert len(agents) >= 10
    assert all("instruction" not in a for a in agents)
    monkeypatch.setattr(v126, "provider_generate",
                        lambda prompt, **kw: "Coach reply")
    d = c.post("/api/v126/agents/business-coach/run",
               json={"message": "first customers?"}).json()
    assert d["real_ai"] is True and d["reply"] == "Coach reply"
    monkeypatch.setattr(v126, "provider_generate",
                        lambda prompt, **kw: (_ for _ in ()).throw(RuntimeError("down")))
    d = c.post("/api/v126/agents/business-coach/run",
               json={"message": "first customers?"}).json()
    assert d["real_ai"] is False and "Honest fallback" in d["reply"]
    assert c.post("/api/v126/agents/nope/run",
                  json={"message": "x"}).status_code == 404
