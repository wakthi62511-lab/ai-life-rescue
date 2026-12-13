# Issue Report — Master Security Fix (12 Dec 2026)
Backup: ~/workspace/ai-life-rescue-backup-20261211-202132.zip (outside app workspace_files)
## Critical
1. Public registration open after admin (p0.register) — anyone local-network could create account.
2. No per-user isolation: tasks/memory/chat/research/schedules/skills/contacts/projects/social/mcp/sites/apps/generations/voice/swarm/files shared.
3. Backup restore (phase3) accepts any sandbox .db, copies over live DB: privilege escalation (crafted users table), no schema/integrity validation, backups inside workspace_files (downloadable via files API).
4. SSRF: research/fetch, browser extract/action, deep research, rescue fetch fetch arbitrary URLs incl localhost/private, redirects unchecked.
5. MCP: any user registers arbitrary command + executes (permission toggle global, any user can flip permissions incl mcp_execute/computer/email).
6. safe_path prefix check `startswith` (sibling-prefix bypass e.g. workspace_files_evil), no user scoping, backups readable.
## High
7. XSS: CSP allows unsafe-inline script (inline onclick everywhere); some unescaped interpolations (models, integrations, agent names, status fields, download hrefs); builder preview served same-origin HTML (script in generated site runs in app origin).
8. No password reset, sessions 7d no revocation list, no audit of sensitive actions (logs global, no user).
9. Upload: CSV/PDF endpoints no size/type validation (phase3 upload has), PDF read unbounded.
## Medium
10. No crisis detection before model; no Bangla UI/search/PDF (PDF latin-1 destroys Bangla); voice en-US only.
11. DB: no WAL/busy_timeout (concurrency errors), scheduler marks done without executing action (fake-ish), settings global.
12. Ollama no streaming; error responses inconsistent; logging unstructured, no user attribution.
## Plan
backend/hardening.py (migration, SSRF, crisis, invitations/reset, solve workflow, Bangla PDF, SSE chat, secure backup/restore, audit) + targeted patches main/phase2/phase3/p0/frontend. Tests tests/test_hardening.py.
