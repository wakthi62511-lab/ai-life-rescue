# FIXES AND CHANGES — 2026-12-12

Backup first: `ai-life-rescue-backup-fixall-20261212-110816.zip` verified with `unzip -t`.

1. **RUN-VALIDATION.bat (new, double-click)**: self-locates (`%~dp0`), nested-extract handling,
   checks Python (.venv first)/Ollama/model/app, starts app safely if .venv exists and app down
   (waits up to 30s for /api/health), runs QUICK validation via absolute ps1 path, pauses with
   readable errors + results path. No benchmark, no DB changes.
2. **setup-and-run.bat**: self-locate + nested folder step-in; recreates pinned requirements.txt
   inline if missing (same 8 pins); already-running guard (opens browser, no duplicate);
   broken-.venv recreate (DB untouched); pip upgrade failure non-fatal; absolute requirements path.
3. **validate-windows.ps1**: absolute paths via $PSScriptRoot, .venv Python first, -Quick/-Benchmark
   switches, model list summary instead of huge JSON dump, clear errors, exit code propagated.
4. **validate_windows.py**: results/benchmark saved next to script (any cwd); app-down STOP before
   login with exact next steps (simulated: exit 1, no login prompt); Y/N-as-username guard;
   login-failure guidance; exit codes.
5. **find-and-validate.ps1**: depth-3 newest-first search; zip extracts to NEW timestamped folder,
   never -Force over existing project/DB; delegates to RUN-VALIDATION.bat.
6. **run.bat**: quoted cd, nested handling, inline requirements recreation, setup fallback.
7. **Regression tests**: tests/test_windows_launchers.py (7 tests) covering all above + 50 prompts.
8. **Zip**: repacked flat (files at zip root, no ai-life-rescue/ prefix), excludes DB/.venv/
   pycache/backups so overwriting an old extract cannot clobber owner DB.

## Test evidence
- Full pytest: **132 passed** (125 previous + 7 new). Note: one earlier full run showed 70 sqlite
  failures and one subset run 1 auth failure; isolated reruns and full rerun passed — order/
  rate-limit flake, documented, not hidden. Rerun before trusting a red run.
- node --check frontend/app.js OK; compileall OK; pip-audit: no known vulnerabilities.
- Playwright desktop+mobile (temp DB, port 8765): 0 console errors, no overflow.
- Validator app-down simulation in /tmp: stops before login, saves JSON next to script, exit 1.
- Windows execution of .bat/.ps1: PENDING owner PC (no bridge). Logic statically tested only.

## 2026-12-12 evening — orchestrate/research real-AI fix (after owner 19/19 quick PASS)
Owner PC evidence: app running via PowerShell uvicorn on 127.0.0.1:8000, Bangla chat reply
streamed from llama3.2:3b, quick validation **19/19 PASS**, 50-prompt benchmark started
(results file still to come). One gap spotted in his screenshot: `/api/orchestrate` always
returned `orchestrated-fallback / real_ai:false` and a placeholder instead of an answer,
even with Ollama up; research returned sources with no synthesis.

Fixes:
1. `backend/orchestration.py`: planning/conversation/project/multi-step/research/
   memory-retrieval now generate a real answer (Ember provider first, then Ollama — same
   order as /api/chat), with memory context and, for research, sources passed as
   UNTRUSTED DATA with cite-the-URL instructions. New honest modes:
   `orchestrated-real-ai` (real_ai:true, model named), `orchestrated-fallback` only when
   no provider is usable, `orchestrated-blocked` (sensitive, never generates),
   `orchestrated-plan` (execute_tools=false), `orchestrated` (pure tool result).
   Research with no sources still synthesises nothing.
2. `backend/phase2.py` deep research: empty search result (blocked/offline) now returns
   error+rescue instead of claiming "sources below" with zero citations.
3. Tests: +4 in tests/test_phase6.py (real-AI path, labelled fallback, research synthesis
   with guard, sensitive never generates). Full suite **136 passed** in Linux VM
   (mocked generation in new tests; owner-PC benchmark still the real-AI evidence).
Backup before change: `ai-life-rescue-backup-before-orchestrate-fix-20261212-114858.zip`.
