# OWNER GUIDE — AI LIFE RESCUE (12 Dec 2026)
Status: local/invite-only, NOT publicly exposed, HTTPS NOT active.
Tests: 92/92 pytest (re-verified at handover), pip-audit clean at gate phase.
Start here: FINAL_STATUS.md → this guide → DEPLOYMENT_RUNBOOK.md (only when
you approve going public) → PRODUCTION_ACCEPTANCE.md.

## Run locally
Windows: unzip → double-click `run.bat` → http://127.0.0.1:8000
Linux/Mac: `./run.sh` → http://127.0.0.1:8000
Optional free AI: Ollama `ollama pull llama3.2:3b`, or Ember env key
(`MODEL_API_KEY` / `OPENROUTER_API_KEY`, env only — never chat/UI/DB).

## First admin setup
1. Open http://127.0.0.1:8000 on a fresh database.
2. Create the first account (username + password ≥8 chars). The first user
   automatically becomes **admin**; password is stored PBKDF2-hashed.
3. After that, public registration is DISABLED — new accounts are invite-only.
4. Emergency numbers page (BD 999 etc.) works without login, by design.
Note: the workspace DB shipped in the zip has no admin yet (first-run state).

## Additional administrators (keep at least 2)
The Settings UI invitation button creates role `user`. For an admin invite,
call the API as a logged-in admin (CSRF cookie required by the app):
`POST /api/admin/invitations` with `{"role":"admin","days":7}`
(days 1–30). Token is shown once, stored hashed, single-use, expiring.
The invitee registers on the login screen with "Register with invitation"
and pastes the token. Verify with Settings → "List users"
(`GET /api/admin/users`). Revoke an unused invite:
`DELETE /api/admin/invitations/{id}?confirm=true`.
Why 2 admins: a sole admin who loses their password cannot be reset by
anyone (see Recovery) — a second admin is the safety net.

## User invitations
Settings → "Admin: invitations & users" → Create invitation token
(role `user`). Give the token to the person privately; they register with
it before it expires. Each user sees only their own tasks/memory/files/etc.
(per-user isolation, verified in tests). Password reset: admin issues a
1-hour single-use token (`POST /api/admin/password-reset-token`
`{"username":"..."}`); the user resets via the API/login flow; all their
sessions are revoked. Change-password also revokes sessions.

## Backup management
- Auto-backup: hourly thread (`ALR_AUTO_BACKUP=1`, keep `ALR_BACKUP_KEEP=10`)
  into `ALR_BACKUP_DIR` (default `../ai-life-rescue-backups`, outside the
  app workspace, not downloadable through the Files API).
- Manual: Settings → Backup database; or `POST /api/admin/backup` (admin).
  List: `GET /api/admin/backups`. Status: `GET /api/backup/auto/status`.
- Verify any backup read-only: `python3 scripts/verify_backup.py <file.db>`
  (integrity, tables, no triggers/views, admin present, sha256 printed).
- Cron layer: `scripts/backup_now.py` (see DISASTER_RECOVERY.md).
- Off-box copy is YOUR job: copy the backup dir to another disk/cloud
  regularly. Same-disk backups do not survive disk failure. Off-box restore
  drill is still pending (see FINAL_STATUS.md risks).

## Security monitoring
- `GET /api/admin/security-status` (admin): env, cookie/proxy/CORS flags,
  user/session counts, schema version, DB integrity, recent security events.
  It honestly reports HTTPS as "unknown from app alone — verify at proxy".
- Audit logs: `GET /api/admin/audit-logs` — invites, resets, permission
  changes, MCP, backup/restore, `login_failed` / `login_rate_limited`
  (username only, never passwords).
- `scripts/monitor.py` (cron every 5 min): health live/ready, disk free %,
  newest backup age, failed logins 24h; exit 1 on alert. Thresholds via
  `ALR_MONITOR_*` env (see MONITORING.md). Alert *delivery* (email/webhook/
  Uptime Kuma) is NOT wired — your choice later.
- Logs: structured JSON to stdout/journald; never passwords, tokens, query
  strings, bodies, or conversation/crisis content.

## Health checks
- `GET /api/health/live` — process up. `GET /api/health/ready` — DB integrity.
- Local check: `curl http://127.0.0.1:8000/api/health/ready`

## Recovery procedures (summary; full text DISASTER_RECOVERY.md)
- Restore: admin `POST /api/admin/backup/restore` `{"file":"...","confirm":true}`
  — validates backup, rejects triggers/views and backups containing admin
  usernames not in the current DB (privilege-escalation guard), takes a
  pre-restore snapshot, auto-rolls-back on failure.
- Monthly drill: `POST /api/backup/drill` (temp restore, live DB untouched)
  + verify newest backup; record the result.
- Admin locked out: second admin issues a reset token. Sole-admin loss =
  restore a backup whose credentials you know, or fresh DB (data loss).
- Bad deploy: stop service, restore previous zip + pre-deploy DB backup.
- Original backups outside the app dir must never be overwritten.

## Remaining risks (owner must know)
No MFA; crisis detection is keyword-based (not diagnosis); SSRF pinning
impossible in proxy-env mode; SQLite = single instance only; external
penetration test NOT done; alert delivery unwired; off-box recovery drill
pending; HTTPS not active. Details: FINAL_STATUS.md, KNOWN_LIMITATIONS.md.
