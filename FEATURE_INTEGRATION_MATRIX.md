# AI LIFE RESCUE — Feature Integration Matrix (Phase 2 audit, 2026-12-12)
Verified by live API probe (temp DB, authenticated) + per-file pytest. VM has no Ollama/Ember key, so AI paths verified as honest fallback here; owner PC verified real Ollama (19/19 quick, 50/50 benchmark, 20/20 checks).

| Module | Frontend | Endpoint(s) | DB | AI dependency | Status | Missing / limitation | Tests |
|---|---|---|---|---|---|---|---|
| Auth | login/register, logout, Bangla | /api/auth/register,login,logout,status,sessions,change-password,password-reset | users,sessions,invitations | none | REAL | invite-only after first admin; no MFA | hardening,p0,security |
| Chat | stream, model selector, attach, voice, history, clear | /api/chat/stream,/api/chat,/api/chat/history,/api/chat/clear | chat | Ollama/Ember | REAL | fallback labelled when no model | api,ollama,phase6,v6 |
| Research | deep research, fetch URL, save | /api/research/deep,/api/research/fetch,/api/research | research | synthesis optional | REAL (sources+excerpts; AI summary only with model) | no fabricated citations; empty-source guard | phase2,ultimate |
| Agents x7 | Agent Center cards, swarm | /api/agents,/api/agents/parallel,/api/agents/message(s) | tasks,agent_messages | per-task model | REAL stats from own tasks; no fake activity | no per-agent live stream (running count only) | v6,phase2 |
| Tasks | create/run/delete/timeline/planner | /api/tasks CRUD,/{id}/run,/timeline,/api/plan,/api/planner/overview | tasks,subtasks,schedules | Ember/Ollama (v7: Ember added) | REAL | offline = labelled plan, not fake result | api,phase6,v6 |
| Skills | create/test/run(v7)/delete | /api/skills,/{id}/test,/{id}/run(v7) | skills | Ember/Ollama for run | REAL (v7 execution; was test-only) | steps are instructions, never shell | phase2_integration |
| Models | selector, status cards | /api/models,/api/health,/health(v7 alias) | settings | Ollama+Ember status | REAL | Ember key owner step, free to 15 Dec PT | providers |
| Automation | permissions, schedules, scheduler bg, computer allowlist | /api/permissions,/api/schedules,/api/scheduler/background/*,/api/computer/run | permissions,schedules | none | PARTIAL | scheduler reminder-only; computer allowlist-only | phase2,hardening |
| Browser | extract, status | /api/browser/extract,/api/browser/status,/api/browser/action | logs | none | PARTIAL | needs playwright chromium on owner PC; requests fallback labelled; SSRF guard | phase2,security |
| Builder | website/app/templates/preview/projects | /api/builder/*,/api/projects | projects,workspace files | optional | REAL (template generation to sandbox) | generated sites are starter templates | phase2,phase3 |
| Studio | image/video/history | /api/studio/image,video,status,history | generations | none local | PLACEHOLDER-LABELLED | PIL art NOT diffusion; slideshow MP4; needs SD/paid for real | phase3 |
| Files | list/read/write/upload/ask/csv/pdf | /api/files*,/api/files/ask,/api/data/csv,/api/documents/pdf* | per-user workspace | ask: Ollama or extractive labelled | REAL | oversized/unsupported rejected | ultimate,phase3 |
| Memory | save/search/delete, typed | /api/memory*,/api/memory/typed,/forget,/search,/relevant | memory | retrieval no AI needed | REAL | keyword relevance, not embeddings | phase6,hardening |
| Emergency | resources, contacts, crisis check | /api/emergency/resources,contacts,/api/crisis/check | emergency_contacts | none (keyword EN+BN) | REAL | keyword-based, never contacts services, call 999 | p0,hardening |
| Integrations | email/social/mcp/integrations audit | /api/email/*,/api/social/drafts,/api/mcp/servers,/api/integrations | drafts,mcp_servers | none | PARTIAL | email needs SMTP env; social draft-only; MCP needs real server | phase3 |

## Phase 2 fixes (v7)
1. `/health` alias (owner hit 404 in logs).
2. Orchestrate fallback added `display_reply` (UI never blank; `reply` stays null = no real AI, honesty preserved).
3. Skills execution: `POST /api/skills/{id}/run` + Run button (active-only, Ember→Ollama→labelled offline plan).
4. Task run now uses Ember when usable (was Ollama-only).
Regression: tests/test_phase2_integration.py (4 tests).
