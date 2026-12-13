# Final Test Report — v9 (2026-12-12, Linux VM)

Baseline before v9: 189 passed. v9 tests: tests/test_v9_ultimate.py
(workflows/history/sensitive-rejection/schedule/delete, health, data/
chart/cleaning, citations, builder-validate, memory export/import,
planner resume, identity, badge/version).
Full suite: 201 passed, 1 warning, 40.85s (189 baseline + 12 v9). JS node --check OK,
compileall OK, pip-audit: no known vulnerabilities. Playwright desktop 1280 +
mobile 390: v9 badge present, 0 console errors, 0 horizontal overflow.
Owner-PC (separate, previously verified): Ollama 0.40.22, llama3.2:3b
100% GPU, quick validation 19/19, benchmark 50/50 answered, checks 20/20.
v9 owner-PC install check pending. No Windows/real-Ollama claim for VM run.
Partial/blocked: Studio diffusion, social publish, email SMTP, MCP server,
HTTPS/public deploy, scheduler external actions (by design, safety).

## v9.1 identity validation (2026-12-12, Linux VM)
Variants Who/What/Are you Llama/Are you ChatGPT/তুমি কে/তোমার পরিচয় কী/তুমি কি Llama/What is your identity tested across /api/chat, /api/chat/stream, /api/orchestrate, /api/v8/runs, /api/agents/parallel — all canonical AI LIFE RESCUE answer, model not called. Normal questions (তুমি কি করছ?, business plan) not hijacked. Full suite: 202 passed, 1 warning.

## v9.2 research validation (2026-12-12, Linux VM)
New tests/test_v92_research.py (10): Bing RSS parse + crawl-date not
publication, page title/date/excerpt extraction, no-date=None, provider
fallthrough, all-providers-down raises, verified facts only from fetched
pages, offline zero citations, verified-vs-analysis split, swarm research
web mode, clickable frontend + v9.2 badge.
Live retrieval demonstrated: "AI news December 12 2026" — Bing RSS,
5 verified fetched sources, URLs open, dates from page metadata.
Unavailable-network scenario: mocked all providers down + endpoint test
(live:false, citations=[], analysis=null). Full suite result below.
Full suite v9.2: 212 passed, 1 warning, 64.23s (202 prior + 10 new). JS node --check OK, compileall OK.

## v9.3 Research QC (2026-12-12)
- Canonical-URL (tracking/www/amp stripped) + normalized-title dedupe; duplicates rejected with reason.
- Each source fetched individually; facts only from page content, never snippets; duplicate page content rejected.
- Dates from page metadata or visible Published/Posted date only; missing = null, never today-by-search.
- Irrelevant pages (query terms absent from page) and failed fetches rejected, not counted as fetched.
- Exact provider label (never Google unless used); counts: search results / unique / fetched / rejected+reasons displayed in UI.
- <3 valid fetched sources = insufficient evidence, analysis withheld.
- Tests: tests/test_v93_research_qc.py 6 passed; full suite 218 passed, 1 warning (86.51s, Linux VM).
- Live check "AI news December 12 2026": provider Bing RSS, 8 results, 8 unique, 5 fetched, 2 rejected (no readable text), dates only where page stated them.

## v9.4 research pipeline diagnostic (2026-12-12)
Root cause: URL in request was sent to search as keywords ("fetch" -> fetch.com results); supplied page never fetched. Direct fetch https://openai.com/index/gpt-4/ verified HTTP 200 text/html 0.71s in VM. Fix: extract URLs, direct-fetch user-supplied, provider label "Direct URL (user-supplied)", failures kept in citations/rejected, never labelled fetched. Providers tested: Bing RSS 5 results, DDG HTML 5, DDG Lite 0, SearXNG not configured.

## v9.5 research accuracy (2026-12-12)
225 passed full suite. Live GPT-4 page: published 2023-03-14, 82%/40%/50 experts/human feedback extracted. See RESEARCH_*.md.

## v9.6 (2026-12-12)
236 passed, 2 warnings, 80.88s. pip-audit clean. Live GPT-4 fetch date 2023-03-14 verified. Owner-PC install pending.

## v10 ultimate (2026-12-12)
242 passed, 2 warnings, 78.66s. JS/compile OK, pip-audit clean, live
smoke health 10.0.0. Research A-E live (RESEARCH_DIAGNOSTIC.md).
See TEST_REPORT.md for exact commands/results/limitations.

## v10.1 research generic-query fix (2026-12-12)
New tests/test_v101_research_generic.py: 7 passed (6 mocked + 1 live).
Live "AI news December 12 2026": 13 unique candidates, 5 fetched
(aienews.org 2026-12-12, aitoolly.com, aiweekly.co 2026-12-12, others),
provider "Bing RSS + DuckDuckGo Lite", insufficient_evidence=False.
Undated JS homepages still rejected honestly when they are all that exists.

## v11 ChatGPT-style chat platform (2026-12-12)
Conversations sidebar/search/rename/delete/clear, edit/regenerate/copy, markdown+code copy, revocable read-only share links (hashed token, local scope honest), uploads txt/md/csv/json/pdf/docx/xlsx/png/jpg/gif/webp 5MB magic-validated with extraction (image vision not claimed for text models), model selector/status, memory clear, welcome/suggested prompts. Tests: 266 passed (260+6). Verdict: READY FOR LOCAL UAT WITH DOCUMENTED LIMITATIONS; owner-PC v11 install pending.

## v11.1 (2026-12-12)
Full suite 270 passed, 3 warnings, 151.13s. Audit probes: 189 ops unauth matrix, cross-user/admin/share/session, DB recovery.

## v11.2 (2026-12-12)
Full suite 275 passed, 3 warnings, 127.90s. API sweep 165 paths/189 ops, no 5xx, unauth matrix clean. See V11_2_REGRESSION_REPORT.md.

## v11.3 installer prep validation (2026-12-13, Linux VM)
New tests/test_v113_installer.py (7): setup-status structure/honesty
(no Ollama in VM -> real_ai_available false), setup complete/reset
persistence, auth required (401), badge v11.3 + wizard frontend,
launcher one-click content (health-gated open, Python 3.11 gate,
asks before model download), uninstall data-preservation, Inno script
(no-admin, unsigned honesty, no db/.venv shipped, keep-data default).
Old badge assertions updated v11.2 -> v11.3 (12 tests).
Full suite: 282 passed, 3 warnings, 127.93s. JS node --check OK,
compileall OK. Windows .bat/.iss execution NOT VERIFIED in VM
(content-asserted only); owner-PC v11.3 install check pending.

## v11.4 setup bat regression (2026-12-13, Linux VM)
New tests/test_v114_setup_bat.py (5): all .bat CRLF, launchers have no
parenthesized blocks, no "(P0)"/paren echo in setup, every goto label
exists, v11.4 badge/health. Full suite: 287 passed, 3 warnings.
JS node --check OK, compileall OK. Windows .bat execution NOT VERIFIED
in VM (no cmd.exe/Wine); owner-PC run is the real check.
