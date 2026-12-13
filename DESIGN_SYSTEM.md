# Design System

Charcoal #0d0f14/#171b26, electric purple #7c5cff -> cyan #22d3ee gradient, radius 16, system font + Noto Sans Bengali fallback (no external deps, CSP-safe). Light theme via body.light tokens. Sidebar 248px collapsible 76px icons+labels active gradient/inset bar; <=900px drawer overlay + hamburger; <=640px 44px targets, bubbles 96%. Components: hero, quick actions, stat cards, bubbles, typing dots, skeleton, toast, empty dashed, badge, status pill, emergency red. Accessibility: skip link, focus-visible cyan outline, aria-current/labels/live status, reduced-motion, contrast muted on charcoal.


## Ultimate completion (12 Dec 2026)
Backup verified before changes: `~/workspace/ai-life-rescue-backup-ultimate-20261211-221405.zip` (sha256 1d8adbaf…150f, unzip -t OK). Tests: **125/125 pytest** (120 baseline + 5 ultimate), JS/compile OK, pip-audit clean, Playwright desktop 1280 + mobile 390 screenshots inspected, 0 page errors, no horizontal overflow. New: planner daily/weekly overview, file Q&A/summarise (extractive labelled vs Ollama), conversation clear (confirm), research source-quality heuristic. Verdict: **READY WITH DOCUMENTED LIMITATIONS** — real 50-prompt benchmark BLOCKED in VM (owner PC Ollama), studio/social placeholders labelled, email/MCP credentials, HTTPS/MFA/pen-test pending approval.
