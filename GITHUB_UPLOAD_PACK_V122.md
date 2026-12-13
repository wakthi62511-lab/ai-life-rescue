# GitHub upload pack — v12.2 cloud AI providers (2026-12-13)

Upload/replace repo files from ai-life-rescue-FIXED-v12.2.zip (or core files:
backend/providers.py, backend/main.py, backend/v11.py, backend/hardening.py,
backend/version.py, frontend/app.js, frontend/index.html, .env.example,
CHANGELOG.md, tests/test_v122_cloud_providers.py + version-string test updates),
commit main, Railway auto-deploys.

Then set ONE free key in Railway Variables (never in chat/code):
GROQ_API_KEY (primary, console.groq.com) and/or GEMINI_API_KEY
(aistudio.google.com) and/or OPENROUTER_API_KEY (openrouter.ai/keys).
Optional overrides: GROQ_MODEL / GEMINI_MODEL / OPENROUTER_MODEL.
Keep ALR_HOST=0.0.0.0 + ALR_ALLOWED_HOSTS. WARNING: Railway redeploy has
reset the app DB before — admin may need recreating after deploy.
Verify: badge v12.2, Models page shows Groq/Gemini/OpenRouter status,
chat selector lists available free models, real reply with provider mode.
Tests: 351 passed. Zip: ~/workspace/your_files/ai-life-rescue-FIXED-v12.2.zip
(330 files, no DB/.venv/secrets).
