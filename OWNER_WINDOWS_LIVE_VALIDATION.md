# OWNER WINDOWS LIVE VALIDATION
**Status: PENDING owner run.** Built/tested in Linux VM; VM 127.0.0.1 ≠ owner PC, no Windows bridge. Owner reported Ollama running + one Bangla reply succeeded (not independently verified here).
## Run (owner PC)
1. Unzip latest zip over old folder keeping DB, `setup-and-run.bat`, confirm Models Ollama WORKING.
2. PowerShell in project folder: `powershell -ExecutionPolicy Bypass -File .\validate-windows.ps1` (or `python validate_windows.py --benchmark`).
3. Enter app username/password when prompted (never stored/printed).
4. Send back `validation-results.json` (+ generated benchmark md). No password inside.
Script checks: ollama version/list/ps, /api/tags, direct short+long streaming first-token/total, app health, unauth blocked, login, chat EN/BN/Banglish streaming, memory save/retrieve/update/forget-confirm, orchestrate/task/research/file txt, optional 50 benchmark. Localhost only, safe test data, task/file labelled validation (delete after).
