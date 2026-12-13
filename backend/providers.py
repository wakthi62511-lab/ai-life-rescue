"""Cloud AI providers (v12.2) — Groq primary, then Gemini, OpenRouter, Ember.

Keys ONLY from environment variables — never DB/UI/chat/code:
  GROQ_API_KEY        -> Groq (free tier, primary)
  GEMINI_API_KEY      -> Google Gemini (free tier; GOOGLE_API_KEY also accepted)
  OPENROUTER_API_KEY  -> OpenRouter (":free" models)
  MODEL_API_KEY       -> Meta Muse Ember (free window, then paid guard)
Model overrides (env only): GROQ_MODEL, GEMINI_MODEL, OPENROUTER_MODEL,
MODEL_NAME / MODEL_BASE_URL (Ember). All providers speak the OpenAI-compatible
/chat/completions API. If no key is set, or every configured provider fails,
callers fall through to local Ollama and then the honest labelled fallback —
a reply is never fabricated and a key is never shown in any status payload.
"""
import os
from datetime import datetime, timezone

import requests

from backend.identity import system_messages

FREE_UNTIL_UTC = datetime(2026, 12, 16, 7, 59, tzinfo=timezone.utc)  # Dec 15 23:59 PT
PRICE_NOTE = "After 2026-12-15 23:59 PT: $0.07 input / $0.35 output per 1M tokens (paid)."

# Free-tier model catalog (provider catalogs change; env override wins).
CATALOG = [
    {"id": "groq", "name": "Groq (cloud, free tier)", "key_env": ("GROQ_API_KEY",),
     "base_url": "https://api.groq.com/openai/v1", "model_env": "GROQ_MODEL",
     "models": ["llama-3.3-70b-versatile", "llama-3.1-8b-instant",
                "meta-llama/llama-4-scout-17b-16e-instruct"],
     "note": "Free tier with rate limits. Key: console.groq.com -> API Keys."},
    {"id": "gemini", "name": "Google Gemini (cloud, free tier)",
     "key_env": ("GEMINI_API_KEY", "GOOGLE_API_KEY"),
     "base_url": "https://generativelanguage.googleapis.com/v1beta/openai",
     "model_env": "GEMINI_MODEL",
     "models": ["gemini-2.5-flash", "gemini-2.5-flash-lite", "gemini-2.0-flash"],
     "note": "Free tier with rate limits. Key: aistudio.google.com -> Get API key."},
    {"id": "openrouter", "name": "OpenRouter (cloud, free models)",
     "key_env": ("OPENROUTER_API_KEY",),
     "base_url": "https://openrouter.ai/api/v1", "model_env": "OPENROUTER_MODEL",
     "models": ["meta/muse-ember-1.1:free",
                "meta-llama/llama-3.3-70b-instruct:free",
                "deepseek/deepseek-chat-v3-0324:free"],
     "note": "Only ':free' models are listed; rate-limited. Key: openrouter.ai/keys."},
    {"id": "meta", "name": "Meta Muse Ember 1.1", "key_env": ("MODEL_API_KEY",),
     "base_url": "https://api.meta.ai/v1", "model_env": "MODEL_NAME",
     "models": ["muse-ember-1.1"],
     "note": "Free through 2026-12-15 23:59 PT, then paused unless MODEL_ALLOW_PAID=1."},
]


def in_free_window(now=None):
    return (now or datetime.now(timezone.utc)) <= FREE_UNTIL_UTC


def _entry(spec, now=None):
    key = ""
    for env in spec["key_env"]:
        if os.environ.get(env):
            key = os.environ[env]
            break
    override = os.environ.get(spec["model_env"], "")
    models = ([override] + [m for m in spec["models"] if m != override]) if override else list(spec["models"])
    base = spec["base_url"]
    if spec["id"] == "meta" and os.environ.get("MODEL_BASE_URL"):
        base = os.environ["MODEL_BASE_URL"]
    usable = bool(key)
    if spec["id"] == "meta" and key:
        usable = in_free_window(now) or os.environ.get("MODEL_ALLOW_PAID", "") == "1"
    return {"id": spec["id"], "name": spec["name"], "key": key, "key_set": bool(key),
            "key_env": spec["key_env"][0], "base_url": base.rstrip("/"),
            "models": models, "model": models[0], "usable_now": usable,
            "note": spec["note"]}


def cloud_providers(now=None):
    """All cloud providers in priority order (keys never included)."""
    out = []
    for spec in CATALOG:
        e = _entry(spec, now)
        out.append({k: v for k, v in e.items() if k != "key"})
    return out


def available_models(now=None):
    """Selector list: every catalog model, flagged available only if its key is set."""
    out = []
    for spec in CATALOG:
        e = _entry(spec, now)
        for m in e["models"]:
            out.append({"id": f"{spec['id']}:{m}", "provider": spec["id"],
                        "provider_name": spec["name"], "model": m,
                        "label": f"{spec['name'].split(' (')[0]} · {m}",
                        "available": e["usable_now"], "key_set": e["key_set"],
                        "free": True})
    return out


def _primary(now=None):
    for spec in CATALOG:
        e = _entry(spec, now)
        if e["usable_now"]:
            return e
    return None


def provider_config():
    """Legacy single-provider view = highest-priority usable/configured provider."""
    e = _primary()
    if e is None:  # nothing usable: report first configured, else Ember defaults
        for spec in CATALOG:
            c = _entry(spec)
            if c["key_set"]:
                e = c
                break
    if e is None:
        e = _entry(CATALOG[-1])
    return {"key": e["key"], "base_url": e["base_url"], "model": e["model"],
            "provider": e["id"],
            "allow_paid": os.environ.get("MODEL_ALLOW_PAID", "") == "1"}


def provider_status(now=None):
    free = in_free_window(now)
    provs = cloud_providers(now)
    primary = next((p for p in provs if p["usable_now"]), None)
    any_key = any(p["key_set"] for p in provs)
    usable = primary is not None
    if usable:
        note = f"Real AI via {primary['name']} ({primary['model']}). Free-tier rate limits apply."
    elif any_key:
        note = ("A key is set but no provider is usable now (Ember free window ended — "
                "paused to protect $0 budget; set MODEL_ALLOW_PAID=1 to allow paid use, "
                "or add a free GROQ_API_KEY / GEMINI_API_KEY). Ollama/offline fallback applies.")
    else:
        note = ("No cloud AI key in env (GROQ_API_KEY / GEMINI_API_KEY / OPENROUTER_API_KEY) "
                "— cloud AI off, Ollama/offline fallback applies. Never paste keys in chat/UI/DB.")
    shown = primary or next((p for p in provs if p["key_set"]), provs[-1])
    return {"configured": any_key, "key_set": any_key,
            "classification": "WORKING" if usable else "REQUIRES CREDENTIALS",
            "scope": "external", "last_checked": datetime.now(timezone.utc).isoformat(),
            "real_ai": usable, "provider": shown["id"], "base_url": shown["base_url"],
            "model": shown["model"], "free_window": free,
            "free_until": "2026-12-15 23:59 PT", "paid_after_warning": PRICE_NOTE,
            "allow_paid": os.environ.get("MODEL_ALLOW_PAID", "") == "1",
            "usable_now": usable, "note": note,
            "providers": provs, "available_models": available_models(now)}


def _targets(model=None, now=None):
    """(entry, model) pairs to try, in priority order."""
    if model and ":" in model:
        pid, _, mname = model.partition(":")
        for spec in CATALOG:
            if spec["id"] == pid:
                e = _entry(spec, now)
                return [(e, mname)] if e["usable_now"] else []
        return []
    return [(_entry(spec, now), _entry(spec, now)["model"])
            for spec in CATALOG if _entry(spec, now)["usable_now"]]


def generate(prompt, timeout=None, now=None, model=None):
    """Reply text, or None if no provider usable. Tries providers in priority
    order (Groq first); raises the last error only if every provider fails."""
    timeout = timeout or float(os.environ.get("MODEL_TIMEOUT", "300"))
    targets = _targets(model, now)
    if not targets:
        return None
    last_err = None
    for e, mname in targets:
        try:
            r = requests.post(f"{e['base_url']}/chat/completions",
                headers={"Authorization": f"Bearer {e['key']}",
                         "Content-Type": "application/json"},
                json={"model": mname, "messages": system_messages(prompt)},
                timeout=(10, timeout))
            r.raise_for_status()
            text = (r.json()["choices"][0]["message"]["content"] or "").strip()
            if text:
                return text
        except Exception as err:  # rate limit / outage -> next provider
            last_err = err
    if last_err:
        raise last_err
    return None


def generate_stream(prompt, timeout=None, now=None, model=None):
    """Yield tokens from the first usable provider that starts streaming."""
    timeout = timeout or float(os.environ.get("MODEL_STREAM_IDLE_TIMEOUT", "180"))
    import json
    for e, mname in _targets(model, now):
        started = False
        try:
            with requests.post(f"{e['base_url']}/chat/completions",
                    headers={"Authorization": f"Bearer {e['key']}",
                             "Content-Type": "application/json"},
                    json={"model": mname, "stream": True,
                          "messages": system_messages(prompt)},
                    stream=True, timeout=(10, timeout)) as r:
                r.raise_for_status()
                for line in r.iter_lines():
                    if line and line.startswith(b"data:"):
                        data = line[5:].strip()
                        if data == b"[DONE]":
                            break
                        try:
                            tok = json.loads(data)["choices"][0]["delta"].get("content", "")
                        except Exception:
                            tok = ""  # malformed SSE line skipped
                        if tok:
                            started = True
                            yield tok
            if started:
                return
        except Exception:
            if started:
                raise  # partial reply already sent; caller reports error
            continue  # nothing streamed yet -> try next provider
