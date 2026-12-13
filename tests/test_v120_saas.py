"""v12.4 international SaaS layer: plans, 2-month early access (no card,
no auto-charge, capped), fair-use usage gate, admin analytics/manage.
Payments NOT activated; revenue honestly $0."""
from pathlib import Path

from fastapi.testclient import TestClient

from backend.main import app
from backend.p0 import reset_rate_limits

ROOT = Path(__file__).resolve().parent.parent


def test_version_and_public_plans():
    c = TestClient(app)
    assert c.get("/api/health").json()["version"] == "12.4.1"
    d = c.get("/api/v120/plans").json()  # public, no login
    assert d["badge"] == "v12.4.1"
    assert set(d["plans"]) == {"free", "early_access", "premium", "pro"}
    assert d["plans"]["premium"]["price_usd_month"] == 9.99
    ea = d["early_access"]
    assert ea["days"] == 60 and ea["card_required"] is False
    assert ea["auto_charge"] is False and ea["cap"] >= 0
    assert "NOT ACTIVATED" in d["payment_status"]


def test_my_subscription_early_access_and_usage_gate():
    c = TestClient(app)
    d = c.get("/api/v120/me/subscription").json()
    assert d["subscription"]["plan"] in ("early_access", "free", "premium", "pro")
    if d["subscription"]["plan"] == "early_access":
        assert d["subscription"]["expires"]
    assert d["usage"]["day_limit"] > 0
    r = c.post("/api/v120/me/usage", json={"kind": "ai_request", "units": 1})
    assert r.status_code == 200 and r.json()["recorded"] == 1
    assert c.post("/api/v120/me/usage",
                  json={"units": 0}).status_code == 400


def test_admin_overview_and_manage():
    reset_rate_limits()  # full-suite API budget must not 429 admin probes
    c = TestClient(app)
    d = c.get("/api/v120/admin/overview").json()
    assert d["revenue_usd"] == 0 and "NOT activated" in d["revenue_note"]
    assert d["users_total"] >= 1 and "by_plan" in d
    users = c.get("/api/v120/admin/users").json()["users"]
    assert users and "plan" in users[0]
    me = users[0]["id"]
    r = c.post("/api/v120/admin/users/manage",
               json={"user_id": me, "extend_days": 30})
    assert r.status_code == 200
    assert r.json()["subscription"]["plan"] == "early_access"
    assert c.post("/api/v120/admin/users/manage",
                  json={"user_id": "nope"}).status_code == 404
    assert c.post("/api/v120/admin/users/manage",
                  json={"user_id": me, "plan": "bogus"}).status_code == 400
    r = c.post("/api/v120/admin/config", json={"early_access_cap": 100})
    assert r.json()["early_access_cap"] == 100


def test_landing_and_legal_pages():
    c = TestClient(app)
    html = c.get("/landing").text
    assert "AI LIFE RESCUE" in html and "2 months" in html
    assert "no card" in html.lower() and "Honest limits" in html
    assert "Privacy" in c.get("/static/privacy.html").text
    assert "never auto-charges" in c.get("/static/terms.html").text
    assert (ROOT / "AI_LIFE_RESCUE_INTERNATIONAL_SAAS_REPORT.md").exists()
