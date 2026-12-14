# Changelog

## v12.7.0 — LAST advance features (free, no key)
- Web search in chat (Chat first card): no-key search (Bing RSS/DDG/SearXNG) + grounded answer with numbered citations; AI busy = labelled source list, no sources = honest unavailable.
- Multi-model compare: Pollinations openai-fast vs OVH Llama 3.3 70B side by side, per-model honest failure.
- OCR image-to-text (Files): OVH Qwen2.5-VL anonymous → Pollinations vision → local tesseract if installed → honest 503 with tried list.
- Translator Bangla ⇄ English (Tools) via free chain, auto-detect, honest 503 when busy.
- Automation templates (Automation first card): daily summary, email draft, social post pack one-click; labelled structure-only fallback.
- Badge v12.7, cache-bust ?v=12.7.0. Payments NOT activated.

## v12.6.1 — visibility + cache + doc Q&A chain fix
- Root cause: v12.6 sections were at the bottom of long Settings/Agents pages and /static/app.js was cache-first (SW + max-age=3600), so live testers saw stale/buried UI.
- Agents Gallery is now the first card on Agents; Document Q&A first on Files; Admin analytics (auto-loads), My API keys and Reminders right under Settings.
- app.js/app.css: versioned URLs (?v=12.6.1), no-cache revalidate headers, service worker network-first for JS/CSS with new cache name.
- Document Q&A (and agents/API chat): explicit Auto free-cloud chain, 60s timeout, second pass with shorter prompt on a different OVH model; extractive fallback now reports the honest provider_error.
- Fixed duplicate docDel() that shadowed the v11.5 safety-document delete.


## v12.6.0 — 2026-12-14
- Advance features round 2, all free, no payment activation, no fake:
  Document Q&A (Files page): upload txt/md/csv/json/log/pdf (5 MB,
  PDF magic-byte checked, pypdf extract), per-user storage, grounded
  answers with chunk citations via the free provider chain, labelled
  extractive excerpts when no provider replies. Admin analytics
  (Settings, admin only): real DB counts — users/signups 14d, chats,
  images, feedback, documents, API keys, reminders. User API keys
  (Settings): generate shown-once (SHA-256 hash stored), list, revoke;
  POST /api/v1/chat Bearer auth, per-key rate limit
  (ALR_APIKEY_LIMIT/hour, default 30), honest 503 when no free
  provider answers. Reminders + browser notifications (Settings):
  once/daily/weekly, Notification API opt-in, fires while a tab is
  open — no server push configured, stated honestly. AI Agents
  Gallery (Agents page): 12 presets (Business Coach, CV Writer,
  Study Tutor, Bangla Writer, Code Helper, Social Creator, Money
  Planner, Email Writer, Researcher, Scam Checker, Health Guide,
  Idea Spark) run through the free chain with honest fallback.

## v12.5.1 — 2026-12-14
- AI image fix: Pollinations flux/default now 503/402 anonymous
  (1 image/45s/IP free limit), so Studio AI image uses a free no-key
  fallback chain verified live from the VM on 2026-12-13:
  OVHcloud Stable Diffusion XL anonymous (200, b64 PNG; ~2 req/min/IP,
  can 429) -> Pollinations turbo (200) -> Pollinations sana (200).
  HF router 401 anonymous and AI Horde submit timeout were tested and
  rejected. Every failure falls through; final 502 lists providers
  tried and points to local PIL art. Image payloads are magic-byte
  validated. Default model is now "auto" ("flux" kept as legacy alias
  for best-available, never promised). Kill switch ALR_IMAGE_AI=0 and
  OVH_IMAGE_MODEL override unchanged in spirit.

## v12.5.0 — 2026-12-14
- Advance features, all free/env-gated, no payment activation, no fake:
  Google + Facebook OAuth login (authorization-code, state-checked,
  account linking by verified email, first-account-admin rule) enabled
  only with GOOGLE_CLIENT_ID/SECRET resp. FACEBOOK_CLIENT_ID/SECRET env
  vars; honest NOT-configured status + setup steps until then, password
  login unchanged. Voice chat mode (browser SpeechRecognition +
  speechSynthesis, Bangla/English, auto-send + auto-read + listen again,
  graceful unsupported message). AI image generation in Studio via
  Pollinations free image API (flux/turbo, no key, server-side fetch,
  rate-limited, honest limits; local PIL art kept and labelled).
  Email notifications via SMTP env (welcome on signup, feedback to
  ALR_FEEDBACK_EMAIL, admin test-send; disabled honestly when unset;
  in-app feedback always saved). Stronger free models in selector
  (Pollinations openai-large/mistral/deepseek, OVH Llama 3.3 70B /
  gpt-oss-120b / Llama 3.1 405B / Qwen3-Coder; unavailable ones fall
  through). PWA from app origin: manifest with shortcuts+screenshots,
  service worker (API never cached), icons; Play Store TWA readiness
  (/.well-known/assetlinks.json from ALR_ANDROID_PACKAGE/SHA256 env,
  PLAY_STORE_TWA.md; not submitted, Play fee is owner's decision).

## v12.4.1 — 2026-12-13
- Provider fallthrough fix: if the selected/default cloud provider fails
  (e.g. masked/invalid OpenRouter key), chat automatically tries the rest
  of the chain incl. no-key Pollinations/OVH instead of going offline.
- Masked/non-ASCII env keys are treated as no key (key_invalid in status).
- Model selector default is now Auto (best free available); with no valid
  key that is Pollinations. Ollama model names are not hijacked.

## v12.4.0 — 2026-12-13
- No-key free AI fallbacks (after key providers, before Ollama/offline):
  Pollinations Classic (text.pollinations.ai/openai, openai-fast; ~100
  replies/day/IP, >=45s apart, legacy best-effort) and OVHcloud AI
  Endpoints anonymous (gpt-oss-20b; 2 req/min/IP/model, best-effort).
  No account/key/card. Limit messages are provider errors, never shown
  as AI replies. Kill switch: ALR_NOKEY_PROVIDERS=0. Prompts are sent
  to these third parties when used. See NOKEY_FREE_PROVIDERS.md.

## v12.3.0 — 2026-12-13
- GitHub Models checked against official GitHub Docs: fully RETIRED
  2026-07-30 (playground, catalog, inference API, BYOK offline). Provider
  code added (GITHUB_MODELS_TOKEN / GITHUB_TOKEN alias, OpenAI-compatible
  models.github.ai/inference, selector entries) but disabled by default,
  shown "(retired)", never available/free even with a token; explicit
  ALR_ENABLE_GITHUB_MODELS=1 legacy flag only. No token/card/paid usage
  recommended. See GITHUB_MODELS_RETIRED.md. All v12.2 features preserved.
- Env API keys/tokens: all whitespace/newlines stripped when reading, so a
  pasted Railway key with a leading space/line break works without re-paste.
- Email signup: validated, unique (case-insensitive), stored in app DB
  (users.email, migration-safe; existing users without email keep working
  and can add one in Settings → My email). Admin-only Settings → Users
  table (username/email/signup date/plan) + Export users CSV
  (/api/admin/users.csv). Emails are in the app DB admin page, not a Gmail
  inbox (no SMTP sending configured by this). Privacy/terms drafts updated.

## v12.2.0 — 2026-12-13
- Cloud AI providers: Groq (primary free), Google Gemini, OpenRouter free models via env keys only (GROQ_API_KEY / GEMINI_API_KEY / OPENROUTER_API_KEY); model selector lists available free models; honest status; Ollama + labelled fallback preserved. No keys in code/DB/UI.

## v12.1.0 — 2026-12-13
- Open public registration: anyone can create a free account
  (username/password) from the login screen; first account still becomes
  admin, later accounts are plain users. Invitation tokens still work
  (optional, can carry a role); bogus/expired tokens and reserved
  usernames (admin/root/support/...) are rejected. Existing register
  rate limit (10/5min/IP) unchanged. New accounts auto-grant the
  2-month early-access plan while seats remain (cap default 100, locked
  against races), else Free — no card, no auto-charge. Owner kill-switch:
  ALR_PUBLIC_REGISTRATION=0 restores invite-only instantly.
  Honest "Fallback (not real AI)" label unchanged.
## v11.9.0 — 2026-12-13
- Fix "Host not allowed" on the free Cloudflare Quick Tunnel public link:
  exactly one subdomain label under trycloudflare.com is now allowed
  (suffix tricks and all other hosts stay blocked; login/CSRF/rate limits
  still apply, auth cookies get Secure on the tunnel host).
  ALR_ALLOWED_HOSTS also accepts "*.domain" (one label). backend/main.py
  host_allowed() + tests/test_v119_tunnel_host.py (5 tests).

## v11.8.0 — 2026-12-13
- Final free-tools batch (🧰 Tools page, all free/local, no new
  dependency): habit tracker (check-in + streak), prayer time
  (offline solar approximation, Chattogram default, Asr factor 1/2 —
  verify with local mosque), weather note + links (needs internet,
  no fake forecast), currency converter (manual rate only), QR maker
  (pure-Python encoder, EC level M, scan-to-verify note), PDF
  merge/split (pypdf), image compress (Pillow), notes, to-do list,
  Pomodoro timer + text-to-speech (browser), BMI + age calculators,
  unit converter. Search finds all of them (EN + Bangla).
  backend/v118.py + tests/test_v118_final_tools.py (11 tests).
  FREE_TOOLS_V118.md.

## v11.7.0 — 2026-12-13
- Everyday tools (🧰 Tools page, all free/local/deterministic): CV builder
  (only user input, nothing invented), invoice maker (exact tax/discount
  math), study planner + fill-in-the-blank quiz from own notes, medicine
  reminders (reminder only, NOT medical advice), expense tracker
  (category totals), meeting-notes summary (extractive, labelled no-AI).
- Speed/fast mode: llama3.2:3b is the default everywhere (backend
  preferred + Chat selector sorts/labels it "fast mode"); Tools page
  explains why bigger models reply late. /api/v117/speed.
- Onboarding + help (❓ Help page): 8-step getting-started checklist
  (saved per user), FAQ, local feedback form (stored only on this PC,
  never sent), per-user JSON data export (no passwords/tokens/secrets).
- Dark/light toggle now shows current theme label + toast; Bangla/English
  toggle covers Tools/Help; search finds all new tools (EN + Bangla).
  backend/v117.py + tests/test_v117_everyday_tools.py (10 tests).

## v11.6.0 — 2026-12-13
- Global search (header, always visible, Ctrl+K or /): type what you need
  (hacked, scam, password, video edit, 999, Bangla keywords too) and jump
  straight to the feature/page; keyboard arrows + Enter, click works,
  target section is highlighted after navigation. Covers every page plus
  Recovery/Safety/Studio sub-features. Frontend only, no new API.
  tests/test_v116_global_search.py.

## v11.5.0 — 2026-12-13
- Account Recovery Assistant (🛟 Recovery page): guided hacked-account
  recovery for Gmail/Google, Facebook, WhatsApp, Instagram, YouTube.
  Official links only (allowlisted domains), before/steps/after guidance,
  per-user checklist saved locally, scam red flags. Never accepts or stores
  passwords/codes (API rejects such fields); no hacking/bypass.
  backend/v115.py + tests/test_v115_account_recovery.py (8 tests).
- Free safety tools (🛡 Safety page): scam/phishing checker (heuristics,
  never fetches links), password-strength (never stored/echoed), digital
  safety checklist, emergency contacts surface, document-expiry reminders
  (numbers rejected), Bangla voice upgrade notes + test, emergency 999
  tel: button + EN/BN message/location drafts (never auto-calls).
- Free media tools (Studio): video maker prompt+picture (ffmpeg Ken Burns,
  NOT AI video), basic image edit (Pillow), video edit trim/merge/burn
  subtitles/resize 9:16/mute/replace audio (ffmpeg, honest blocked if
  missing). backend/v115_tools.py + 12 tests.

v9: automation workflows engine (safe allowlist, conditions, retry,
history, schedule-due), system health/integrity/recovery suggestions,
JSON data analysis + chart data + cleaning report, citation verification,
builder static validation (never executes untrusted code), memory
export/import, planner resume (completed subtasks never re-executed),
identity context-aware wording, version 9.0.0, docs set completed.
v8: multi-agent orchestrator. v7.4: backup readonly fix. v7.3: identity.
v7.2: offline-proof tests. v7.1: validation repair. v7: Phase 2 matrix.
v6: premium dashboard/agent cards/timeline. v5: bold gradient UI.

v10 (2026-12-12): unified version 10.0.0/badge v10 (health/badge
mismatch fixed); wfList no longer executes workflows; innerHTML escaping
fixes; unified data-file analysis CSV/JSON/TXT/XLSX + diagnostics
endpoint; Windows launcher health + port-conflict guards; research
acceptance A-E live re-verified; 242/242 tests. Verdict: ready for
local UAT with documented limitations.

## v10.1.0 — 2026-12-12
- Research: query expansion, 20-candidate multi-provider merge, candidate
  ranking, meta/JSON-LD fallback extraction, synonym/date relevance,
  expanded-variant retry until >=3 fetched or honestly insufficient.

## v10.2 2026-12-12
Final QA; relevance generic-term fix; +3 tests; docs FINAL_QA/SECURITY/WINDOWS_11.

## v10.3.0 — 2026-12-12
Security/trust: host allowlist, 12MB body cap, request-id sanitisation, headers on early rejects, constant-work login, password 256 cap, audit limit clamp; 15 trust/beta docs; 260 tests.

## v11 ChatGPT-style chat platform (2026-12-12)
Conversations sidebar/search/rename/delete/clear, edit/regenerate/copy, markdown+code copy, revocable read-only share links (hashed token, local scope honest), uploads txt/md/csv/json/pdf/docx/xlsx/png/jpg/gif/webp 5MB magic-validated with extraction (image vision not claimed for text models), model selector/status, memory clear, welcome/suggested prompts. Tests: 266 passed (260+6). Verdict: READY FOR LOCAL UAT WITH DOCUMENTED LIMITATIONS; owner-PC v11 install pending.

## v11.1.0 (2026-12-12)
Final audit: backup-restore WAL fix, frontend backup link fix, 4 audit tests, 270/270.

## v11.2.0 (2026-12-12)
Share expiry, corrupt-backup rejection, restore schema self-heal, audit clamp, launcher titles; 275/275.

## v11.3.0 — 2026-12-13
Windows installer prep: first-run setup wizard (Ollama/model detection,
per-user completion flag), health-gated browser open + Python 3.11+ gate
in launchers, uninstall.bat (data preserved by default), Inno Setup
script installer/ai-life-rescue.iss (per-user, no admin; not compiled,
unsigned), WINDOWS_INSTALLER.md, badge v11.3, 282/282 tests.

## v11.4.0 — 2026-12-13
Owner-PC bug fix: setup-and-run.bat died after the banner with
". was unexpected at this time". Root cause: unescaped "(P0)" inside a
parenthesized block ended the block early; cmd.exe then ran the line
remainder ". Recreated ..." as a command. Launchers also had LF-only
line endings. Fix: setup-and-run.bat, run.bat, uninstall.bat rewritten
goto-style with no parenthesized blocks and CRLF endings; same bug
removed from uninstall.bat. Badge v11.4, 287/287 tests
(282 prior + 5 new test_v114_setup_bat). Windows execution still
owner-PC verification pending.
