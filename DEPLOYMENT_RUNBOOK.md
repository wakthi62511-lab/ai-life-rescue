# DEPLOYMENT RUNBOOK — AI LIFE RESCUE (12 Dec 2026)
## DO NOT EXECUTE without explicit owner approval.
Nothing here is active: no domain, no DNS change, no HTTPS, no public
exposure. Examples live in `deploy/` and `.env.example`. App always binds
127.0.0.1:8000; only the reverse proxy faces the internet.

## 0. Prerequisites / approvals
Owner approves: domain purchase, server/VPS choice, public go-live,
alert channel, external pen test. Budget decisions are the owner's.

## 1. Domain configuration
1. Buy/choose domain (owner). 2. DNS A (and AAAA if used) → server IP.
3. Wait for propagation (`dig +short rescue.example.com`).
Use your real domain everywhere `rescue.example.com` appears in examples.

## 2. Server preparation
```bash
sudo useradd --system --home /opt/ai-life-rescue alr
sudo mkdir -p /opt/ai-life-rescue /var/lib/ai-life-rescue /var/backups/ai-life-rescue
sudo chown alr:alr /var/lib/ai-life-rescue /var/backups/ai-life-rescue
# copy/unzip app to /opt/ai-life-rescue, then:
cd /opt/ai-life-rescue && python3 -m venv .venv
.venv/bin/pip install -r requirements.txt   # pinned; re-run pip-audit after
.venv/bin/python -m pytest tests -q         # expect 92 passed
```

## 3. Production environment variables
Copy `.env.example` values into `/etc/ai-life-rescue.env`, `chmod 600`,
owner root:alr. Key values: `ALR_ENV=production`, `ALR_HOST=127.0.0.1`,
`ALR_DB=/var/lib/ai-life-rescue/ai_life_rescue.db`,
`ALR_BACKUP_DIR=/var/backups/ai-life-rescue`, `ALR_COOKIE_SECURE=1`,
`ALR_TRUST_PROXY=1` ONLY behind your own proxy that overwrites forwarded
headers, `ALR_CORS_ORIGINS=` (empty = same-origin), auto-backup + log level.
AI/SMTP keys env-only if used. Never commit secrets; never put them in the
systemd unit or repo.

## 4. App service (systemd)
```bash
sudo cp deploy/ai-life-rescue.service.example /etc/systemd/system/ai-life-rescue.service
sudo systemctl daemon-reload && sudo systemctl enable --now ai-life-rescue
curl http://127.0.0.1:8000/api/health/ready   # must be OK before proxy
```
Unit: loopback bind, sandboxing (NoNewPrivileges/ProtectSystem=strict),
graceful SIGTERM (`--timeout-graceful-shutdown 20`, TimeoutStopSec=30).

## 5. Reverse proxy + HTTPS activation (choose ONE)
Option A — Caddy (auto Let's Encrypt): install Caddy, adapt
`deploy/Caddyfile.example` with real domain, reload. Cert auto-issued/
renewed once DNS + ports 80/443 reach the server.
Option B — nginx + certbot: adapt `deploy/nginx.example.conf`, obtain cert
(`certbot --nginx -d <domain>`), confirm renewal timer.
Both examples: TLS 1.2/1.3 (nginx), HSTS (enable only after HTTPS verified),
SSE flush/no-buffering for chat streaming, 12MB body cap, forwarded headers
overwritten, proxy access logs. HTTPS is active only after you verify a
valid cert in a browser — do not claim it before.

## 6. Firewall
Default deny inbound; allow 443, 80 (ACME/redirect only), SSH (key-only).
**Never allow 8000 inbound.** Example (verify SSH access first):
`ufw default deny incoming; ufw allow 443/tcp; ufw allow 80/tcp; ufw allow OpenSSH; ufw enable`
Optional: fail2ban; block cloud metadata IP egress (169.254.169.254).

## 7. First admin creation (immediately after HTTPS works)
Open `https://<domain>` → create first account (becomes admin, password
≥8). Then create a second admin via `POST /api/admin/invitations`
`{"role":"admin"}` (see OWNER_GUIDE.md). Registration is invite-only after.

## 8. Backup + monitoring cron
Hourly `scripts/backup_now.py`, 5-min `scripts/monitor.py`, log rotation
(`deploy/logrotate.example` or journald cap) — exact lines in
DISASTER_RECOVERY.md / MONITORING.md. Arrange off-box backup copy and
alert delivery (cron MAILTO / webhook / Uptime Kuma) — owner choice.

## 9. Production acceptance testing
Run every item in PRODUCTION_ACCEPTANCE.md over the real HTTPS URL,
including external checks (cert, HSTS, secure cookie, firewall from
outside, alert test, off-box restore, pen test). Announce only after pass.

## Rollback
Stop proxy/service → restore previous zip + pre-deploy DB backup
(DISASTER_RECOVERY.md) → verify `/api/health/ready` + login + 999 page.
