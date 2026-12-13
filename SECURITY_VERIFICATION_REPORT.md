# SECURITY.md Verification Report — 2026-12-12
Method: read SECURITY.md claim-by-claim, located code, probed with tests/live server/headless browser, fixed verified gaps, added regressions (tests/test_security_verify.py, 7 tests). Baseline 71/71 → final **78/78 pytest passed**, pip-audit clean, JS syntax OK, live smoke + Playwright UI check OK. Backups: original `ai-life-rescue-backup-20261211-202132.zip` integrity verified (testzip OK, 143 entries, untouched); new independent backup in `~/workspace/ai-life-rescue-backups-outside/pre-verify-*.zip`.

| # | Requirement | Status | Evidence |
|---|---|---|---|
|1|Invite-only registration, first=admin|PASS|p0.register + BEGIN IMMEDIATE atomicity (fixed race); test_registration_invite_only|
|2|PBKDF2 600k, httpOnly cookie, 7d, CSRF, rate limits|PASS|p0.py, main middleware; test_p0|
|3|Password reset/change revokes sessions|PASS|hardening (atomic single-use fixed); test_password_reset_and_sessions|
|4|Per-user isolation|PASS (after fixes)|Probed tasks/memory/files/contacts/projects/social/preview/download cross-user; fixed subtasks query, checkpoints NULL leak, social publish ownership, scheduler/integrations/security/performance admin-only, SMTP identity masking|
|5|Admin-only MCP/permissions/backup/audit|PASS|require_admin on list/create/delete/tools; non-admin 403 tests. MCP command is arbitrary **by design for admin** + permission + confirm + no shell|
|6|SSRF validation + redirects|PASS direct / PARTIAL proxy|validate per hop; **DNS pinning implemented** (resolve once, connect validated IP, TLS SNI/cert hostname) closing rebinding TOCTOU; proxy-env mode cannot pin (proxy resolves) — documented. Playwright route guard added for redirects/subresources (was FAIL)|
|7|XSS / CSP|PASS (was PARTIAL)|Stored-XSS via unescaped `'` in inline onclick found; SPA split to app.js/app.css, data-act allowlist delegation, esc() quotes, CSP `script-src 'self'; style-src 'self'` **no unsafe-inline**; preview + download sandbox/attachment (download HTML was inline = FAIL, fixed)|
|8|Path containment, upload limits|PASS|resolved is_relative_to; chunk-capped reads (CSV/PDF/upload), file-write 5MB cap added|
|9|Backup outside workspace, restore validation|PASS (after fixes)|Triggers/views in backup now rejected (restore-time code exec), header-only magic read, WAL-safe install/rollback, escalation guard test|
|10|Crisis EN/BN before model|PASS (after fixes)|Bypass variants added: punctuation, zero-width, spaced letters, romanised Bangla, more BN phrases; crisis not stored; BD 999 etc; keyword-only = not diagnosis (documented limit)|
|11|Secrets env-only masked|PASS (after fixes)|_masked no longer reveals first/last chars; integrations/security endpoints admin-only|
|12|Bangla memory/PDF/UI/voice|PASS|existing tests; Bangla download filename RFC5987 fixed|
|13|Scheduler/streaming/logging/concurrency|PASS/PARTIAL|WAL+busy_timeout; SSE stream test; scheduler reminder-only honest label; start/stop now admin-only|
|14|HTTPS / public hosting|FAIL (by design)|No HTTPS — local 127.0.0.1 only, documented everywhere|

## Issues fixed this audit
1. CSP unsafe-inline + stored XSS (frontend/index.html→app.js/app.css, backend/main.py) — test_csp_no_unsafe_inline_and_external_assets
2. DNS rebinding TOCTOU (backend/hardening.py pinned fetch) — test_ssrf_pinned_and_redirect_guard_present + existing SSRF tests
3. Playwright redirect/subresource SSRF (backend/phase2.py _guard_page)
4. Crisis bypass variants (backend/hardening.py) — test_crisis_bypass_variants
5. Non-admin global controls + info leak (phase2/phase3 scheduler, integrations, security, performance, email status) — test_non_admin_global_controls_blocked
6. Cross-user: subtasks, checkpoints, social publish (main/phase2) — test_cross_user_probe_more_endpoints
7. Download HTML inline XSS (phase2) — test_download_html_sandboxed_attachment
8. Backup trigger code-exec + WAL restore (hardening) — test_backup_with_trigger_rejected
9. Registration/invite + reset races (p0/hardening BEGIN IMMEDIATE, atomic used-flag)
10. Upload read-before-size-check DoS (main/phase2/phase3 chunk caps); file-write cap
11. Emergency page replaced by login on contacts 401 (frontend/app.js) — verified headless: 999 + Kaan Pete Roi visible pre-login

## Remaining limitations
Proxy-mode SSRF pinning impossible (proxy resolves); crisis detection keyword-based (misses novel phrasing, false positives possible); no HTTPS; rate limits in-memory; MCP admin can run local commands by design; studio placeholder art; scheduler reminders not arbitrary execution.
