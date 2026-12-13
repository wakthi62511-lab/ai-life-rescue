# V96 Research Test Results (2026-12-12, Linux VM)
- New tests/test_v96_research_reliability.py: 11 passed (10 mocked/injected:
  correct+incorrect date/percent, unsupported claim/wrong name, bad citation,
  outdated latest, conflicting sources, source quality, Bangla/Banglish/EN terms,
  duplicate/missing/failed/malformed, badge; 1 LIVE real fetch of
  https://openai.com/index/gpt-4/ asserting published_date 2023-03-14 — passed,
  network was available; it skips honestly when offline).
- Research suites v92-v96: 34 passed.
- Full suite: 236 passed, 2 warnings, 80.88s (225 prior + 11 new).
- compileall backend OK; node --check frontend/app.js OK.
- pip-audit -r requirements.txt: No known vulnerabilities found.
- Owner-PC v9.6 install check: pending.
