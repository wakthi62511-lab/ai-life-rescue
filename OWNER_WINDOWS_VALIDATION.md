# OWNER WINDOWS VALIDATION — 2026-12-12

Status: PENDING owner rerun. No Windows bridge in Linux VM; nothing here is faked.

## What happened on owner PC
1. `powershell -File .\validate-windows.ps1` from C:\Users\User -> file not found (wrong folder).
2. Finder script ran: Ollama/model/streaming PASS (100% GPU, see REAL_AI_BENCHMARK.md).
3. App health FAIL (127.0.0.1:8000 refused, app not running); username prompt got "Y".
4. setup-and-run.bat: requirements.txt missing in his extract -> pip install failed.

## Fixes shipped
RUN-VALIDATION.bat double-click (finds itself, checks/starts app, quick validation),
setup recreates requirements.txt, validator stops before login if app down,
absolute paths everywhere, flat zip. See FIXES_AND_CHANGES.md.

## Owner exact next steps
1. Download new ai-life-rescue.zip, extract fully (new folder is safest; DB in old folder kept).
2. If using old folder, copy new files over it — zip has NO database, so DB is preserved.
3. Double-click setup-and-run.bat; wait for browser http://127.0.0.1:8000; login/create admin.
4. Double-click RUN-VALIDATION.bat; type app username + password (hidden, not stored).
5. Send validation-results.json back for scoring. Benchmark only after quick passes + approval.

## Update 2026-12-12 evening (owner PC, real evidence)
- App started on owner PC (PowerShell uvicorn, 127.0.0.1:8000); Bangla chat reply
  streamed from llama3.2:3b (100% GPU earlier: first token 0.13s, long Bangla 18.1s).
- Quick validation: **19/19 PASS** (Ollama/streaming EN+BN+Banglish, login, memory
  save/update/forget, orchestration, task, research, file).
- 50-prompt benchmark started 12 Dec ~17:39 Dhaka; `validation-results.json` upload pending.
- Gap found + fixed in v3 zip: orchestrate/research always labelled fallback with no
  generated answer even when Ollama was up. See FIXES_AND_CHANGES.md. Install v3 only
  AFTER the benchmark finishes; copy over the same folder (zip has no DB, data kept),
  restart the app, then re-run quick validation.
