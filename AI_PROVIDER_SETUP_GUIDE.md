# AI Provider Setup Guide (12 Dec 2026)
Checked in build environment (presence only, no secret values): Ollama NOT installed/running, no models; MODEL_API_KEY absent; OPENROUTER_API_KEY absent. Nothing was installed/downloaded. Owner PC: AMD RX 580 8GB, 16GB RAM — use small quantized models on CPU.
## Option A — Ollama (free, local, recommended)
1. Install Ollama from https://ollama.com/download (Windows installer).
2. Open terminal: `ollama pull llama3.2:3b` (~2GB download; lightweight, fits 16GB RAM).
   Optional coding: `ollama pull qwen2.5-coder:3b`.
3. Keep Ollama running, start AI Life Rescue (`run.bat`), open Models page — Ollama should show WORKING + model name.
4. Chat replies then are real local AI. No key, no cost, works offline.
## Option B — Meta Muse Ember 1.1 (external)
Free through 2026-12-15 23:59 PT, then $0.07 input / $0.35 output per 1M tokens. App auto-pauses Ember after free window unless MODEL_ALLOW_PAID=1.
1. Create key yourself at dev.meta.ai (API Keys) or OpenRouter (`meta/muse-ember-1.1:free`, rate-limited). Never paste key in chat/UI/DB.
2. Set env before starting app (Windows PowerShell): `$env:MODEL_API_KEY="your-key"` or `$env:OPENROUTER_API_KEY="your-key"`, then `run.bat`.
3. Models page shows Ember WORKING; header shows 🟢 Ember.
## No provider
Chat still works with honest fallback replies labelled as fallback — not real AI.
