"""v11.5 free safety + media tools tests (all local, honest limits)."""
import base64, io, shutil, subprocess
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.main import app

ROOT = Path(__file__).resolve().parent.parent
HAS_FFMPEG = bool(shutil.which("ffmpeg"))


def _png_b64(w=320, h=240, color=(30, 120, 200)):
    from PIL import Image
    buf = io.BytesIO(); Image.new("RGB", (w, h), color).save(buf, "PNG")
    return base64.b64encode(buf.getvalue()).decode()


def _mp4_bytes(tmp_path, name="clip.mp4", seconds=2, audio=True):
    out = tmp_path / name
    cmd = ["ffmpeg", "-y", "-f", "lavfi", "-i",
           f"testsrc=size=320x240:rate=10:duration={seconds}"]
    if audio:
        cmd += ["-f", "lavfi", "-i", f"sine=frequency=440:duration={seconds}",
                "-shortest", "-c:a", "aac"]
    cmd += ["-c:v", "libx264", "-pix_fmt", "yuv420p", str(out)]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr[-500:]
    return out.read_bytes()


# ------------------------------------------------------------------ safety
def test_scam_checker_flags_phishing_and_lookalike():
    c = TestClient(app)
    d = c.post("/api/v115/safety/scam-check", json={
        "text": "URGENT! Your Facebook account will be deleted. Share your OTP "
                "and login now: http://faceb00k-verify.example.com/login"}).json()
    assert d["score"] >= 50 and "HIGH RISK" in d["verdict"]
    assert any("OTP" in s for s in d["signals"])
    assert any("Lookalike" in s or "not facebook" in s for s in d["signals"])


def test_scam_checker_official_domain_not_flagged_as_brand_spoof():
    c = TestClient(app)
    d = c.post("/api/v115/safety/scam-check",
               json={"url": "https://www.facebook.com/hacked"}).json()
    assert d["score"] < 25
    assert any("official domain" in s for s in d["signals"])


def test_password_strength_weak_vs_strong_and_never_echoed():
    c = TestClient(app)
    weak = c.post("/api/v115/safety/password-strength",
                  json={"password": "password123"}).json()
    assert weak["score"] == 0
    secret = "Xq9!mango-Tiger-42-zebra"
    strong = c.post("/api/v115/safety/password-strength",
                    json={"password": secret}).json()
    assert strong["score"] >= 3
    assert secret not in str(strong)
    assert "not stored" in strong["privacy"]


def test_digital_safety_checklist_toggle():
    c = TestClient(app)
    d = c.get("/api/v115/safety/checklist").json()
    assert d["progress"]["total"] >= 10
    item = d["items"][0]["id"]
    r = c.post("/api/v115/safety/checklist", json={"item": item, "done": True})
    assert item in r.json()["progress"]["done"]
    r = c.post("/api/v115/safety/checklist", json={"item": item, "done": False})
    assert item not in r.json()["progress"]["done"]


def test_document_expiry_crud_and_number_rejected():
    c = TestClient(app)
    r = c.post("/api/v115/safety/documents", json={
        "name": "Passport", "doc_type": "passport",
        "expiry_date": "2099-01-01", "remind_days": 90})
    assert r.status_code == 200, r.text
    did = r.json()["id"]
    docs = c.get("/api/v115/safety/documents").json()["documents"]
    mine = [d for d in docs if d["id"] == did][0]
    assert mine["status"] == "ok" and mine["days_left"] > 90
    bad = c.post("/api/v115/safety/documents", json={
        "name": "NID", "expiry_date": "2099-01-01", "nid": "1234567890"})
    assert bad.status_code == 400
    assert c.delete(f"/api/v115/safety/documents/{did}").status_code == 400
    assert c.delete(f"/api/v115/safety/documents/{did}?confirm=true").status_code == 200


def test_emergency_draft_999_never_auto_call():
    c = TestClient(app)
    d = c.post("/api/v115/safety/emergency-draft",
               json={"situation": "road accident", "location_text": "Agrabad, Chattogram"}).json()
    assert d["call"]["tel"] == "tel:999" and d["never_auto_call"] is True
    assert "Agrabad" in d["message_draft_en"]
    assert d["location_share_steps"]


def test_bangla_voice_notes_honest():
    c = TestClient(app)
    d = c.get("/api/v115/safety/voice-notes").json()
    names = " ".join(o["name"] for o in d["options"]).lower()
    assert "browser" in names and "edge-tts" in names and "piper" in names
    assert "NOT VERIFIED" in d["honest_limit"]


def test_safety_page_wired_with_tel_999():
    js = (ROOT / "frontend/app.js").read_text()
    assert '"Safety"' in js and 'href="tel:999"' in js
    assert "NEVER calls automatically" in js
    assert "/api/v115/safety/scam-check" in js


# ------------------------------------------------------------------- media
def test_image_edit_basic_ops():
    c = TestClient(app)
    r = c.post("/api/v115/media/image-edit", json={
        "image_base64": _png_b64(), "width": 160, "grayscale": True,
        "flip_horizontal": True, "text": "Hello"})
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["ok"] and d["width"] == 160 and "grayscale" in d["operations"]
    assert c.get(d["download"]).status_code == 200


@pytest.mark.skipif(not HAS_FFMPEG, reason="ffmpeg not available")
def test_video_maker_prompt_plus_picture(tmp_path):
    c = TestClient(app)
    r = c.post("/api/v115/media/video-maker", json={
        "prompt": "Bougainvillea care tip", "image_base64": _png_b64(480, 640),
        "seconds": 2, "aspect": "9:16"})
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["ok"] and "NOT AI video" in d["engine"]
    assert c.get(d["download"]).status_code == 200


@pytest.mark.skipif(not HAS_FFMPEG, reason="ffmpeg not available")
def test_video_edit_trim_resize_mute_merge_subs_audio(tmp_path):
    c = TestClient(app)
    clip = _mp4_bytes(tmp_path)
    files = {"file": ("clip.mp4", clip, "video/mp4")}

    d = c.post("/api/v115/media/video-trim", files=files,
               data={"start": "0", "end": "1"}).json()
    assert d["ok"], d
    d = c.post("/api/v115/media/video-resize", files=files,
               data={"aspect": "9:16"}).json()
    assert d["ok"], d
    d = c.post("/api/v115/media/video-audio", files=files,
               data={"mode": "mute"}).json()
    assert d["ok"], d

    srt = b"1\n00:00:00,000 --> 00:00:01,500\nHello subtitle\n"
    d = c.post("/api/v115/media/video-subtitles",
               files={"file": ("clip.mp4", clip, "video/mp4"),
                      "subtitles": ("s.srt", srt, "text/plain")}).json()
    assert d["ok"], d

    wav = tmp_path / "a.wav"
    subprocess.run(["ffmpeg", "-y", "-f", "lavfi", "-i",
                    "sine=frequency=880:duration=2", str(wav)],
                   capture_output=True, timeout=60, check=True)
    d = c.post("/api/v115/media/video-audio",
               files={"file": ("clip.mp4", clip, "video/mp4"),
                      "audio": ("a.wav", wav.read_bytes(), "audio/wav")},
               data={"mode": "replace"}).json()
    assert d["ok"], d

    clip2 = _mp4_bytes(tmp_path, "clip2.mp4")
    d = c.post("/api/v115/media/video-merge",
               files=[("files", ("a.mp4", clip, "video/mp4")),
                      ("files", ("b.mp4", clip2, "video/mp4"))]).json()
    assert d["ok"] and d["clips"] == 2, d


def test_media_status_honest_limit():
    c = TestClient(app)
    d = c.get("/api/v115/media/status").json()
    assert "NOT AI video generation" in d["honest_limit"]
    assert d["badge"] == "v12.5.0"
