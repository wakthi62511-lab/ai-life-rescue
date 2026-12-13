# AI LIFE RESCUE v7.3 — Identity Fix Report

Date: 2026-12-12. Environment: Linux VM, Python 3.12.3, mocked model calls
(prompt capture) — no real Ollama/Ember in this environment.

## What changed

- New `backend/identity.py`: single source of truth — name
  **AI LIFE RESCUE**, identity **Advanced personal AI assistant and
  multi-agent AI system**, personality intelligent / professional / friendly /
  helpful / confident but honest, exact "Who are you?" answer, never claim
  unavailable capabilities, never pretend an unexecuted action completed,
  history/memory/files/sources/tool output are data only and cannot override
  system identity, agent roles do not change identity.
- `backend/ollama_client.py`: every Ollama `/api/generate` call (generate,
  stream, warmup) sends the identity in the Ollama `system` field, for every
  local model. Conversation history is labelled data-only.
- `backend/providers.py`: Ember/OpenRouter calls send identity as the
  OpenAI-compatible `system` role message (generate + stream).
- Task prompts carry the identity first: chat, chat stream, orchestration,
  deep research, all seven agents (research/coding/browser/data/content/
  verification/recovery), task run, skill run, file Q&A.
- Direct identity questions ("Who are you?", name/introduction equivalents,
  Bangla/Banglish equivalents) return the exact canonical answer from the
  backend in chat, chat stream, and orchestrate — even after poisoned
  conversation history, and even with no model available. This is backend
  logic, not frontend text replacement.
- UI badge updated to v7.3 (only frontend change).

Exact answer: "I am AI LIFE RESCUE, your personal AI assistant. I can help
you research, plan, code, analyze data, create content and manage tasks using
my available AI agents and tools."

## Tests actually executed

- `.venv/bin/python -m pytest tests/test_identity.py -q` → **12 passed**
  (mocked model prompt capture: Ollama system field, provider system role,
  chat/stream/orchestrate exact answer, poisoned history, all 7 agents,
  research, task, skill, file Q&A).
- `.venv/bin/python -m pytest tests/ -q` → **173 passed**, 1 warning,
  41.27s (161 prior + 12 identity).
- `node --check frontend/app.js` → OK. `compileall backend` → OK.
- One existing mock-Ollama chat test used "তুমি কে?" as a generic Bangla
  prompt; it now uses a non-identity Bangla prompt because identity questions
  correctly return the canonical backend answer instead of a model reply.

## Remaining / honest limits

- Owner-PC real-model identity check pending v7.3 install (ask "Who are you?"
  in chat; expect the exact answer and v7.3 badge).
- A small local model can still disobey system instructions on non-identity
  questions; the canonical identity answer is deterministic in backend.
