# AI LIFE RESCUE v7.1 — Validation Report (authoritative, 2026-12-12)
Environment: Linux VM (not owner Windows PC), Python 3.12.3 (.venv), no Ollama in VM
(`curl 127.0.0.1:11434/api/tags` unreachable), no Ember key. Owner-PC results are
separate and were NOT re-run here. Backup before changes:
`~/workspace/ai-life-rescue-backup-v71-before.zip` (unzip -t OK).

## Exact commands + results (2026-12-12 ~12:44–12:49 UTC)
| Command | Result |
|---|---|
| `.venv/bin/python -m pytest tests/ -q` (before fixes) | 145 passed, 44s-ish, 1 Starlette warning |
| per-file pytest loop (18 files, before fixes) | all passed, sum 145 |
| `.venv/bin/python -m pytest tests/test_v71_validation.py tests/test_phase2.py -q` | 25 passed |
| `.venv/bin/python -m pytest tests/ -q` (after fixes, single run) | **157 passed**, 44.52s, 1 warning |
| `node --check frontend/app.js` | OK |
| `.venv/bin/python -m compileall -q backend tests/test_v71_validation.py` | OK |
| `pip-audit -r requirements.txt` | No known vulnerabilities |

## The three named failures — root cause + fix
All three were network-dependent paths, passing only when example.com/DuckDuckGo
were reachable; offline they failed differently (app bugs + outdated tests):
1. Browser status/extraction: Playwright-or-requests failure propagated as
   unhandled 500. FIX: structured `{engine:"unavailable",ok:false,error,rescue,
   title:"",text:"",links:[]}`; SSRF HTTPExceptions still propagate (400/403).
2. Deep research offline: exception branch omitted `summary` (KeyError in
   test/UI `d.summary`). FIX: summary added, citations [] — nothing fabricated.
   Empty-sources branch already honest.
3. Advanced verification/rescue: verify itself was correct (python/json/text);
   its rescue-fetch assertion required live example.com. FIX: failure response
   now includes `text:""` + `verification` (passed:false); test accepts honest
   offline failure. Security checks not weakened.
Also: sqlite/auth pollution flakes — conftest used `setdefault(ALR_DB)`, so an
inherited/reused DB leaked users/invite state/rate limits between runs. FIX:
fresh temp DB per pytest session. Single full-suite run now passes (157).

## Seven agents (assignment/execution/output/error/recovery)
Planner assigned research/coding/browser/data/content + verification always,
but **recovery was never assigned** — FIX: recovery rule added (recover/retry/
error/broken). Parallel run of all 7: completed, outputs present, mode
`offline-plan` labelled "not fabricated" in VM (owner PC: ollama). Unknown
agent now rejected 400 (was silently accepted). Missing task run/timeline 404.
Task run recovery: offline rescue plan + verification + timeline stages tested.

## AI connections (honest split)
- VM: Ollama unreachable, Ember unconfigured → fallback labelled, never faked.
  Model switching code tested in test_v6_premium/test_providers (mocked/status).
- Owner PC (previously verified by owner screenshots, not re-run): Ollama
  0.40.22, qwen3.5:4b + llama3.2:3b installed, 100% GPU, quick validation
  19/19, benchmark 50/50 answered, checks 20/20. Bangla quality of llama3.2:3b
  is weak (owner-visible); qwen3.5:4b suggested. v7.1 owner re-check pending.

## Security
Unauth 401, CSRF-less write refused, SSRF private/localhost/file blocked,
upload type+5MB limits, admin backup created+validated, restore confirm +
traversal guards — all in tests/test_v71_validation.py + prior suites
(isolation, CSP, path, MCP admin, crisis, rate-limit). No weakening.

## Documentation reconciliation (claims were snapshots, not contradictions)
125/125 = ultimate phase (2026-12-11/12) · 132/132 = +7 windows-launcher tests
(fix-everything) · 136/136 = +4 orchestrate fix (v3) · 141/141 = +5 v6 ·
145/145 = +4 phase-2 integration (v7) · **157/157 = +12 v7.1 (current)**.
"136/136 E2E" in BUILD_STATUS is a separate live-check count, not pytest.
50/50 = owner-PC benchmark answered (not quality-scored; results JSON not yet
uploaded for per-answer scoring). This file supersedes older counts.
Verdict: READY WITH DOCUMENTED LIMITATIONS (local use; public deploy NOT ready).

## v7.2 QA follow-up (2026-12-12)
Independent offline QA found 1 failing targeted test (DNS in
validate_public_url ran before mocked extraction). Fixed by test
isolation + 4 mocked-DNS tests (DNS failure 400, private-via-DNS 403,
mixed answer 403, public ok/literal-private blocked). Simulated-offline
run 30/30; clean full suite 161/161 twice. SSRF unchanged, no app logic
change except v7.2 badge. Owner-PC re-check still pending.
