# AI LIFE RESCUE — PHASE 5 ROADMAP (Audit + Plan Only)
Date: 12 Dec 2026. Status: P0 APPROVED + BUILT 2026-12-12 (54/54 tests); P1-P3 awaiting approval.
Budget: $0. No deploy, no public exposure, no data deletion.

## 1. Audit findings (verified this audit)
- Codebase: backend/main.py (435 lines), phase2.py (655), phase3.py (349), frontend/index.html (162, vanilla JS SPA, 15 pages), tests 4 files.
- **Tests re-run: 43 passed, 1 warning (28.7s).** Claim verified.
- Binds 127.0.0.1 in run.bat/run.sh (safe local). **Dockerfile binds 0.0.0.0** — risk if container port published; must fix/warn before any Docker use.
- requirements.txt: 10 deps, **none pinned** (fastapi, uvicorn, requests, python-multipart, pytest, httpx, fpdf2, pypdf, playwright, Pillow). pytest/httpx are dev deps in prod list.
- No auth, no user table, single SQLite DB, no per-user isolation, no rate limiting, no HTTPS, no CSRF, secrets env-only (good), audit/activity log exists, backup/restore with confirm exists.
- Incomplete/placeholder/simulated (honest, from Phase 4 classification):
  - Placeholder: Studio image (PIL art, labelled NOT diffusion), Studio video (ffmpeg slideshow), Social draft queue (no publish).
  - Partial: Chat/swarm/research synthesis (need Ollama), Browser (needs Chromium install; some sites CAPTCHA), Voice speech (Chrome/Edge Web Speech), MCP (needs real server), Email send (SMTP creds).
  - Not implemented: auth/multi-user, OpenHands, React rebuild, cloud, true AI video, emergency/life-safety features (none yet — this phase's core gap).
- Missing deps/integrations for real AI: Ollama+model, ffmpeg, Playwright Chromium, A1111/Stable Diffusion (image), whisper/Piper (offline voice), SMTP, social APIs, MCP servers.

## 2. Security & infrastructure plan (free/open-source)
| Area | Plan | Free option | Effort | Risk if skipped |
|---|---|---|---|---|
| Auth/user mgmt | Local accounts, Argon2/bcrypt hash, session cookie httpOnly+SameSite, roles admin/user, password reset local-only | passlib/argon2-cffi, itsdangerous | M | Anyone on network = full access |
| HTTPS | Local: mkcert/self-signed for LAN; public later: Caddy auto-HTTPS (needs domain) | Caddy, mkcert | S-M | Credential/session sniffing |
| Rate limiting | Per-IP/user limits login+API, lockout backoff | slowapi | S | Brute force, abuse |
| DB isolation | user_id on every table + query scoping + tests; later Postgres if multi-user scale | SQLite now, Postgres free | M-L | Cross-user data leak |
| Secrets | Env only + masked status (exists), add .env.example, never in DB/logs, optional OS keyring | keyring | S | Key theft |
| Dependency pinning | Pin exact versions + hashes, split requirements-dev, pip-audit in CI/manual | pip-tools, pip-audit | S | Supply-chain breakage |
| Logging/monitoring | Structured logs, rotation, error page, health endpoint (exists), uptime check local | logging + RotatingFileHandler | S | Blind failures |
| Backup/recovery | Scheduled auto-backup, retention, restore drill test, encrypted backup option | existing + scheduler | S-M | Data loss |
| Multi-user arch | Phase A single-user+login → Phase B family/team (shared host, isolated data) → Phase C public (Postgres, queue, object storage) only with approval+hosting decision | — | L | Premature complexity |
| Hardening | Security headers, CSP, CSRF tokens, upload scan limits (exists), Docker bind 127.0.0.1 + non-root user | FastAPI middleware | S-M | XSS/CSRF/container escape surface |

## 3. Real AI evaluation (honest feasibility, Wakthi PC: RX580 8GB, 16GB RAM)
- **Ollama chat/research: FEASIBLE NOW.** llama3.2:3b / qwen2.5:7b quantized CPU inference; research synthesis + citations already wired. Action: install guide + model picker + streaming.
- **Image gen: HARD locally.** SD1.5 via A1111/ComfyUI on RX580 (AMD, no CUDA; ROCm/DirectML slow, 8GB tight) = minutes/image, instability. Options: (a) keep labelled placeholder + prompt export, (b) optional A1111 integration if user installs, (c) free-tier external only with explicit approval (never fake). Recommend (a)+(b).
- **Video gen: NOT feasible locally** (needs NVIDIA/high VRAM). Keep slideshow + script/storyboard; external free tools manual workflow documented.
- **Voice: FEASIBLE.** Web Speech now; offline upgrade whisper.cpp (STT, CPU ok small model) + Piper (TTS) free.
- **Browser: FEASIBLE.** Playwright Chromium install; CAPTCHA/login = user takeover, never bypass.
- **Email: FEASIBLE with creds.** SMTP env (exists); add IMAP read + draft-first, send confirm.
- **MCP: FEASIBLE.** Registry exists; bundle 1-2 free local MCP servers (filesystem scoped, fetch) with permission gates.

## 4. Life Rescue core features (safety-first design)
Features to build (P0/P1):
1. **Emergency page (offline-capable):** big call buttons (tel: links user taps — app never dials/contacts services itself), Bangladesh: **999** police/fire/ambulance toll-free 24/7 (press 2 English), **16263** DGHS health call centre 24h, **109** violence against women/children, **1098** child helpline, **Kaan Pete Roi 09612-119911** emotional support/suicide prevention daily 3pm–3am (not 24/7 — show hours honestly). Sources checked 12 Dec 2026: Daily Star/Prothom Alo/UNB (999), Kaan Pete Roi own site, UN Women helpline list. **Re-verify every number at build time + quarterly; show "last verified" date in app.**
2. **First-aid info:** static, sourced, general information only (bleeding pressure, burns cooling, choking, CPR awareness) with "call 999 first" banner; reviewed against Red Cross/WHO guidance; no diagnosis, no dosage, no dangerous instructions.
3. **Mental-health crisis support:** empathetic listening script, crisis detection keywords → immediate resources card (999 + Kaan Pete Roi + trusted person), never counselling/diagnosis, encourage professional help.
4. **Personal safety:** emergency contacts CRUD (local, encrypted-at-rest option), share-location instruction (manual), safety checklist, SOS message template user sends themselves.
5. **Emergency contact workflow:** one-tap tel:/sms: drafts, medical info card (user-entered, local only), hospital list user maintains.
Safety rules (hard-coded, tested): never pretend to contact emergency services; professional help first; uncertainty stated; sensitive data local-only, excluded from logs/memory export by default; crisis content reviewed before release.

## 5. Prioritized roadmap ($0)
### P0 Critical security & safety
1. Fix Dockerfile bind + non-root; security headers/CSP/CSRF. (S)
2. Local auth (login, hashed passwords, sessions, lockout) + rate limiting. (M)
3. Dependency pinning + pip-audit + dev/prod split. (S)
4. Emergency page + verified resources + crisis card + safety tests. (M)
5. Auto-backup schedule + restore drill. (S)
### P1 Core functionality
6. user_id data isolation + isolation tests. (M)
7. Ollama install wizard/model streaming; research synthesis polish. (M)
8. Emergency contacts + medical card + first-aid library. (M)
9. IMAP email read/draft; bundled MCP filesystem/fetch. (M)
10. Structured logging/rotation + monitoring page. (S)
### P2 Real AI integrations
11. whisper.cpp + Piper offline voice. (M)
12. Optional A1111 image integration (detect-only until installed). (M)
13. Video storyboard + slideshow upgrade. (S)
### P3 Public launch prep (approval + hosting decision required)
14. Caddy HTTPS + domain, Postgres migration, multi-user hardening, privacy policy/terms, pen-test checklist. (L)

## 6. Exactly next steps (awaiting Wakthi approval)
1. Wakthi approves this roadmap (or picks P0 items).
2. Build P0 in order, tests after each, BUILD_STATUS updated, zip refreshed.
3. No deploy/public exposure at any point without separate explicit approval.
