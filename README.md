# AI LIFE RESCUE v9

Advanced personal AI assistant and multi-agent productivity operating system.
Local-first, zero-cost: FastAPI + SQLite + Ollama (optional, honest fallback).
167 API routes, 7 agents, premium dark UI (purple/magenta/cyan), Bangla + English.

## Quick start (Windows)
1. Extract the zip fully to a new folder.
2. Double-click `setup-and-run.bat` (creates .venv, installs pinned deps,
   recreates requirements.txt if missing, starts http://127.0.0.1:8000).
3. First account created becomes admin; anyone can then create a free account (2 months early access, no card). Set ALR_PUBLIC_REGISTRATION=0 for invite-only.
4. Optional real AI: install Ollama, run `ollama pull llama3.2:3b`.
   Without a model the app says so — it never fakes AI replies.
5. Validate: double-click `RUN-VALIDATION.bat`.

## Cloud AI providers (env keys only)
Groq / Gemini / OpenRouter free tiers via GROQ_API_KEY / GEMINI_API_KEY /
OPENROUTER_API_KEY. GitHub Models was retired 2026-07-30 — see
GITHUB_MODELS_RETIRED.md; do not create a token or enable paid usage.

## Honest limits
Studio image = local PIL art (NOT AI diffusion). Social publishing = drafts
only until official API credentials. Email needs SMTP env. MCP needs a real
server. HTTPS/public hosting NOT implemented — localhost only until owner
approves domain + pen test. See KNOWN_LIMITATIONS.md / FINAL_TEST_REPORT.md.
