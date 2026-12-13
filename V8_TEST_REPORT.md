# V8 Test Report (2026-12-12, Linux VM, Python 3.12)
- tests/test_v8_multiagent.py: 15 passed (planner deps/complexity, sensitive
  gate, registry, routing/capabilities, orchestrated execution with injected
  generator, offline labelling, recovery retry+alternative, failure/skip,
  self-verify unsupported/incomplete, context CRUD+secret refusal,
  cancellation, budget cap, injection flag, isolation 404).
- Full suite `.venv/bin/python -m pytest tests/ -q`: 189 passed, 1 warning, 40.19s
  (174 prior + 15 v8). pip-audit: no known vulnerabilities.
- Playwright desktop 1280: v8 panel present, badge v8, 0 console errors,
  0 horizontal overflow (UI_V8_agents.png). Mocked generator in v8 tests is
  labelled; no mock counted as real AI. Windows/real-Ollama not executed here.
