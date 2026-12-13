#!/usr/bin/env python3
"""Verify an AI LIFE RESCUE SQLite backup WITHOUT modifying it (read-only).
Usage: python3 scripts/verify_backup.py <backup.db> [--json]
Checks: SQLite magic, integrity_check, required tables, no triggers/views
(code-exec on restore), admin user present, schema user_version, sha256.
Exit 0 = ok, 1 = failed. Never writes to the backup file."""
import hashlib, json, sqlite3, sys
from pathlib import Path
REQUIRED = {"users", "sessions", "tasks", "memory", "settings"}
def verify(path):
    p = Path(path); out = {"file": str(p), "ok": False, "checks": {}}
    if not p.is_file():
        out["checks"]["exists"] = False; return out
    data = p.read_bytes()
    out["size"] = len(data); out["sha256"] = hashlib.sha256(data).hexdigest()
    out["checks"]["sqlite_magic"] = data[:16] == b"SQLite format 3\x00"
    if not out["checks"]["sqlite_magic"]:
        return out
    c = sqlite3.connect(f"file:{p}?mode=ro", uri=True)
    try:
        out["checks"]["integrity"] = c.execute("PRAGMA integrity_check").fetchone()[0]
        tables = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        out["tables"] = sorted(tables)
        out["checks"]["required_tables"] = REQUIRED <= tables
        bad = c.execute("SELECT COUNT(*) FROM sqlite_master WHERE type IN ('trigger','view')").fetchone()[0]
        out["checks"]["no_triggers_views"] = bad == 0
        out["user_version"] = c.execute("PRAGMA user_version").fetchone()[0]
        out["checks"]["admin_present"] = bool(
            c.execute("SELECT COUNT(*) FROM users WHERE role='admin'").fetchone()[0]) if "users" in tables else False
        out["counts"] = {t: c.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0]
                         for t in sorted(tables & REQUIRED)}
    finally:
        c.close()
    out["ok"] = (out["checks"]["integrity"] == "ok" and out["checks"]["required_tables"]
                 and out["checks"]["no_triggers_views"] and out["checks"]["admin_present"])
    return out
if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(2)
    r = verify(sys.argv[1])
    print(json.dumps(r, indent=2) if "--json" in sys.argv else
          f"{'OK' if r['ok'] else 'FAIL'} {r['file']} checks={r['checks']} sha256={r.get('sha256','-')}")
    sys.exit(0 if r["ok"] else 1)
