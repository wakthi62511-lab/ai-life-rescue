"""v11.9 final free-tools batch: habit/prayer/weather/currency/QR/PDF/
image/notes/todo/Pomodoro/BMI/age/unit/TTS. All free/local; prayer is
an offline approximation, weather/currency never fake live data.
Windows/browser rendering NOT VERIFIED in this Linux VM.
"""
import base64
import io
import json
import shutil
import subprocess
from datetime import date, timedelta
from pathlib import Path

from fastapi.testclient import TestClient

from backend.main import app

ROOT = Path(__file__).resolve().parent.parent
JS = (ROOT / "frontend/app.js").read_text(encoding="utf-8")
HTML = (ROOT / "frontend/index.html").read_text(encoding="utf-8")


def test_version_badge_v118():
    c = TestClient(app)
    assert c.get("/api/health").json()["version"] == "12.5.1"
    assert ">v12.5.1<" in HTML
    d = c.get("/api/v118/tools").json()
    assert d["badge"] == "v12.5.1" and len(d["tools"]) == 14
    assert "verify with your local mosque" in d["note"]


def test_habit_tracker_streak():
    c = TestClient(app)
    hid = c.post("/api/v118/habits",
                 json={"name": "Read", "target_per_day": 1}).json()["id"]
    today = date.today()
    for i in (2, 1, 0):
        day = (today - timedelta(days=i)).isoformat()
        assert c.post(f"/api/v118/habits/{hid}/log",
                      json={"count": 1, "log_date": day}).status_code == 200
    mine = [h for h in c.get("/api/v118/habits").json()["habits"]
            if h["id"] == hid][0]
    assert mine["today_count"] == 1 and mine["streak_days"] == 3
    assert len(mine["last_7_days"]) == 7
    assert c.post("/api/v118/habits", json={"name": " "}).status_code == 400
    assert c.delete(f"/api/v118/habits/{hid}").status_code == 400
    assert c.delete(f"/api/v118/habits/{hid}?confirm=true").status_code == 200


def test_notes_and_todos_crud():
    c = TestClient(app)
    nid = c.post("/api/v118/notes",
                 json={"title": "Idea", "body": "Sell chatbot"}).json()["id"]
    assert any(n["id"] == nid for n in c.get("/api/v118/notes").json()["notes"])
    assert c.post("/api/v118/notes", json={}).status_code == 400
    assert c.delete(f"/api/v118/notes/{nid}?confirm=true").status_code == 200

    tid = c.post("/api/v118/todos",
                 json={"title": "Send demo",
                       "due_date": date.today().isoformat()}).json()["id"]
    assert c.post(f"/api/v118/todos/{tid}/toggle", json={}).json()["done"] == 1
    assert c.post(f"/api/v118/todos/{tid}/toggle", json={}).json()["done"] == 0
    assert c.post("/api/v118/todos",
                  json={"title": "x", "due_date": "13-12-2026"}).status_code == 400
    assert c.delete(f"/api/v118/todos/{tid}?confirm=true").status_code == 200


def test_prayer_offline_approx_chattogram():
    c = TestClient(app)
    d = c.post("/api/v118/prayer", json={"on_date": "2026-12-13"}).json()
    t = d["times"]
    assert t["Fajr"] < t["Sunrise"] < t["Dhuhr"] < t["Asr"] < t["Maghrib"] < t["Isha"]
    assert t["Maghrib"].startswith("17:") and t["Fajr"].startswith("05:")
    assert "approximation" in d["note"] and "verify locally" in d["note"]
    hanafi = c.post("/api/v118/prayer",
                    json={"on_date": "2026-12-13", "asr_factor": 2}).json()
    assert hanafi["times"]["Asr"] > t["Asr"]
    assert c.post("/api/v118/prayer",
                  json={"latitude": 999}).status_code == 400


def test_weather_note_no_fake_forecast():
    c = TestClient(app)
    d = c.get("/api/v118/weather", params={"city": "Dhaka"}).json()
    assert d["forecast"] is None and "does not fake" in d["note"]
    assert any("bmd.gov.bd" in link["url"] for link in d["links"])


def test_currency_manual_rate_only():
    c = TestClient(app)
    d = c.post("/api/v118/currency", json={
        "amount": 100, "from_currency": "usd", "to_currency": "bdt",
        "rate": 122.5}).json()
    assert d["result"] == 12250.0 and "not a live market rate" in d["note"]
    assert c.post("/api/v118/currency",
                  json={"amount": 1, "rate": 0}).status_code == 400


def test_bmi_age_unit_math():
    c = TestClient(app)
    d = c.post("/api/v118/bmi",
               json={"weight_kg": 70, "height_cm": 175}).json()
    assert d["bmi"] == 22.9 and d["category"] == "normal"
    assert "not medical advice" in d["note"]
    a = c.post("/api/v118/age", json={
        "birth_date": "2003-08-04", "on_date": "2026-12-13"}).json()
    assert a["years"] == 23 and a["months"] == 4 and a["days"] == 9
    assert c.post("/api/v118/age",
                  json={"birth_date": "2999-01-01"}).status_code == 400
    u = c.post("/api/v118/unit", json={
        "value": 1, "from_unit": "km", "to_unit": "mile"}).json()
    assert abs(u["result"] - 0.621371) < 1e-6
    t = c.post("/api/v118/unit", json={
        "value": 100, "from_unit": "c", "to_unit": "f"}).json()
    assert t["result"] == 212
    assert c.post("/api/v118/unit", json={
        "value": 1, "from_unit": "km", "to_unit": "kg"}).status_code == 400


def test_qr_maker_png_and_limits():
    c = TestClient(app)
    d = c.post("/api/v118/qr",
               json={"text": "https://example.com"}).json()
    assert d["image"].startswith("data:image/png;base64,")
    raw = base64.b64decode(d["image"].split(",", 1)[1])
    assert raw.startswith(b"\x89PNG")
    from PIL import Image
    img = Image.open(io.BytesIO(raw))
    assert img.width == img.height > 100
    assert "Scan it with your phone to verify" in d["note"]
    assert c.post("/api/v118/qr", json={"text": " "}).status_code == 400
    assert c.post("/api/v118/qr",
                  json={"text": "x" * 300}).status_code == 400
    # Bangla text encodes as UTF-8 bytes
    assert c.post("/api/v118/qr",
                  json={"text": "আসসালামু আলাইকুম"}).status_code == 200


def _pdf(pages):
    from pypdf import PdfWriter
    w = PdfWriter()
    for _ in range(pages):
        w.add_blank_page(width=200, height=200)
    buf = io.BytesIO()
    w.write(buf)
    return buf.getvalue()


def test_pdf_merge_and_split():
    c = TestClient(app)
    r = c.post("/api/v118/pdf/merge", files=[
        ("files", ("a.pdf", _pdf(2), "application/pdf")),
        ("files", ("b.pdf", _pdf(3), "application/pdf"))])
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["pages"] == 5
    from pypdf import PdfReader
    merged = PdfReader(io.BytesIO(base64.b64decode(d["data_base64"])))
    assert len(merged.pages) == 5

    r = c.post("/api/v118/pdf/split",
               files={"file": ("a.pdf", _pdf(5), "application/pdf")},
               data={"pages": "2-3,5"})
    d = r.json()
    assert d["picked"] == [2, 3, 5] and d["pages"] == 3
    assert c.post("/api/v118/pdf/split",
                  files={"file": ("a.pdf", b"not pdf", "application/pdf")},
                  data={"pages": "1"}).status_code == 400
    assert c.post("/api/v118/pdf/merge", files=[
        ("files", ("a.pdf", _pdf(1), "application/pdf"))]).status_code == 400


def test_image_compress():
    c = TestClient(app)
    from PIL import Image
    img = Image.new("RGB", (2000, 1000), (200, 30, 30))
    buf = io.BytesIO()
    img.save(buf, "PNG")
    r = c.post("/api/v118/image/compress",
               files={"file": ("big.png", buf.getvalue(), "image/png")},
               data={"quality": "60", "max_width": "800"})
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["width"] == 800 and d["filename"] == "compressed.jpg"
    out = Image.open(io.BytesIO(base64.b64decode(d["data_base64"])))
    assert out.format == "JPEG" and out.width == 800
    assert c.post("/api/v118/image/compress",
                  files={"file": ("x.png", b"junk", "image/png")},
                  data={}).status_code == 400


def test_frontend_tools_search_pomodoro_tts():
    for needle in ["Habit tracker", "Prayer time", "Weather",
                   "Currency converter", "QR maker", "PDF merge",
                   "Image compress", "Notes", "To-do list",
                   "Pomodoro timer", "BMI", "age calculator",
                   "Unit converter", "Text to speech",
                   "pomoStart", "ttsSpeak", "speechSynthesis",
                   "/api/v118/habits", "/api/v118/prayer",
                   "/api/v118/qr", "/api/v118/pdf/merge",
                   "/api/v118/image/compress"]:
        assert needle in JS, needle
    node = shutil.which("node")
    if node:
        start = JS.index("const SEARCH_INDEX=")
        end = JS.index("// GLOBAL SEARCH END")
        script = JS[start:end] + """
const out={habit:searchFeatures("habit")[0].anchor,
 prayer:searchFeatures("namaz")[0].anchor,
 qr:searchFeatures("qr")[0].anchor,
 pdf:searchFeatures("pdf merge")[0].anchor,
 pomo:searchFeatures("pomodoro")[0].anchor,
 tts:searchFeatures("speech")[0].anchor,
 bn:searchFeatures("নামাজ")[0].anchor};
console.log(JSON.stringify(out));"""
        r = subprocess.run([node, "-e", script], capture_output=True,
                           text=True, timeout=30)
        assert r.returncode == 0, r.stderr
        out = json.loads(r.stdout)
        assert out["habit"] == "Habit tracker"
        assert out["prayer"] == "Prayer time" and out["bn"] == "Prayer time"
        assert out["qr"] == "QR maker" and out["pdf"] == "PDF merge"
        assert out["pomo"] == "Pomodoro" and out["tts"] == "Text to speech"
