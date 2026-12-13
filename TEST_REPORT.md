# TEST REPORT — AI LIFE RESCUE v10 (2026-12-12, Linux VM)

## Commands actually run
- `.venv/bin/python -m pytest tests/ -q` → **242 passed, 2 warnings, 78.66s**
  (236 prior + 6 new tests/test_v10_ultimate.py; warnings: httpx/starlette
  deprecation, unknown `live` mark). 0 failed, 0 skipped, 0 timeouts.
- `node --check frontend/app.js` → OK. `compileall backend` → OK.
- `pip-audit -r requirements.txt` → No known vulnerabilities found.
- Live server smoke (uvicorn 127.0.0.1:8765, temp DB): GET /api/health
  200 version 10.0.0; GET / 200 with v10 badge. VM has no Ollama/Ember —
  response_mode honestly "fallback (not real AI)"; no real-AI claim.
- DB integrity_check on project DB → ok; 27+ tables inventoried.

## Coverage by area (existing suites, all in the 242)
Auth/CSRF/rate-limit/SSRF/XSS/backup (p0, hardening, security_verify,
production, deployment_gate), identity variants EN/Bangla/Banglish
(identity), chat/stream/orchestrate/swarm/v8 multi-agent, memory
CRUD/search/export/import, tasks/schedules/workflows (v9), browser
extract guards, builder validate (never executes), studio labels,
email/social draft honesty, MCP gating, research v92–v96 (providers,
dedupe, dates, direct URL, claim verification, contradictions,
Bangla/Banglish), Windows launchers, v10 data files + diagnostics.

## New v10 tests (6)
Unified version/badge/diagnostics; CSV+JSON+TXT real sample analysis
(mean/cleaning/chart asserted); XLSX real zip+XML parse (shared strings,
numeric cells) + rejects (.exe, fake xlsx, bad JSON, empty); wfList
no-execute regression + escaped frontend fields; launcher port/health
guards; Bangla identity still exact.

## Research live acceptance (not mocked) — see RESEARCH_DIAGNOSTIC.md
Providers, direct GPT-4 fetch, current Dec 2026 announcements, dates,
offline simulation all executed live 2026-12-12.

## Not tested here (honest)
Windows 11 install of v10 (owner PC check pending — previous versions
ran there; scripts are text-verified only), real Ollama generation in VM
(none installed), 50-prompt AI quality score (validation-results.json
not uploaded), public HTTPS/MFA/pen-test (not implemented).

## v10.2
Before 249 passed 138.22s; after 252 passed 119.28s, 3 warnings, 0 failed/skipped/timeout. pip-audit clean, node --check+compileall OK.
