# Disaster recovery — AI LIFE RESCUE (12 Dec 2026)
## Backups (three layers, all free/local)
1. In-app auto-backup: hourly thread (`ALR_AUTO_BACKUP=1`, keep `ALR_BACKUP_KEEP=10`)
   to `ALR_BACKUP_DIR` (default `../ai-life-rescue-backups`, outside workspace).
2. Cron/systemd-timer: `scripts/backup_now.py` (SQLite online backup + verify
   + prune, exit 1 on failure). Example cron: `15 * * * * cd /opt/ai-life-rescue && ALR_DB=/var/lib/ai-life-rescue/ai_life_rescue.db ALR_BACKUP_DIR=/var/backups/ai-life-rescue .venv/bin/python scripts/backup_now.py`
3. Off-box copy (owner action): copy `ALR_BACKUP_DIR` to another disk/cloud
   regularly — a backup on the same disk does not survive disk failure.
## Verify any backup (read-only, never modifies it)
`python3 scripts/verify_backup.py /var/backups/ai-life-rescue/backup-XXXX.db`
Checks SQLite magic, integrity, required tables, no triggers/views, admin
present; prints sha256. Verified 12 Dec 2026 on an independent copy + drill DB.
Note: the current workspace DB has no admin yet (first-run state), so verify
correctly reports `admin_present: False` for it until first account is created.
## Restore (admin, in-app preferred)
Settings → Backup → restore with `confirm` (validates backup, rejects
triggers/views and new-admin escalation, takes pre-restore snapshot, rolls
back automatically on failure). Manual fallback: stop app, verify backup,
copy current DB aside, replace `ALR_DB` file with verified backup, remove
`-wal`/`-shm` sidecars, start app, check `/api/health/ready` + login + 999 page.
## Rollback
Pre-restore snapshot is kept in `ALR_BACKUP_DIR`; restore it the same way.
Code rollback: previous `ai-life-rescue.zip` / backup zips outside workspace
(original `ai-life-rescue-backup-20261211-202132.zip` must never be overwritten).
## Disaster scenarios
- DB corrupt: restore newest verified backup; lose at most backup interval.
- Disk/host loss: reinstall from zip + restore off-box backup (needs off-box copy).
- Admin locked out: another admin issues reset token; sole-admin loss = restore
  a backup where credentials are known, or fresh DB (data loss) — keep 2 admins.
- Bad deploy: stop service, restore previous zip + pre-deploy DB backup.
## Drill cadence
Monthly: `POST /api/backup/drill` (temp restore, live DB untouched) +
`scripts/verify_backup.py` on newest backup; record result.
