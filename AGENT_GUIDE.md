# Agent Guide

Seven agents: Research, Coding, Browser, Data, Content, Verification,
Recovery. Registry: GET /api/v8/registry (capabilities/tools/permission/
model task/fallback agent).
Orchestrated run: POST /api/v8/plan (preview dependencies/complexity) ->
POST /api/v8/runs -> timeline/messages/shared context in GET /api/v8/runs/{id}.
Budgets: max 12 agent calls, 1200s, 1 retry (env-tunable). Cancel between
subtasks; resume (POST /api/v8/runs/{id}/resume) preserves completed work
and never re-executes it. Verification is a deterministic checker — the
generator never grades itself. Sensitive goals need confirmation and are
only drafted, never sent/published/paid/deleted.
Workflows (v9): safe allowlisted steps only — see USER_GUIDE.md.
