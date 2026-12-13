"""Optional OpenAI-compatible model provider (Meta Muse Ember 1.1 / OpenRouter).
Key ONLY from environment (MODEL_API_KEY / OPENROUTER_API_KEY) — never DB/UI/chat.
Verified offer: Ember 1.1 free through 2026-12-15 23:59 PT; after that
$0.07 input / $0.35 output per 1M tokens. Zero-budget guard: after the free
window Ember is NOT used unless MODEL_ALLOW_PAID=1 is set in env.
Meta API: https://api.meta.ai/v1 model muse-ember-1.1
OpenRouter: https://openrouter.ai/api/v1 model meta/muse-ember-1.1:free (rate-limited)
"""
import os
from datetime import datetime, timezone

import requests

from backend.identity import system_messages

FREE_UNTIL_UTC = datetime(2026, 12, 16, 7, 59, tzinfo=timezone.utc)  # Dec 15 23:59 PT
PRICE_NOTE = "After 2026-12-15 23:59 PT: $0.07 input / $0.35 output per 1M tokens (paid)."

def provider_config():
    key = os.environ.get("MODEL_API_KEY", "") or os.environ.get("OPENROUTER_API_KEY", "")
    via_openrouter = bool(os.environ.get("OPENROUTER_API_KEY")) and not os.environ.get("MODEL_API_KEY")
    base = os.environ.get("MODEL_BASE_URL",
                          "https://openrouter.ai/api/v1" if via_openrouter else "https://api.meta.ai/v1")
    model = os.environ.get("MODEL_NAME",
                           "meta/muse-ember-1.1:free" if via_openrouter else "muse-ember-1.1")
    return {"key": key, "base_url": base.rstrip("/"), "model": model,
            "provider": "openrouter" if via_openrouter else "meta",
            "allow_paid": os.environ.get("MODEL_ALLOW_PAID", "") == "1"}

def in_free_window(now=None):
    return (now or datetime.now(timezone.utc)) <= FREE_UNTIL_UTC

def provider_status(now=None):
    cfg = provider_config(); free = in_free_window(now)
    usable = bool(cfg["key"]) and (free or cfg["allow_paid"] or ":free" in cfg["model"])
    return {"configured": bool(cfg["key"]), "key_set": bool(cfg["key"]),
            "classification": "WORKING" if usable else "REQUIRES CREDENTIALS",
            "scope": "external", "last_checked": datetime.now(timezone.utc).isoformat(),
            "real_ai": usable,
            "provider": cfg["provider"], "base_url": cfg["base_url"], "model": cfg["model"],
            "free_window": free, "free_until": "2026-12-15 23:59 PT",
            "paid_after_warning": PRICE_NOTE, "allow_paid": cfg["allow_paid"],
            "usable_now": usable,
            "note": ("No API key in env (MODEL_API_KEY or OPENROUTER_API_KEY) — provider off, "
                     "Ollama/offline fallback applies. Never paste keys in chat/UI/DB."
                     if not cfg["key"] else
                     "Free window active." if free else
                     "Free window ended. " + PRICE_NOTE +
                     (" MODEL_ALLOW_PAID=1 set: paid use allowed by owner."
                      if cfg["allow_paid"] else
                      " Ember paused to protect $0 budget; set MODEL_ALLOW_PAID=1 in env to allow paid use."))}

def generate(prompt, timeout=None, now=None):
    timeout = timeout or float(os.environ.get("MODEL_TIMEOUT", "300"))
    """Return reply text or None if provider not usable. Raises on API error."""
    cfg = provider_config(); st = provider_status(now)
    if not st["usable_now"]:
        return None
    r = requests.post(f"{cfg['base_url']}/chat/completions",
        headers={"Authorization": f"Bearer {cfg['key']}", "Content-Type": "application/json"},
        json={"model": cfg["model"], "messages": system_messages(prompt)},
        timeout=(10, timeout))
    r.raise_for_status()
    return (r.json()["choices"][0]["message"]["content"] or "").strip() or None

def generate_stream(prompt, timeout=None, now=None):
    timeout = timeout or float(os.environ.get("MODEL_STREAM_IDLE_TIMEOUT", "180"))
    """Yield tokens (SSE data lines from provider). Empty if not usable."""
    cfg = provider_config()
    if not provider_status(now)["usable_now"]:
        return
    import json
    with requests.post(f"{cfg['base_url']}/chat/completions",
            headers={"Authorization": f"Bearer {cfg['key']}", "Content-Type": "application/json"},
            json={"model": cfg["model"], "stream": True,
                  "messages": system_messages(prompt)},
            stream=True, timeout=(10, timeout)) as r:
        r.raise_for_status()
        for line in r.iter_lines():
            if line and line.startswith(b"data:"):
                data = line[5:].strip()
                if data == b"[DONE]": break
                try:
                    tok = json.loads(data)["choices"][0]["delta"].get("content", "")
                except Exception:
                    tok = ""  # malformed SSE line skipped, stream continues
                if tok: yield tok
