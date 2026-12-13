#!/usr/bin/env python3
"""Consistent online backup via SQLite backup API + verify. Free/local.
Usage: ALR_DB=/path/app.db ALR_BACKUP_DIR=/var/backups/alr python3 scripts/backup_now.py [--keep 14]
Writes backup-YYYYMMDD-HHMMSS.db outside the app workspace, verifies it,
prunes old backup-*.db beyond --keep. Exit 1 on any failure (alert hook)."""
import os, sqlite3, sys
from datetime import datetime
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_backup import verify
def main():
    root = Path(__file__).resolve().parent.parent
    db = Path(os.environ.get("ALR_DB", root / "ai_life_rescue.db"))
    out_dir = Path(os.environ.get("ALR_BACKUP_DIR", root.parent / "ai-life-rescue-backups"))
    keep = int(sys.argv[sys.argv.index("--keep") + 1]) if "--keep" in sys.argv else 14
    if not db.is_file():
        print(f"FAIL source DB not found: {db}"); return 1
    out_dir.mkdir(parents=True, exist_ok=True)
    dest = out_dir / f"backup-{datetime.now().strftime('%Y%m%d-%H%M%S')}.db"
    src, dst = sqlite3.connect(db), sqlite3.connect(dest)
    try: src.backup(dst)
    finally: dst.close(); src.close()
    r = verify(dest)
    print(f"{'OK' if r['ok'] else 'FAIL'} {dest} size={r.get('size')} sha256={r.get('sha256')}")
    if not r["ok"]:
        return 1
    olds = sorted(out_dir.glob("backup-*.db"), key=lambda p: p.stat().st_mtime, reverse=True)
    for old in olds[keep:]:
        old.unlink()
    return 0
if __name__ == "__main__":
    sys.exit(main())
