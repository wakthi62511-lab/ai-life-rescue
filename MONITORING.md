# Monitoring & logging — AI LIFE RESCUE (12 Dec 2026)
## Logs
App logs to stdout (structured JSON request lines: request_id/method/path/
status/ms; error logger with path only). **Never logged:** passwords, tokens,
secrets, query strings, headers, bodies, conversation/crisis content.
Under systemd they land in journald — set `SystemMaxUse=500M` in
`/etc/systemd/journald.conf`. File-log alternative: `deploy/logrotate.example`
(daily, 14 rotations, compress). Proxy logs: see Caddy/nginx examples.
Audit events in DB `logs` table (admin view): invites, resets, permission
changes, MCP register/delete/tools, backup/restore, `login_failed`,
`login_rate_limited` (username only, never password — added 12 Dec 2026).
## Health checks (free, local)
`scripts/monitor.py` — checks `/api/health/live` + `/ready` (DB integrity),
disk free %, newest backup age, failed logins 24h. Exit 1 on alert.
Threshold env: `ALR_MONITOR_MAX_BACKUP_AGE_H=26`,
`ALR_MONITOR_MIN_DISK_FREE_PCT=10`, `ALR_MONITOR_MAX_FAILED_LOGINS_24H=50`.
Cron example (every 5 min, mail on failure if local mail configured):
`*/5 * * * * cd /opt/ai-life-rescue && .venv/bin/python scripts/monitor.py --json >> /var/log/ai-life-rescue/monitor.log 2>&1`
## Alerts
Not wired to any external service (no credentials, zero-cost rule). Owner
options later: cron `MAILTO=`, a webhook, or Uptime Kuma (free, self-hosted)
watching `/api/health/live`. Backup failure = `backup_now.py` exit 1 +
monitor "backup stale/missing" alert.
## What to watch
Failed-login spikes (credential stuffing), 429s, backup age, disk %, DB
integrity, service restarts (`systemctl status ai-life-rescue`), cert expiry
(Caddy auto-renews; nginx/certbot needs renewal timer check).
