# Ollama Integration Report
Date: 2026-12-12

## Checked in this environment
- `curl http://127.0.0.1:11434/api/tags` → **unreachable**. Note: 127.0.0.1 here is Muse's VM, **not Wakthi's Windows PC** — Muse cannot reach his PC's localhost.
- No Ollama installed/running in the VM; no models to list. Nothing installed/downloaded (approval required).

## AI Life Rescue integration (already implemented, verified in code)
- `backend/main.py`: `OLLAMA_URL` env, default `http://localhost:11434`; status via `/api/tags`, generation via `/api/generate`, streaming supported.
- Smart Brain order: Ember (env key, free-window auto-pause) → Ollama → honest labelled fallback (never fake AI).
- Provider status screen shows local/external, real vs fallback, last health check.
- Crisis detection runs before any model call; per-user isolation, permissions, memory, Bangla UI preserved.

## On Wakthi's PC (expected, to verify after his install)
Ollama serves `http://127.0.0.1:11434`; AI Life Rescue and OpenCode can share it simultaneously (one engine, multiple clients; requests queue on a single GPU). Keep Ollama bound to localhost — never expose port 11434 publicly.
