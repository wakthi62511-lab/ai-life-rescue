# v7.1 Test Report (2026-12-12, Linux VM, Python 3.12.3)
- Single full suite: `.venv/bin/python -m pytest tests/ -q` → 157 passed, 1 warning, 44.52s.
- Per-file collect counts (sum 157): api 12, deployment_gate 5, functional_phase4 4,
  hardening 12, ollama_reliability 10, p0 11, phase2 13, phase2_integration 4,
  phase3 9, phase4 9, phase5 5, phase6 13, production 9, providers 5,
  security_verify 7, ultimate 5, v6_premium 5, v71_validation 12, windows_launchers 7.
  Per-file execution loop was run pre-fix (145/145); post-fix full single run 157/157.
- New tests/test_v71_validation.py (12): browser offline structured + SSRF,
  deep-research offline/empty, advanced verify kinds, rescue offline,
  7-agent planner assignment, 7-agent parallel execution, unknown-agent 400 +
  404s, task recovery+timeline, unauth/CSRF/SSRF/upload, backup/restore guards.
- JS node --check OK; compileall OK; pip-audit clean.
- NOT executed here: owner-PC Ollama/benchmark (no access), Playwright visual
  re-check of v7.1 (badge-only UI change), public deployment/pen test.

## v7.2 QA follow-up (2026-12-12, Linux VM)
- Independent QA: targeted v7.1 suite 11 passed, 1 failed offline —
  test_browser_extract_offline_is_structured_not_500 hit real DNS in
  validate_public_url (400 Cannot resolve) before mocked extraction.
  Root cause was test isolation, not app/SSRF logic; no status weakened.
- Fix: offline extraction test mocks phase2.validate_public_url (validation
  tested separately); same isolation for rescue-fetch and two older
  network-dependent tests in tests/test_phase2.py.
- New tests (+4, mocked DNS, no real network): DNS failure -> 400 (unit +
  endpoint), private/reserved IPs via DNS -> 403 (10/8, 192.168/16,
  172.16/12, 127/8, ::1, 169.254.169.254), mixed public+private DNS
  answer -> 403, public DNS ok + literal private IPs blocked without DNS.
- Executed: targeted v71+phase2 29 passed (12.99s); simulated total DNS
  failure run (socket.getaddrinfo raising) v71+2 phase2+hardening
  30 passed (7.20s); clean full suite twice: 161 passed, 1 warning,
  41.69s and 40.89s (no flake/timeout; slowest single-flight 7.52s,
  scheduler sleep 6.04s by design). JS node --check OK, compileall OK.
- App code unchanged except v7.2 badge; SSRF protections preserved.
