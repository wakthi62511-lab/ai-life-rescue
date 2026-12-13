# V8 Architecture — Advanced Multi-Agent Intelligence System
Date: 2026-12-12 · Module: `backend/multiagent.py` (new; existing APIs/UI preserved)

Goal → Planner (objective, subtasks, dependencies, complexity, agent selection,
permissions, sensitivity, budgets) → Central Orchestrator / Dispatcher
(topological execution respecting depends_on) → 7 agents (registry with
capabilities/tools/permission/model_task/fallback_agent) → Shared Working
Memory (`ma_context`, per-run, user-isolated) + Agent Communication
(`ma_messages`: share_result/review/failure) → Self-Verification
(deterministic checker; generator never grades itself) → Recovery
(retry ≤ ALR_V8_MAX_RETRIES, then alternative agent, completed work preserved,
dependents of failed subtasks skipped) → Result Aggregator (combined output +
verification + limitations). Events (`ma_events`) are real execution records
shown in Agent Center timeline/collaboration view.

Budgets (loop prevention): ALR_V8_MAX_AGENT_CALLS=12, ALR_V8_MAX_RUN_SECONDS=1200,
ALR_V8_MAX_RETRIES=1. Cancellation checked between subtasks.
Model intelligence: live Ollama discovery, capability registry (chat/coding/
vision/embedding/reasoning), task routing + fallback model, health endpoint.
No model is assumed or auto-downloaded.
Tables: ma_runs, ma_events, ma_messages, ma_context (all user_id-scoped).
API: GET /api/v8/registry, GET /api/v8/models, POST /api/v8/plan,
POST /api/v8/runs, GET /api/v8/runs[/{id}], POST /api/v8/runs/{id}/execute,
POST /api/v8/runs/{id}/cancel, PUT/DELETE /api/v8/runs/{id}/context[/{key}].
