# GitHub Models — RETIRED, do not use (checked 2026-12-13)

## Verdict for Wakthi (no risk)
**No — GitHub has no free model API we can add now.** Official GitHub Docs
(https://docs.github.com/en/github-models, crawled 2026-12-13) says:

> GitHub Models has been retired. As of July 30, 2026, GitHub Models has
> been fully retired. The playground, model catalog, inference API, and
> bring your own key (BYOK) are no longer available to any customer.

GitHub Models was separate from GitHub Copilot. Copilot is a coding
assistant subscription, **not** a general chat API for AI Life Rescue
users — do not buy it for this.

## What v12.3 does
- Provider code added in `backend/providers.py` (order: Groq → Gemini →
  OpenRouter → GitHub Models → Ember → Ollama → labelled fallback),
  OpenAI-compatible endpoint `https://models.github.ai/inference`
  (`/chat/completions`, `X-GitHub-Api-Version: 2026-03-10`), env
  `GITHUB_MODELS_TOKEN` (alias `GITHUB_TOKEN`), model override
  `GITHUB_MODELS_MODEL`, historical model IDs in the selector.
- **Disabled by default and shown as "(retired)", never available/free**,
  even if a token is set. It only becomes usable with the explicit
  legacy/testing flag `ALR_ENABLE_GITHUB_MODELS=1` — and calls will
  still fail because the API is offline. This exists so the code is
  ready/honest if GitHub ever revives it, without faking availability.
- Nothing deployed/committed for this; Railway OpenRouter key flow is
  untouched (redeploy can reset the DB — do not redeploy casually).

## Billing / card risk
- **Do not create a token, do not add a card, do not enable paid usage.**
  There is nothing to buy: the service is retired.
- Historically (pre-retirement): free tier needed no card; usage beyond
  free limits was **opt-in paid usage** only — without opting in, hitting
  a limit returned rate-limit errors (HTTP 429) instead of charging.
  Historical free limits were strict, roughly: high-tier models
  (e.g. GPT-4o) ~10 req/min, ~50 req/day; low-tier (e.g. GPT-4o-mini)
  ~15 req/min, ~150 req/day; ~8k input / 4k output tokens per request.
  Limits varied by Copilot plan and could change. That was never enough
  to serve many public users from one account anyway.
- If GitHub ever revives it, least-privilege token steps would be:
  GitHub → profile photo → Settings → Developer settings → Personal
  access tokens → Fine-grained tokens → Generate new token → name +
  short expiry → Account permissions → Models: Read-only (`models:read`)
  → generate → copy once → paste only into Railway Variables as
  `GITHUB_MODELS_TOKEN` (never chat/code/DB). No other permission.
  **Not recommended now — the API is offline.**

## Free models that DO work in AI Life Rescue
OpenRouter `:free` models (key paste in progress), Groq free tier,
Gemini free tier, local Ollama. Those remain the $0 path.
