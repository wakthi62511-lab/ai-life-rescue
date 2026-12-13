# V11 Final Audit Inventory (2026-12-12, v11 -> v11.1)
- Backend: FastAPI, 16 modules, ~6,000 lines; frontend vanilla JS/CSS/HTML (357+317 lines JS/CSS).
- API: **165 OpenAPI paths, 189 operations** (measured app.openapi()); 39 SQLite tables, integrity ok, foreign_key_check empty, **0 FOREIGN KEY definitions** (ownership enforced in queries, not schema — limitation).
- Auth: PBKDF2, hashed session tokens + expiry, invite-only after first admin, CSRF, host allowlist, origin guard, CSP/headers, rate limit, body cap.
- AI: Ollama local (owner PC verified earlier; VM none), Ember/OpenRouter env-key only (not configured in VM), identity deterministic, research live web (Bing RSS/DDG, fetched/cited).
- Untested in VM: real Ollama generation, Ember, Playwright browser, SMTP, MCP server, voice, Windows clean install, browser console.
