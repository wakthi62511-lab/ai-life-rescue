# V8 Feature Report (2026-12-12)
Implemented & tested: intelligent planner (dependencies/complexity/agent
selection/progress/failed handling), orchestrator+registry+dispatcher,
shared context + agent-to-agent messages with budgets, self-verification
(incomplete/failed/unsupported-URL/offline limitations), recovery
(retry→alternative agent→skip dependents, work preserved), Agent Center
v8 panel (plan preview, run, real timeline, collaboration, verification),
model discovery/capability/routing/fallback/health, permissions
(sensitive=confirmation+draft-only), cancellation, audit logs.
Honest limits: execution is synchronous (long local-model runs block the
request, bounded by budgets); verification unsupported-claim check is a
URL heuristic, not fact-checking; offline subtasks are labelled plans,
not completed AI work; VM has no Ollama — real-model path verified
previously on owner PC (19/19, 50/50), v8 owner re-check pending install.
