# OWASP Top 10 checklist — AI LIFE RESCUE (12 Dec 2026)
External penetration test: **NOT DONE** (needs owner approval + tester). This is
an internal self-assessment against OWASP Top 10 (2021), not a pen test.
Attack surface: 135 routes (FastAPI), SPA at `/`, static `/static/*`.
Public (no login) by design: `/`, `/static/*`, `/api/health*`,
`/api/auth/status|register|login|password-reset`, `/api/emergency/resources`.
Everything else: session + CSRF (state-changing) enforced in middleware.

| # | Category | Status | Evidence / remaining risk |
|---|---|---|---|
| A01 | Broken access control | PASS (internal) | Per-user isolation DB+files, admin-only MCP/permissions/backup/users/audit, invite-only registration, cross-user probes in tests. Pen-test: IDOR on every `{id}` route, admin boundary. |
| A02 | Cryptographic failures | PARTIAL | PBKDF2-HMAC-SHA256 600k, hashed session/invite/reset tokens, secrets env-only+masked. FAIL: no HTTPS yet (local only) — cookies secure-flag ready. |
| A03 | Injection | PASS (internal) | Parameterised SQL, XSS escaping + CSP `script-src 'self'` no unsafe-inline, sandboxed preview/downloads, MCP/computer allowlists, no shell. Pen-test: stored XSS in every field, CSV/PDF parsers. |
| A04 | Insecure design | PARTIAL | Crisis screen before model, confirmations for sensitive ops, rate limits persistent. Crisis detection is keyword-based, not diagnosis. |
| A05 | Security misconfiguration | PARTIAL | Prod docs off, generic 500, CORS same-origin, headers, loopback bind. Deploy examples not yet live; proxy header trust must be configured exactly as documented. |
| A06 | Vulnerable components | PASS | Pinned requirements, pip-audit clean 12 Dec 2026. Re-audit on every update. |
| A07 | Auth failures | PASS (internal) | Login limit 10/5min persistent, generic errors, session expiry/revoke, reset single-use 1h, failed-login audit. No MFA (roadmap). |
| A08 | Software/data integrity | PASS (internal) | Backup validation (magic/integrity/schema/no triggers-views/no new admin), rollback, upload allowlist+magic+size, path containment. |
| A09 | Logging/monitoring | PASS (internal) | Structured request logs (no query/body/secrets), audit logs, failed-login events, `scripts/monitor.py`. Alert delivery (email/webhook) not wired — owner choice. |
| A10 | SSRF | PARTIAL | Pinned-IP direct fetch, redirect re-validation, private-IP block, Playwright route guard. Proxy-env mode cannot pin (validation+proxy policy). |

## Endpoints prioritised for external pen test
1. Auth: `POST /api/auth/register|login|password-reset|change-password`, sessions revoke.
2. Admin: `/api/admin/*` (invitations, users, backup, backup/restore, security-status).
3. Execution: `POST /api/mcp/servers/{id}/tools`, `/api/computer/run`, `/api/browser/action`, `/api/permissions`.
4. SSRF surface: `/api/research/fetch`, `/api/research/deep`, `/api/rescue/fetch`, `/api/browser/extract`.
5. Files: `/api/files/upload|read|download`, `DELETE /api/files`, `/api/documents/pdf/read`, `/api/data/csv`.
6. IDOR: `/api/tasks/{id}`, `/api/memory/{key}`, `/api/projects/{id}`, `/api/skills/{id}`, emergency contacts.
7. Crisis: `/api/chat`, `/api/chat/stream`, `/api/voice/command`, `/api/solve` (bypass + non-storage).
8. Builder preview/export: `/api/builder/preview`, `/api/projects/{id}/export` (XSS sandbox).
