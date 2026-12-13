# DEPLOYMENT GATE — AI LIFE RESCUE (12 Dec 2026)
## Status: PREPARED, NOT DEPLOYED. HTTPS NOT active. No public exposure.
Gate rule: nothing goes public until owner approves domain + certificate +
reverse proxy + firewall, and the acceptance checklist passes over HTTPS.

## Attack surface (reviewed)
135 routes; public only `/`, `/static/*`, health, auth status/register/login/
password-reset, emergency resources. Rest: session + CSRF + per-user isolation;
admin-only: invitations/users/MCP/permissions/backup/restore/audit/security-status.
Execution surfaces (MCP, computer allowlist, browser) permission-gated + audited.
See OWASP_CHECKLIST.md for pen-test priorities. External pen test: NOT DONE.

## Deployment files (examples, none active)
- `deploy/Caddyfile.example` — HTTPS auto-cert, SSE flush, body cap, JSON log.
- `deploy/nginx.example.conf` — TLS1.2/1.3, HSTS, SSE, forwarded headers overwritten.
- `deploy/ai-life-rescue.service.example` — systemd, loopback bind, sandboxing
  (NoNewPrivileges/ProtectSystem=strict), graceful SIGTERM shutdown.
- `deploy/logrotate.example`, `.env.example` (prod template, no secrets).
- `scripts/backup_now.py`, `scripts/verify_backup.py`, `scripts/monitor.py`.
App bind stays **127.0.0.1:8000** in every config (tested). Startup: uvicorn;
shutdown: SIGTERM + `--timeout-graceful-shutdown 20` (systemd TimeoutStopSec=30);
auto-backup/scheduler threads are daemon + WAL/FULL-sync DB, safe to stop.

## Firewall recommendations (apply at deploy time, owner approval)
- Default deny inbound; allow 443 (and 80 only for ACME/redirect) from internet.
- **Never** allow 8000 inbound — loopback only, proxy is sole ingress.
- SSH key-only, non-default port optional, fail2ban optional (free).
- Egress: app needs outbound only for research/browser/AI provider if used;
  restrict metadata IPs (169.254.169.254) at host firewall as SSRF belt-and-braces.
- Example ufw: `ufw default deny incoming; ufw allow 443/tcp; ufw allow 80/tcp; ufw allow OpenSSH; ufw enable` (verify SSH access first).

## Exact deployment requirements (in order)
1. Owner approval to go public + domain chosen/purchased by owner.
2. Server/VPS (or home server) with DNS A/AAAA → server; ports 80/443 open.
3. Install: Python 3.11+, venv, `pip install -r requirements.txt`, app in
   `/opt/ai-life-rescue`, user `alr`, dirs `/var/lib/ai-life-rescue`,
   `/var/backups/ai-life-rescue` (see systemd example header).
4. `/etc/ai-life-rescue.env` chmod 600 from `.env.example` (+ AI keys if any).
5. systemd unit enabled; verify `curl 127.0.0.1:8000/api/health/ready`.
6. Caddy (auto-HTTPS) OR nginx+certbot from examples; firewall per above.
7. First admin account created immediately; second admin recommended;
   registration is invite-only after that.
8. Backup cron + monitor cron (DISASTER_RECOVERY.md / MONITORING.md);
   off-box backup copy arranged.
9. Run acceptance checklist below over the real HTTPS URL; only then announce.

## Production acceptance checklist
Automatable items run 12 Dec 2026 (tests/test_deployment_gate.py + suite):
- [x] Registration invite-only after admin (403 unauthenticated)
- [x] Auth login/logout, generic errors, failed-login audit w/o password
- [x] User isolation + admin permissions (suite: hardening/security-verify)
- [x] Crisis detection EN + Bangla, 999 card public pre-login
- [x] File upload/download security (suite) + path containment
- [x] DB recovery + backup verify/restore drill on independent copy
- [x] Secure cookie in production env (prod smoke, earlier phase) + CSP no unsafe-inline
- [x] Mobile layout (Playwright 390px, earlier phase)
Pending real deployment (cannot pass locally, do not fake):
- [ ] HTTPS certificate valid + HTTP→HTTPS redirect on real domain
- [ ] HSTS header present over HTTPS; secure cookie flag in browser
- [ ] Firewall verified from outside (8000 unreachable, 443 only)
- [ ] External penetration test (owner-approved tester)
- [ ] Alert delivery (mail/webhook/Uptime Kuma) receiving a test alert
- [ ] Off-box backup restore on a second machine

## Remaining risks
No HTTPS yet; SSRF proxy-mode pinning impossible; crisis keyword-based;
no MFA; SQLite single-instance; studio placeholder art; email/social/MCP need
credentials; alert delivery unwired; workspace DB has no admin until first setup.
## Owner approvals needed
Domain purchase/DNS, server choice, public exposure go-live, pen test,
any paid service, alert channel. STOP here until approved.
