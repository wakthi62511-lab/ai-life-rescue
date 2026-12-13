# No-key free providers (v12.4)

Order: Groq -> Gemini -> OpenRouter -> GitHub (retired) -> Ember ->
**Pollinations -> OVHcloud anonymous** -> Ollama -> labelled offline.

- Pollinations Classic: POST https://text.pollinations.ai/openai
  (OpenAI-compatible), model `openai-fast`. Free, no signup/key.
  Docs (checked 2026-12-13): ~100 replies/day per IP, one at a time
  at least 45s apart, 402 beyond limit, legacy/best-effort, may be
  deprecated. On Railway the shared server IP shares the 100/day.
- OVHcloud AI Endpoints: POST
  https://oai.endpoints.kepler.ai.cloud.ovh.net/v1/chat/completions,
  model `gpt-oss-20b`, no Authorization header. Anonymous free tier
  2 requests/min/IP/model (checked 2026-12-13), best-effort.
- Limit/error text is treated as provider_error and the next provider
  is tried; it is never displayed as an AI answer.
- Privacy: prompts go to Pollinations/OVHcloud when these are used.
  A personal free key (Groq/Gemini/OpenRouter) is still better.
- Disable: ALR_NOKEY_PROVIDERS=0. Overrides: POLLINATIONS_MODEL, OVH_MODEL.
