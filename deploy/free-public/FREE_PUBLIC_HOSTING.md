# AI Life Rescue — Free Public Hosting (researched 13 Dec 2026, NOT published)

## Honest verdict
No free host runs FastAPI + persistent SQLite + Ollama llama3.2:3b (2GB) 24/7 reliably for free.
Public free demo = app without local Ollama (fallback/tools), or tunnel from Wakthi PC (PC must stay on).

## Options
1. Render Free — best no-card public demo. 512MB RAM, sleeps 15min, ~1min wake, ephemeral disk (SQLite/uploads lost on restart), no persistent disk free, free Postgres expires 30d. Ollama impossible (RAM).
2. Oracle Always Free — best real server IF card signup works. ARM 2 OCPU/12GB (halved 2026), 200GB block, 10TB egress, home region Mumbai/Singapore locked, card required (prepaid/virtual rejected), capacity often out, idle reclaim risk. Could run small Ollama CPU slow.
3. Cloudflare Quick Tunnel — instant free demo from his PC, no account, random trycloudflare URL changes each run, 200 in-flight, no SSE, no uptime, PC+Ollama stay on. Named tunnel needs domain.
4. Hugging Face Docker Space — now PRO $9/mo to create Docker/Gradio; free only static/ZeroGPU. Not free.
5. Railway/Fly — trial only ($5/30d, $1/7d), then card/pay. Not permanent free.
6. PythonAnywhere free — WSGI-focused, ASGI beta, whitelist outbound. Poor fit.

## Recommendation
Step 1 today free: Cloudflare Quick Tunnel for beta demo link (temporary).
Step 2: Render free public demo (tools/recovery, AI fallback labelled, data resets warning).
Step 3: Oracle if card works for real persistent server.
Never promise 24/7 free AI, never store real user data on ephemeral demo.

Sources checked Dec 2026 via search summaries of vendor docs/pricing.
