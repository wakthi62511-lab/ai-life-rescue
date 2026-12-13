"""v11.9: Cloudflare Quick Tunnel host allowed safely.

Owner hit {"detail":"Host not allowed"} opening the free public link
https://<label>.trycloudflare.com. Exactly one subdomain label under
trycloudflare.com is allowed; suffix tricks and other hosts stay blocked,
and auth still applies on the tunnel host.
"""
import os
from pathlib import Path

from fastapi.testclient import TestClient

from backend.main import app, host_allowed

ROOT = Path(__file__).resolve().parent.parent
HTML = (ROOT / "frontend/index.html").read_text(encoding="utf-8")
TUNNEL = "meals-penetration-outdoors-marc.trycloudflare.com"


def test_version_badge_v119():
    c = TestClient(app)
    assert c.get("/api/health").json()["version"] == "12.4.1"
    assert ">v12.4.1<" in HTML


def test_trycloudflare_host_allowed():
    assert host_allowed(TUNNEL)
    assert host_allowed("abc123.trycloudflare.com")
    assert host_allowed("ABC.trycloudflare.com.")
    c = TestClient(app)
    r = c.get("/api/health", headers={"host": TUNNEL})
    assert r.status_code == 200 and r.json()["version"] == "12.4.1"
    assert c.get("/", headers={"host": TUNNEL}).status_code == 200


def test_suffix_tricks_still_blocked():
    for bad in ["eviltrycloudflare.com", "trycloudflare.com",
                "x.trycloudflare.com.evil.com", "a.b.trycloudflare.com",
                "-bad.trycloudflare.com", "bad-.trycloudflare.com",
                "bad_host.trycloudflare.com", "evil.example.com", ""]:
        assert not host_allowed(bad), bad
    c = TestClient(app)
    for bad in ["eviltrycloudflare.com", "x.trycloudflare.com.evil.com"]:
        r = c.get("/api/health", headers={"host": bad})
        assert r.status_code == 403 and r.json()["detail"] == "Host not allowed"


def test_auth_still_required_on_tunnel_host():
    c = TestClient(app)
    c.cookies.clear()  # conftest injects a session; test truly anonymous
    r = c.get("/api/tasks", headers={"host": TUNNEL})
    assert r.status_code == 401  # public link != public data


def test_env_wildcard_one_label_only(monkeypatch):
    monkeypatch.setenv("ALR_ALLOWED_HOSTS", "*.example.com, myhost.local")
    assert host_allowed("demo.example.com")
    assert host_allowed("myhost.local")
    assert not host_allowed("a.b.example.com")
    assert not host_allowed("example.com")
    assert not host_allowed("badexample.com")
