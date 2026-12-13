"""v11.3 Windows installer prep: first-run wizard endpoint + script safety.

Windows .bat/.iss files cannot execute in this Linux VM; they are verified by
content assertions (confirmations, data preservation, no-admin, unsigned
honesty) and labelled NOT VERIFIED on Windows in the docs.
"""
from pathlib import Path
from fastapi.testclient import TestClient
from backend.main import app

ROOT = Path(__file__).resolve().parent.parent
c = TestClient(app)


def test_setup_status_structure_and_honesty():
    r = c.get("/api/v113/setup-status")
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["badge"] == "v12.5.1" and d["version"] == "12.5.1"
    assert d["recommended_model"] == "llama3.2:3b"
    ids = [s["id"] for s in d["steps"]]
    assert ids == ["app_running", "database", "ollama_running",
                   "model_installed", "real_ai"]
    # v12.4+: no-key Pollinations/OVH = real AI even without Ollama.
    if not d["ollama"]["models"]:
        assert d["real_ai_available"] is True
        assert d["all_steps_done"] is False
        step = {s["id"]: s for s in d["steps"]}["model_installed"]
        assert step["done"] is False and "ollama pull" in step["detail"]
    assert d["guidance"]["ollama_download"].startswith("https://ollama.com")
    assert "never downloads" in d["guidance"]["note"]


def test_setup_complete_reset_persistence():
    assert c.post("/api/v113/setup-reset", json={}).json()["setup_complete"] is False
    assert c.get("/api/v113/setup-status").json()["setup_complete"] is False
    assert c.post("/api/v113/setup-complete", json={}).json()["setup_complete"] is True
    assert c.get("/api/v113/setup-status").json()["setup_complete"] is True
    # leave clean for other tests / owner
    assert c.post("/api/v113/setup-reset", json={}).json()["setup_complete"] is False


def test_setup_status_requires_auth():
    raw = TestClient(app)
    raw.cookies.clear()
    assert raw.get("/api/v113/setup-status").status_code == 401
    assert raw.post("/api/v113/setup-complete", json={}).status_code == 401


def test_badge_and_wizard_frontend():
    html = (ROOT / "frontend/index.html").read_text()
    js = (ROOT / "frontend/app.js").read_text()
    assert ">v12.5.1<" in html
    assert "/api/v113/setup-status" in js and "setupDone" in js
    assert "First-run setup" in js


def test_launcher_scripts_one_click():
    setup = (ROOT / "setup-and-run.bat").read_text()
    run = (ROOT / "run.bat").read_text()
    for s in (setup, run):
        assert "v12.5.1" in s
        assert "127.0.0.1:8000/api/health" in s  # health-gated browser open
        assert "timeout /t 4" not in s           # no fixed-sleep guess
    assert "sys.version_info>=(3,11)" in setup   # Python version gate
    assert "ollama pull" in setup and "Download" in setup  # asks before ~2GB


def test_uninstall_script_preserves_data_by_default():
    u = (ROOT / "uninstall.bat").read_text()
    assert "Type UNINSTALL" in u                 # explicit confirmation
    assert "DELETE-DATA" in u                    # data deletion is opt-in only
    assert "NEVER deleted" in u
    # database deletion only inside the DELETE-DATA branch
    assert u.index("DELETE-DATA") < u.index('del /q "ai_life_rescue.db"')


def test_inno_script_ready_unsigned_no_admin():
    iss = (ROOT / "installer/ai-life-rescue.iss").read_text()
    assert "PrivilegesRequired=lowest" in iss    # no administrator rights
    assert "{localappdata}" in iss
    assert "UNSIGNED" in iss and "SmartScreen" in iss  # honest, not claimed signed
    assert "NOT YET COMPILED" in iss
    assert "setup-and-run.bat" in iss
    # never ship user data / venv / secrets
    assert "ai_life_rescue.db\"; DestDir" not in iss
    assert ".venv\\*" not in iss
    # uninstall data prompt defaults to keep
    assert "MB_DEFBUTTON2" in iss
    assert 'MyAppVersion "12.5.1"' in iss
