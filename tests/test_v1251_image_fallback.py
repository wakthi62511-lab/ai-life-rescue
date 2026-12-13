"""v12.5.1 AI image fallback chain: OVH SDXL -> Pollinations turbo/sana.
All mocked; live verification (2026-12-13 VM): OVH SDXL anonymous 200
b64 PNG, Pollinations turbo/sana 200 JPEG, Pollinations flux 503 and
default 402 anonymous, HF router 401, AI Horde submit timed out."""
import base64

import pytest
from fastapi import HTTPException

from backend import v125

PNG = b"\x89PNG\r\n\x1a\n" + b"x" * 5000
JPG = b"\xff\xd8\xff" + b"x" * 5000


class Resp:
    def __init__(self, status=200, content=b"", ctype="image/jpeg", json=None):
        self.status_code = status
        self.ok = status < 400
        self.content = content
        self.headers = {"content-type": ctype}
        self._json = json or {}

    def json(self):
        return self._json


def test_ovh_primary_success(monkeypatch):
    monkeypatch.setattr(v125.requests, "post", lambda *a, **k: Resp(
        json={"data": [{"b64_json": base64.b64encode(PNG).decode()}]}))
    content, ctype, engine = v125._fetch_ai_image("a red apple", 1024, 1024, "auto")
    assert content == PNG and ctype == "image/png" and "SDXL" in engine


def test_ovh_429_falls_to_pollinations_turbo(monkeypatch):
    monkeypatch.setattr(v125.requests, "post",
                        lambda *a, **k: Resp(status=429))
    monkeypatch.setattr(v125.requests, "get",
                        lambda *a, **k: Resp(content=JPG))
    content, ctype, engine = v125._fetch_ai_image("a red apple", 1024, 1024, "flux")
    assert content == JPG and "turbo" in engine


def test_turbo_first_then_ovh(monkeypatch):
    monkeypatch.setattr(v125.requests, "get",
                        lambda *a, **k: Resp(status=402, content=b"limit"))
    monkeypatch.setattr(v125.requests, "post", lambda *a, **k: Resp(
        json={"data": [{"b64_json": base64.b64encode(PNG).decode()}]}))
    content, ctype, engine = v125._fetch_ai_image("a red apple", 512, 512, "turbo")
    assert "SDXL" in engine


def test_all_providers_down_honest_502(monkeypatch):
    monkeypatch.setattr(v125.requests, "post",
                        lambda *a, **k: Resp(status=429))
    monkeypatch.setattr(v125.requests, "get",
                        lambda *a, **k: Resp(status=503, content=b"busy"))
    with pytest.raises(HTTPException) as e:
        v125._fetch_ai_image("a red apple", 1024, 1024, "auto")
    assert e.value.status_code == 502
    assert "OVH SDXL 429" in e.value.detail
    assert "local art" in e.value.detail


def test_non_image_payload_rejected(monkeypatch):
    monkeypatch.setattr(v125.requests, "post", lambda *a, **k: Resp(
        json={"data": [{"b64_json": base64.b64encode(b"not an image" * 500).decode()}]}))
    monkeypatch.setattr(v125.requests, "get",
                        lambda *a, **k: Resp(content=JPG))
    content, ctype, engine = v125._fetch_ai_image("a red apple", 1024, 1024, "auto")
    assert "Pollinations" in engine


def test_status_lists_chain():
    st = v125.image_ai_status()
    ids = [p["id"] for p in st["providers"]]
    assert ids == ["ovh-sdxl", "pollinations-turbo", "pollinations-sana"]
    assert "auto" in st["models"] and "rate-limited" in st["note"]
