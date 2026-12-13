# Model Provider Guide (v11)
Priority: Ember (env-only key, free window to 15 Dec 2026 PT then auto-pause unless owner allows paid) -> Ollama local models (selector lists installed models, vision hint by name) -> honest offline.
`/api/v11/models` reports availability; unavailable model = clear message, never silent substitution or fake reply. API keys live in environment variables only — never in UI, frontend, logs, or DB. OpenAI-compatible BYOK beyond Ember is NOT implemented; documented as future work, not advertised.
