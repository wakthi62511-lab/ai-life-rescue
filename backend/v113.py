"""AI LIFE RESCUE v11.3 — Windows installer prep + first-run wizard.

Server side of the one-click install experience: an authenticated setup-status
endpoint the Dashboard wizard uses to detect Ollama/models and guide the user,
plus a per-user "setup complete" flag. No downloads, no shell execution, no
model pulling from the web UI — guidance only, honestly labelled.
"""
import platform, sys
from pathlib import Path

from fastapi import APIRouter

from backend.hardening import db, now, uid, audit
from backend.version import VERSION, BADGE

router = APIRouter(tags=["v11.3-installer"])
ROOT = Path(__file__).resolve().parent.parent
RECOMMENDED_MODEL = "llama3.2:3b"
RECOMMENDED_MODEL_GB = 2.0


def _setting(c, key):
    r = c.execute("SELECT value FROM settings WHERE key=?", (f"{uid()}:{key}",)).fetchone()
    return r["value"] if r else None


@router.get("/api/v113/setup-status")
def setup_status():
    from backend.ollama_client import status as ollama_status
    from backend.providers import provider_status
    o = ollama_status()
    pr = provider_status()
    models = o.get("models") or []
    c = db()
    try:
        integrity = c.execute("PRAGMA integrity_check").fetchone()[0]
        completed = _setting(c, "setup_wizard_complete") == "1"
    finally:
        c.close()
    steps = [
        {"id": "app_running", "label": "AI LIFE RESCUE is running",
         "done": True, "detail": f"Version {BADGE}."},
        {"id": "database", "label": "Your account database is ready",
         "done": integrity == "ok",
         "detail": "Your account data is ready." if integrity == "ok"
                   else f"Database check: {integrity}"},
        {"id": "ollama_running", "label": "AI model route is ready (free cloud, no key)",
         "done": bool(o.get("available")) or bool(pr.get("usable_now")),
         "detail": "Free cloud AI is connected — nothing to install." if pr.get("usable_now") else ("Ollama detected." if o.get("available") else "Free cloud models are busy/unreachable right now — retry in a minute.")},
        {"id": "model_installed", "label": "A free AI model is available",
         "done": bool(models) or bool(pr.get("usable_now")),
         "detail": ("Free cloud model: " + str(pr.get("model") or "auto")) if pr.get("usable_now") else (("Installed: " + ", ".join(models)) if models else "No model reachable right now — free cloud models retry automatically.")},
        {"id": "real_ai", "label": "Real AI answers are available",
         "done": bool(models) or bool(pr.get("usable_now")),
         "detail": "Chat will use a real model." if (models or pr.get("usable_now")) else
                   "Until a model is reachable, chat replies are honest fallback — not real AI."},
    ]
    return {
        "version": VERSION, "badge": BADGE,
        "platform": platform.system(), "python": sys.version.split()[0],
        "ollama": {"available": bool(o.get("available")), "models": models,
                   "url": o.get("url"), "error": o.get("error")},
        "recommended_model": RECOMMENDED_MODEL,
        "recommended_model_installed": RECOMMENDED_MODEL in models,
        "real_ai_available": bool(models) or bool(pr.get("usable_now")),
        "db_integrity": integrity,
        "setup_complete": completed,
        "all_steps_done": all(s["done"] for s in steps),
        "steps": steps,
        "guidance": {
            "ollama_download": "https://ollama.com/download",
            "pull_command": f"ollama pull {RECOMMENDED_MODEL}",
            "note": "The wizard never downloads or runs anything for you; "
                    "setup-and-run.bat asks before downloading a model.",
        },
    }


@router.post("/api/v113/setup-complete")
def setup_complete():
    c = db()
    c.execute("INSERT INTO settings VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
              (f"{uid()}:setup_wizard_complete", "1"))
    c.execute("INSERT INTO settings VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
              (f"{uid()}:setup_wizard_completed_at", now()))
    c.commit(); c.close()
    audit("setup_wizard_complete", BADGE)
    return {"ok": True, "setup_complete": True}


@router.post("/api/v113/setup-reset")
def setup_reset():
    c = db()
    c.execute("DELETE FROM settings WHERE key IN (?,?)",
              (f"{uid()}:setup_wizard_complete", f"{uid()}:setup_wizard_completed_at"))
    c.commit(); c.close()
    return {"ok": True, "setup_complete": False}
