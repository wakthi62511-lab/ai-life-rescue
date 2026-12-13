# Security Audit — v10.3 (2026-12-12)
Labels: [FACT] verified evidence · [ASSUMPTION] estimate · [UNKNOWN] unverified · [NOT IMPLEMENTED]

## Scope [FACT]
Backend (backend/*.py), frontend (app.js/index.html), auth/session/CSRF, uploads, SSRF fetch, agents/MCP, secrets handling, dependencies, Windows launchers. Non-destructive local tests only; no third-party testing.

## Existing controls verified [FACT]
- PBKDF2-HMAC-SHA256 600k iterations, 16-byte salt (backend/p0.py); session tokens stored SHA-256-hashed, 7-day expiry, httpOnly SameSite=Lax cookie, Secure in production/ALR_COOKIE_SECURE.
- Invite-only registration after first admin; login/register rate limits persistent in SQLite (hashed keys); CSRF double-submit on mutations; cross-origin guard; CSP/nosniff/frame-deny/referrer/permissions headers; HSTS only on HTTPS.
- SSRF-guarded safe_get (pinned IP, redirect validation, private/metadata IP block); upload type+size caps (5MB files/CSV, 10MB PDF with %PDF magic); sandboxed file paths; MCP admin+permission+confirm, shell/destructive binaries blocked; subprocess list-form only (ffmpeg, MCP), no shell=True/eval/exec/pickle found.
- Secrets env-only, masked in API, rejected in settings/memory; request logs exclude query/headers/body; no hardcoded secrets found by scan.
- pip-audit: No known vulnerabilities (2026-12-12). Full suite 260 passed.

## Fixes in v10.3 [FACT]
1. Host allowlist (127.0.0.1/localhost/::1/testserver + ALR_ALLOWED_HOSTS) — DNS-rebinding defence, 403 otherwise.
2. Global request-body cap 12MB default (ALR_MAX_BODY_MB), 413 — Content-Length based; chunked bodies rely on per-endpoint caps [limitation].
3. X-Request-Id sanitised (log/header injection via reflection blocked).
4. Security headers now also on early cross-origin/host/body rejects.
5. Constant-work login (dummy PBKDF2 for unknown users — timing username enumeration closed); password max 256 chars (register/login/reset/change).
6. Audit-log limit clamped 1–500.
Tests: tests/test_v103_security_trust.py 8 passed.

## Remaining [NOT IMPLEMENTED]/[UNKNOWN]
MFA, HTTPS/public deploy, code signing, signed auto-update, DB encryption at rest, external penetration test, Windows clean-machine install verification, license/trial enforcement, payments. Passing automated tests does NOT mean unhackable.
