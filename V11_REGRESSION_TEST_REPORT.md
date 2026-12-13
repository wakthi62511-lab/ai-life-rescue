# V11 Regression Test Report (2026-12-12)
- Full suite: `.venv/bin/python -m pytest -q` -> **270 passed, 3 warnings, 151.13s** (266 prior + 4 new audit), 0 failed/skipped/timeouts.
- New: tests/test_v111_final_audit.py 4 passed (unauth matrix 189 ops, cross-user/admin, share/session revoke, backup restore+frontend).
- compileall backend OK; node --check frontend/app.js OK; pip-audit -r requirements.txt: No known vulnerabilities (venv pip itself flagged, not app dep).
- Live probes: unauth sweep, authenticated invalid sweep no 5xx, perf health ~6ms/dashboard ~8ms/conversations ~7ms (TestClient, VM).
- NOT VERIFIED: Ollama/Ember generation in VM, Playwright, SMTP, MCP, voice, Windows clean install, browser console.
