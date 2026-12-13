# Architecture

FastAPI app (backend/main.py) + routers: p0 (auth/backup/emergency),
hardening (security/crisis/solve), phase2 (browser/computer/research/
scheduler), phase3 (studio/intelligence), orchestration (intent/memory),
ultimate (planner/file Q&A), multiagent v8 (planner/dispatcher/shared
context/comms/verification/recovery/model routing), v9 (workflows/health/
data/citations/builder-validate/memory export-import).
Identity: backend/identity.py single source, sent as system prompt to every
provider; direct identity questions answered deterministically.
Models: Ollama local primary (streaming, 600s read/180s idle timeout,
single-flight, warmup, keep_alive); optional Ember/OpenRouter via env key
with free-window + paid guard. No model => labelled offline plan.
DB: SQLite WAL, per-user isolation on all user tables, migrations in
hardening.migrate(). Frontend: vanilla JS SPA, CSP self-only, no inline JS.
