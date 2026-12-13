# PRODUCTION READINESS (12 Dec 2026)
## Verdict: READY for controlled deployment behind HTTPS reverse proxy (owner approval + domain/cert needed). NOT exposed publicly; HTTPS is NOT active yet.
PASS: invite-only auth, per-user isolation, persistent DB rate limits, CSRF, CSP no unsafe-inline, SSRF pinned-IP+redirect guard, crisis screen EN/BN/romanised before model (not stored), secure backup/restore+rollback, WAL/FULL sync/indexes/schema v3, health live/ready, structured logs (no query/body/secrets), CORS same-origin default, prod docs disabled, secure cookies in production, admin security-status, 92/92 tests (deployment gate/handover), pip-audit clean, Playwright mobile UI.
PARTIAL: SSRF proxy-mode pinning impossible; crisis keyword-based not diagnosis; scheduler reminder-only; studio placeholder art; email/social/MCP need credentials/servers.
FAIL/NOT DONE: HTTPS cert/domain/reverse-proxy live setup (examples in deploy/, .env.example), external pen test, alert delivery, multi-instance scaling (SQLite single instance).
Deploy steps (approval first): set ALR_ENV=production, ALR_COOKIE_SECURE=1, ALR_TRUST_PROXY=1 only behind own proxy, app on 127.0.0.1:8000, Caddy/nginx example, verify HSTS+secure cookie+999 page, backup drill.

Deployment gate prep 12 Dec 2026: see DEPLOYMENT_GATE.md (92/92 tests). Prepared only — HTTPS not active, not exposed, pen test not done.
