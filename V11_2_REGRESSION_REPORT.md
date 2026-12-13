# v11.2 Regression Report (2026-12-12)
- Command: `.venv/bin/python -m pytest -q`
  Result: **275 passed, 3 warnings, 127.90s** (270 prior + 5 new), 0 failed,
  0 skipped, 0 timeouts. Warnings: Starlette TestClient deprecation +
  2 unknown `live` marks (pre-existing).
- New: tests/test_v112_deployment.py (5 tests: badge/share-expiry/audit-limit,
  multi-user concurrency isolation, WAL/integrity/corrupt+pre-v11 restore,
  API/frontend inventory+integrations, performance smoke).
- First full run exposed 2 order-dependent failures in the new tests
  (test used os.environ ALR_DB, overwritten by another test module; actual
  DB is backend.hardening.DB_PATH) — test fixed, then full suite green.
  A stale v10 launcher-title assertion was updated to v11.2.
- compileall backend OK; node --check frontend/app.js OK;
  pip-audit -r requirements.txt: No known vulnerabilities found.
- NOT VERIFIED: Ollama/Ember generation, Windows clean install, browser
  console, SMTP/MCP/Playwright/voice live behaviour.
