# Feature Inventory — AI LIFE RESCUE (12 Dec 2026, Phase 4 functional)
Discovered by code inspection: **138 API routes** (backend/*.py), **16 frontend pages**, 7 backend modules
(main, p0, phase2, phase3, hardening, providers, __init__), 3 scripts (backup_now, verify_backup, monitor),
background: auto-backup thread + scheduler thread. 48 user-facing features grouped below.

| # | Feature | Page/API | Status |
|---|---|---|---|
|1|Emergency resources BD 999/16263/109/1098/Kaan Pete Roi, no login|Emergency, /api/emergency/resources|Working|
|2|Emergency contacts CRUD (per-user)|Emergency|Working|
|3|Crisis detection EN/BN/romanised before model|Chat/Voice/Solve/Stream, /api/crisis/check|Working (keyword)|
|4|First admin setup, invite-only register, login/logout|Auth UI|Working|
|5|Password change/reset token, session list/revoke|Settings/API|Working|
|6|Admin invitations/users/audit/security-status|Settings, /api/admin/*|Working|
|7|Dashboard task counts/agents/recent|Dashboard|Working|
|8|AI chat EN/BN + history|Chat|Partial — no provider configured in test env, honest fallback|
|9|Chat streaming SSE|Chat/API|Working (fallback stream)|
|10|Planner (plan steps)|Chat, /api/plan|Working|
|11|Solve workflow underlying-problem→plan→verify|API /api/solve|Working (offline reasoning limits)|
|12|Voice input/output Web Speech bn-BD/en-US|Chat|Partial — Chrome/Edge only|
|13|Voice commands + confirm sensitive|Chat, /api/voice/command|Working|
|14|Deep research search+fetch+citations|Research|Working (network dependent)|
|15|Research notes save/fetch URL (SSRF-guarded)|Research|Working|
|16|Agents list (7), message bus|Agents|Working|
|17|Parallel swarm subtasks|Agents|Working|
|18|Tasks CRUD/run/verify/prioritize/duplicate guard|Tasks|Working|
|19|Skills CRUD + test-before-activate gate|Skills|Working|
|20|Models/Ollama status + Ember provider status|Models|Partial — Ollama/Ember not configured in test env|
|21|Scheduler create/run-due, background start/stop|Automation|Partial — reminder/log actions, honest label|
|22|Permissions matrix + confirm high-risk|Automation/Settings|Working (admin)|
|23|Computer allowlist commands, dry-run/confirm|Automation|Working (restricted by design)|
|24|Browser extract (Playwright/requests fallback), actions gated|Browser|Partial — fallback in this VM, Chromium on owner PC|
|25|Website builder blocks/templates/preview/download|Builder|Working|
|26|App builder scaffold zip|Builder|Working|
|27|Projects CRUD/export zip, validate py/html|Builder|Working|
|28|Studio prompt enhance + placeholder-art PNG|Studio|Placeholder (labelled, not AI diffusion)|
|29|Studio slideshow MP4 (ffmpeg)|Studio|Working as slideshow, not AI video|
|30|Files list/read/write/upload/download sandboxed|Files|Working|
|31|Document create, PDF create/read, Bangla PDF|Files|Working|
|32|CSV analysis upload|Files|Working|
|33|Memory CRUD + ranked search EN/BN|Memory|Working|
|34|Context decision support|API|Working|
|35|Integrations audit/check masked|Integrations|Working|
|36|Email SMTP status/test/send confirm|Integrations|Requires credentials|
|37|Social drafts, publish blocked honestly|Integrations|Placeholder/draft — requires official API|
|38|MCP registry + tools/list gated admin|Integrations|Requires external server|
|39|Settings, language pref EN/BN UI toggle|Settings/header|Working (nav labels BN; body mostly EN)|
|40|Dark/light theme (now persisted)|Header|Working|
|41|Backup manual/auto/drill/restore validated|Settings/admin|Working|
|42|Audit logs, history, performance endpoint|Settings/API|Working|
|43|Health live/ready, structured logs|API|Working|
|44|Rate limiting persistent, CSRF, CSP, CORS|Platform|Working|
|45|Per-user isolation DB+files|Platform|Working|
|46|Rescue fetch retry, advanced verify json/py/html|API|Working|
|47|Deploy examples Caddy/nginx/systemd/logrotate|deploy/|Prepared, not active|
|48|Monitor/backup/verify scripts|scripts/|Working locally|

## Phase 5 update (12 Dec 2026)
- Full Bangla UI (centralized i18n), header Ollama+Ember status, AI Provider Status screen on Models, integration transparency badges (WORKING/PARTIALLY WORKING/REQUIRES CREDENTIALS/REQUIRES EXTERNAL SERVER/PLACEHOLDER/NOT IMPLEMENTED), mobile compact menu. Tests 101/101.
