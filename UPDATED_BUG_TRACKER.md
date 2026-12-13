# Updated Bug Tracker

Fixed: B-01 120s timeout kill; B-02 stream total timeout; B-03 duplicate timeout retry; B-04 parallel thrash; B-05 cold load; B-06 no history/context bloat; B-07 stream history unsaved; B-08 timeout misclassification; B-09 frontend hang/no stop/duplicate send; UI-01 top pill nav -> sidebar; UI-02 chat plain text -> bubbles/markdown-safe.
Open: real-PC benchmark; HTTPS/MFA/pen-test/alerts (approval); studio/social placeholders; scheduler reminder-only; backend error text partly English.


## Ultimate completion (12 Dec 2026)
Backup verified before changes: `~/workspace/ai-life-rescue-backup-ultimate-20261211-221405.zip` (sha256 1d8adbaf…150f, unzip -t OK). Tests: **125/125 pytest** (120 baseline + 5 ultimate), JS/compile OK, pip-audit clean, Playwright desktop 1280 + mobile 390 screenshots inspected, 0 page errors, no horizontal overflow. New: planner daily/weekly overview, file Q&A/summarise (extractive labelled vs Ollama), conversation clear (confirm), research source-quality heuristic. Verdict: **READY WITH DOCUMENTED LIMITATIONS** — real 50-prompt benchmark BLOCKED in VM (owner PC Ollama), studio/social placeholders labelled, email/MCP credentials, HTTPS/MFA/pen-test pending approval.
