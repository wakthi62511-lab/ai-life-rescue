# Feature→Test Matrix — v10.3 [FACT: 260 passed, 2026-12-12]
| Feature | Coverage | Status |
|---|---|---|
| Identity EN/Bangla/Banglish all endpoints | test_identity, v103 badge | PASS |
| Chat/stream/orchestrate (Ollama absent=honest fallback in VM) | phase/ollama suites | PASS (real Ollama owner-PC only) |
| Research search/fetch/dedupe/date/claim-verify/generic query | v92–v96, v101, v102 | PASS live VM |
| Multi-agent/swarm/workflows | v8, v9 | PASS |
| Memory save/search/edit/delete/export | phase, v9 | PASS |
| Data CSV/JSON/TXT/XLSX, PDF read/create | v10, phase2 | PASS |
| Files upload/download sandbox | hardening, phase3 | PASS |
| Auth/CSRF/rate-limit/host/body/headers | p0, hardening, security_verify, v103 | PASS |
| Backup/restore validation | p0, hardening | PASS |
| Automation scheduler (external trigger for workflows) | v9, phase2 | PARTIAL (documented) |
| Studio image/video | phase3 | PARTIAL placeholder/slideshow, labelled |
| Email/social/MCP | phase2/3 | REQUIRES CREDENTIALS/SERVER |
| Voice | phase3 | Chrome/Edge only |
| Windows install clean machine | launchers inspected only | NOT TESTED here |
| Benchmark 50-prompt quality score | owner 50/50 answered | PENDING validation-results.json |
