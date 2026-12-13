#!/usr/bin/env python3
"""Free local health monitor for AI LIFE RESCUE. No secrets/content read.
Checks: /api/health/live + /ready, DB integrity (read-only), disk free %,
newest backup age, failed logins last 24h (audit 'login_failed' count only).
Usage: python3 scripts/monitor.py [--url http://127.0.0.1:8000] [--json]
Env: ALR_DB, ALR_BACKUP_DIR, ALR_MONITOR_MAX_BACKUP_AGE_H (default 26),
     ALR_MONITOR_MIN_DISK_FREE_PCT (default 10), ALR_MONITOR_MAX_FAILED_LOGINS_24H (default 50)
Exit 0 all ok, 1 any alert. Cron example in MONITORING.md."""
import json, os, shutil, sqlite3, sys, time, urllib.request
from pathlib import Path
def check(url="http://127.0.0.1:8000"):
    root = Path(__file__).resolve().parent.parent
    db = Path(os.environ.get("ALR_DB", root / "ai_life_rescue.db"))
    bdir = Path(os.environ.get("ALR_BACKUP_DIR", root.parent / "ai-life-rescue-backups"))
    out, alerts = {}, []
    for name, path in [("live", "/api/health/live"), ("ready", "/api/health/ready")]:
        try:
            with urllib.request.urlopen(url + path, timeout=5) as r:
                out[name] = json.loads(r.read()); 
                if r.status != 200: alerts.append(f"{name} HTTP {r.status}")
        except Exception as e:
            out[name] = {"error": str(e)[:120]}; alerts.append(f"{name} unreachable")
    if db.is_file():
        c = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
        out["db_integrity"] = c.execute("PRAGMA integrity_check").fetchone()[0]
        if out["db_integrity"] != "ok": alerts.append("db integrity")
        try:
            out["failed_logins_24h"] = c.execute(
                "SELECT COUNT(*) FROM logs WHERE event='login_failed' "
                "AND created >= datetime('now','-1 day')").fetchone()[0]
        except sqlite3.Error:
            out["failed_logins_24h"] = None
        c.close()
        if (out["failed_logins_24h"] or 0) > int(os.environ.get("ALR_MONITOR_MAX_FAILED_LOGINS_24H", "50")):
            alerts.append("failed logins spike")
    else:
        alerts.append("db missing")
    total, _, free = shutil.disk_usage(db.parent if db.parent.exists() else root)
    out["disk_free_pct"] = round(free / total * 100, 1)
    if out["disk_free_pct"] < float(os.environ.get("ALR_MONITOR_MIN_DISK_FREE_PCT", "10")):
        alerts.append("disk low")
    backups = sorted(bdir.glob("*.db"), key=lambda p: p.stat().st_mtime, reverse=True) if bdir.is_dir() else []
    out["newest_backup"] = backups[0].name if backups else None
    out["backup_age_h"] = round((time.time() - backups[0].stat().st_mtime) / 3600, 2) if backups else None
    if out["backup_age_h"] is None or out["backup_age_h"] > float(os.environ.get("ALR_MONITOR_MAX_BACKUP_AGE_H", "26")):
        alerts.append("backup stale/missing")
    out["alerts"] = alerts; out["ok"] = not alerts
    return out
if __name__ == "__main__":
    url = sys.argv[sys.argv.index("--url") + 1] if "--url" in sys.argv else "http://127.0.0.1:8000"
    r = check(url)
    print(json.dumps(r, indent=2) if "--json" in sys.argv else
          ("OK " if r["ok"] else "ALERT " + ",".join(r["alerts"]) + " ") + json.dumps(r))
    sys.exit(0 if r["ok"] else 1)
