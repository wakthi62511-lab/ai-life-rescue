# V9 Final QA Report — 2026-12-12 (Linux VM, Python 3.12)
- Full suite: `.venv/bin/python -m pytest tests/ -q` → **201 passed, 1 warning, 42.23s**
- v9 (12) + identity (12): **24 passed**
- 7 agents: planner assignment, parallel execution, verification, recovery — covered in suite (offline-plan labelled in VM, no Ollama here)
- Ollama: NOT in VM (curl 11434 failed) — owner PC previously verified 19/19, 50/50, 20/20, GPU; model switching code tested mocked
- Scheduled workflows: `POST /api/v9/workflows/run-due` executes due schedule workflows (bounded 10); NO background daemon — external trigger needed (call run-due periodically / Windows Task Scheduler). Documented honestly.
- DB isolation, memory export/import, backup/restore guards: suite-covered, passing
- Desktop/mobile: Playwright v9 badge, 0 console errors, 0 overflow (prior v9 run)
- Security: auth/CSRF/SSRF/isolation/backup guards passing; public deploy NOT ready (HTTPS/MFA/pen-test)
- No genuine failures found; no code change in this validation → no v9.1 package needed.
