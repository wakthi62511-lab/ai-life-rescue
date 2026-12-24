"""Cloud AI providers (v12.5.0) — Groq primary, then Gemini, OpenRouter,
GitHub Models (RETIRED, disabled by default), Ember, then NO-KEY free
fallbacks Pollinations + OVHcloud anonymous (before Ollama/offline).

Keys ONLY from environment variables — never DB/UI/chat/code:
  GROQ_API_KEY        -> Groq (free tier, primary)
  GEMINI_API_KEY      -> Google Gemini (free tier; GOOGLE_API_KEY also accepted)
  OPENROUTER_API_KEY  -> OpenRouter (":free" models)
  GITHUB_MODELS_TOKEN -> GitHub Models (GITHUB_TOKEN also accepted). RETIRED
                         2026-07-30 per GitHub Docs; inference API offline.
                         Never usable unless ALR_ENABLE_GITHUB_MODELS=1 is
                         also set (legacy/testing only — calls will fail).
  MODEL_API_KEY       -> Meta Muse Ember (free window, then paid guard)
  (no key)            -> Pollinations Classic: free, ~100 replies/day/IP,
                         >=45s apart, legacy/best-effort, may be deprecated
  (no key)            -> OVHcloud AI Endpoints anonymous: free,
                         2 requests/min/IP/model, best-effort
  ALR_NOKEY_PROVIDERS=0 disables both no-key fallbacks.
Model overrides (env only): GROQ_MODEL, GEMINI_MODEL, OPENROUTER_MODEL,
GITHUB_MODELS_MODEL,
MODEL_NAME / MODEL_BASE_URL (Ember). All providers speak the OpenAI-compatible
/chat/completions API. If no key is set, or every configured provider fails,
callers fall through to local Ollama and then the honest labelled fallback —
a reply is never fabricated and a key is never shown in any status payload.
"""
import os, re, threading, time
from concurrent.futures import ThreadPoolExecutor, as_completed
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
    {"id": "github", "name": "GitHub Models (RETIRED 2026-07-30)",
     "key_env": ("GITHUB_MODELS_TOKEN", "GITHUB_TOKEN"),
     "base_url": "https://models.github.ai/inference",
     "model_env": "GITHUB_MODELS_MODEL",
     "models": ["openai/gpt-4o-mini", "openai/gpt-4o",
                "meta/llama-3.3-70b-instruct"],
     "retired": True,
     "note": ("RETIRED: GitHub Docs says GitHub Models, its catalog and "
              "inference API were fully retired 2026-07-30. Disabled by "
              "default even if a token is set; do not create a token or "
              "enable paid usage for this. Historical free limits were "
              "rate-limited (about 50-150 requests/day by model tier); "
              "paid usage was opt-in only. See GITHUB_MODELS_RETIRED.md.")},
    {"id": "meta", "name": "Meta Muse Ember 1.1", "key_env": ("MODEL_API_KEY",),
     "base_url": "https://api.meta.ai/v1", "model_env": "MODEL_NAME",
     "models": ["muse-ember-1.1"],
     "note": "Free through 2026-12-15 23:59 PT, then paused unless MODEL_ALLOW_PAID=1."},
    {"id": "kilo", "name": "Kilo Gateway (free, no key)",
     "key_env": (), "no_key": True,
     "base_url": "https://api.kilo.ai/api/gateway",
     "model_env": "KILO_MODEL",
     # meta/muse-ember-1.1:free removed 2026-12-18: Kilo returns 404
     # "model does not exist" — listing it as available was a lie.
     # lightning removed 19 Dec: reasoning eats all max_tokens -> empty
     # content. glm-5.3 removed: Kilo 404. Verified live 19 Dec instead:
     "models": ["kilo-auto/free", "upstage/solar-mini-4-5-free",
                "nvidia/nemotron-3.5-super-vl:free",
                "~recursive/flint-latest:free", "recursive/flint-v1.1:free",
                "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free",
                "liquid/lfm-3-1.7b:free",
                "nvidia/nemotron-3-ultra-550b-a55b:free", "openrouter/free",
                "prime-intellect/intellect-4:free"],  # toolcall/stealth excluded: 400/503 live
     "note": ("Free no-key fallback via Kilo Gateway ':free' models only; "
              "each model has its own rate bucket, so the chain tries "
              "several. No account/key/card.")},
    {"id": "pollinations", "name": "Pollinations (free, no key, limited)",
     "key_env": (), "no_key": True, "chat_path": "",
     "base_url": "https://text.pollinations.ai/openai",
     "model_env": "POLLINATIONS_MODEL", "models": ["openai-fast"],
     "note": ("Free no-key fallback: about 100 replies/day per IP, at least "
              "45 seconds apart, best-effort legacy API. Larger models "
              "(openai-large/mistral/deepseek) listed when available; "
              "unavailable ones fall through automatically. Limit replies "
              "are treated as errors, never shown as AI answers.")},
    {"id": "ovh", "name": "OVHcloud (free anonymous, no key)",
     "key_env": (), "no_key": True,
     "base_url": "https://oai.endpoints.kepler.ai.cloud.ovh.net/v1",
     "model_env": "OVH_MODEL",
     "models": ["gpt-oss-20b", "Qwen3.5-9B", "qwen3.6-35b-a3b",
                "Mistral-Small-3.2-24B-Instruct-2506", "gemma-4-26b-a4b",
                "Meta-Llama-3_3-70B-Instruct", "gpt-oss-120b",
                "DeepSeek-V4.1-Flash-1017", "Qwen3.6-27B", "laguna-xs-2.1",
                "nemotron3-nano-30b", "clef-flash"],
     "note": ("Free anonymous fallback: 2 requests/minute per IP per model, "
              "best-effort. No account/key/card; prompts go to OVHcloud EU.")},
    {"id": "llm7", "name": "LLM7 (free, no key, IP quota)",
     "key_env": (), "no_key": True,
     "base_url": "https://api.llm7.io/v1", "model_env": "LLM7_MODEL",
     "models": ["gpt-oss:20b", "mistral-Nemo-Instruct-2407", "gemma4:31b",
                "gpt-oss:120b"],
     "note": "Free anonymous IP quota; 429 + Retry-After when exhausted."},
    {"id": "opencode", "name": "OpenCode Zen (free models, no key)",
     "key_env": (), "no_key": True,
     "base_url": "https://opencode.ai/zen/v1", "model_env": "OPENCODE_MODEL",
     "models": ["mimo-v2.6-flash-free", "deepseek-v4.1-flash-free",
                "nemotron-3.5-super-vl-free", "hy4-flash-free",
                "muse-ember-1.1-free", "big-pickle"],
     "note": "Free $0 models; anonymous IP free-usage limit applies."},
    # Free-KEY providers: usable only if Wakthi sets the env key (free
    # signup, no card). Each adds a separate quota bucket.
    {"id": "cerebras", "name": "Cerebras (cloud, free tier)",
     "key_env": ("CEREBRAS_API_KEY",),
     "base_url": "https://api.cerebras.ai/v1", "model_env": "CEREBRAS_MODEL",
     "models": ["llama-3.3-70b", "llama3.1-8b", "qwen-3-32b"],
     "note": "Free tier. Key: cloud.cerebras.ai"},
    {"id": "sambanova", "name": "SambaNova (cloud, free tier)",
     "key_env": ("SAMBANOVA_API_KEY",),
     "base_url": "https://api.sambanova.ai/v1", "model_env": "SAMBANOVA_MODEL",
     "models": ["Meta-Llama-3.3-70B-Instruct", "DeepSeek-V3-0324",
                "Meta-Llama-3.1-8B-Instruct"],
     "note": "Free tier. Key: cloud.sambanova.ai"},
    {"id": "mistral", "name": "Mistral (cloud, free tier)",
     "key_env": ("MISTRAL_API_KEY",),
     "base_url": "https://api.mistral.ai/v1", "model_env": "MISTRAL_MODEL",
     "models": ["mistral-small-latest", "open-mistral-nemo",
                "codestral-latest"],
     "note": "Free Experiment tier. Key: console.mistral.ai"},
    {"id": "nvidia", "name": "NVIDIA NIM (cloud, free tier)",
     "key_env": ("NVIDIA_API_KEY",),
     "base_url": "https://integrate.api.nvidia.com/v1",
     "model_env": "NVIDIA_MODEL",
     "models": ["meta/llama-3.3-70b-instruct",
                "deepseek-ai/deepseek-v4.1-flash",
                "qwen/qwen3-32b"],
     "note": "Free developer credits. Key: build.nvidia.com"},
]


def in_free_window(now=None):
    return (now or datetime.now(timezone.utc)) <= FREE_UNTIL_UTC


def _clean_secret(value):
    """Strip ALL whitespace (leading/trailing/internal, incl. newlines)
    from an env key/token. Pasted keys often carry a leading space or
    line break, which otherwise breaks the Authorization header
    ('Invalid leading whitespace'). Real API keys contain no spaces."""
    return re.sub(r"\s+", "", value or "")

def _entry(spec, now=None):
    key = ""
    key_invalid = False
    for env in spec["key_env"]:
        cand = _clean_secret(os.environ.get(env))
        if cand:
            # Masked paste (bullet chars / non-ASCII) can never work as a
            # header; treat as no key so no-key fallbacks become default.
            if all(33 <= ord(c) <= 126 for c in cand):
                key = cand
            else:
                key_invalid = True
            break
    override = os.environ.get(spec["model_env"], "").strip()
    models = ([override] + [m for m in spec["models"] if m != override]) if override else list(spec["models"])
    base = spec["base_url"]
    if spec["id"] == "meta" and os.environ.get("MODEL_BASE_URL"):
        base = os.environ["MODEL_BASE_URL"].strip()
    usable = bool(key) or (bool(spec.get("no_key"))
                           and os.environ.get("ALR_NOKEY_PROVIDERS", "1") != "0")
    if spec.get("retired"):
        # Retired upstream: a token alone must never make this "available".
        usable = bool(key) and os.environ.get("ALR_ENABLE_GITHUB_MODELS", "") == "1"
    if spec["id"] == "meta" and key:
        usable = in_free_window(now) or os.environ.get("MODEL_ALLOW_PAID", "") == "1"
    return {"id": spec["id"], "name": spec["name"], "key": key, "key_set": bool(key),
            "key_invalid": key_invalid,
            "key_env": spec["key_env"][0] if spec["key_env"] else "none (no key)",
            "no_key": bool(spec.get("no_key")),
            "chat_path": spec.get("chat_path", "/chat/completions"),
            "base_url": base.rstrip("/"),
            "models": models, "model": models[0], "usable_now": usable,
            "retired": bool(spec.get("retired")), "note": spec["note"]}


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
    primary = _primary(now)
    out.append({"id": "auto", "provider": "auto", "provider_name": "Auto",
                "model": primary["model"] if primary else "",
                "label": "Auto · best free available" + (f" ({primary['id']})" if primary else ""),
                "available": primary is not None, "key_set": False,
                "free": True, "retired": False, "no_key": True,
                "note": "Tries providers in order; falls through on failure."})
    for spec in CATALOG:
        e = _entry(spec, now)
        for m in e["models"]:
            out.append({"id": f"{spec['id']}:{m}", "provider": spec["id"],
                        "provider_name": spec["name"], "model": m,
                        "label": f"{spec['name'].split(' (')[0]} · {m}",
                        "available": e["usable_now"], "key_set": e["key_set"],
                        "free": not e["retired"], "retired": e["retired"],
                        "no_key": e["no_key"],
                        "note": e["note"] if (e["retired"] or e["no_key"]) else ""})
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
    if usable and primary.get("no_key"):
        note = (f"Real AI via {primary['name']} ({primary['model']}) — no key needed. "
                f"{primary['note']}")
    elif usable:
        note = f"Real AI via {primary['name']} ({primary['model']}). Free-tier rate limits apply."
    elif any_key:
        note = ("A key is set but no provider is usable now (Ember free window ended — "
                "paused to protect $0 budget; set MODEL_ALLOW_PAID=1 to allow paid use, "
                "or add a free GROQ_API_KEY / GEMINI_API_KEY). Ollama/offline fallback applies.")
    else:
        note = ("No cloud AI key in env and no-key fallbacks disabled "
                "(ALR_NOKEY_PROVIDERS=0) — Ollama/offline fallback applies.")
    shown = primary or next((p for p in provs if p["key_set"]), provs[-1])
    return {"configured": any_key or usable, "key_set": any_key,
            "classification": "WORKING" if usable else "REQUIRES CREDENTIALS",
            "scope": "external", "last_checked": datetime.now(timezone.utc).isoformat(),
            "real_ai": usable, "provider": shown["id"], "base_url": shown["base_url"],
            "model": shown["model"], "free_window": free,
            "free_until": "2026-12-15 23:59 PT", "paid_after_warning": PRICE_NOTE,
            "allow_paid": os.environ.get("MODEL_ALLOW_PAID", "") == "1",
            "usable_now": usable, "note": note, "default_model": "auto",
            "providers": provs, "available_models": available_models(now)}


def _targets(model=None, now=None):
    """(entry, model) pairs to try. Selected cloud provider first, then
    automatically fall through the rest of the chain (Pollinations/OVH
    included) instead of going offline. Unknown ids (e.g. Ollama model
    names like llama3.2:3b) return [] so callers use Ollama."""
    chain = []
    for spec in CATALOG:
        e = _entry(spec, now)
        if e["usable_now"]:
            # No-key providers rate-limit per model/IP (Pollinations 402,
            # OVH/Kilo 429), so try every free model before giving up.
            models = e["models"]  # every model = separate quota bucket
            chain.extend((e, m) for m in models)
    if model and model != "auto" and ":" in model:
        pid, _, mname = model.partition(":")
        if pid not in {spec["id"] for spec in CATALOG}:
            return []
        selected = [(_entry(spec, now), mname) for spec in CATALOG
                    if spec["id"] == pid and _entry(spec, now)["usable_now"]]
        return selected + [(e, m) for e, m in chain if e["id"] != pid]
    return chain


_LIMIT_MARKERS = ("free limit reached", "payment required",
                  "get unlimited replies", "rate limit exceeded")

def _check_limit_text(text, provider_id):
    low = (text or "").lower()
    if any(m in low for m in _LIMIT_MARKERS):
        raise RuntimeError(f"provider_error: {provider_id} free limit reached")

def _headers(e):
    h = {"Content-Type": "application/json"}
    if e["key"]:
        h["Authorization"] = f"Bearer {e['key']}"
    if e["id"] == "github":
        h["X-GitHub-Api-Version"] = "2026-03-10"
    return h

_SESSION=requests.Session(); _FAIL={}; _LOCK=threading.Lock()
# Interleave providers: racing 3 Kilo models at once burned 3x free quota
# per reply -> 429 on all -> 90s breaker on every Kilo model -> app dead
# after ~2 chats (19 Dec). Hedge instead: start one, add next only if
# slow. Pollinations last (45s-apart limit), 550B model late (slow).
_PREF=[("kilo","kilo-auto/free"),("kilo","upstage/solar-mini-4-5-free"),
 ("kilo","nvidia/nemotron-3.5-super-vl:free"),("ovh","gpt-oss-20b"),
 ("kilo","~recursive/flint-latest:free"),("ovh","Qwen3.5-9B"),
 ("kilo","recursive/flint-v1.1:free"),("ovh","qwen3.6-35b-a3b"),
 ("kilo","nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free"),
 ("ovh","Mistral-Small-3.2-24B-Instruct-2506"),("kilo","liquid/lfm-3-1.7b:free"),
 ("ovh","gemma-4-26b-a4b"),("kilo","nvidia/nemotron-3-ultra-550b-a55b:free"),
 ("ovh","Meta-Llama-3_3-70B-Instruct"),("kilo","openrouter/free"),
 ("ovh","gpt-oss-120b"),("ovh","DeepSeek-V4.1-Flash-1017"),
 ("ovh","Qwen3.6-27B"),("ovh","laguna-xs-2.1"),("ovh","nemotron3-nano-30b"),
 ("ovh","clef-flash"),("kilo","prime-intellect/intellect-4:free"),
 ("opencode","mimo-v2.6-flash-free"),("llm7","gpt-oss:20b"),
 ("opencode","deepseek-v4.1-flash-free"),("llm7","mistral-Nemo-Instruct-2407"),
 ("opencode","nemotron-3.5-super-vl-free"),("llm7","gemma4:31b"),
 ("opencode","hy4-flash-free"),("llm7","gpt-oss:120b"),
 ("opencode","muse-ember-1.1-free"),("opencode","big-pickle"),
 ("pollinations","openai-fast")]
_ROT=[0]
def _rotate(targets):
    """Round-robin the top tier so one free bucket is not burned by
    every chat (the 19 Dec 'dead after 2 chats' cause). Tight-IP
    providers stay at the end in _PREF order."""
    if len(targets)<3 or targets[0][0]["key_set"]: return targets
    with _LOCK:
        _ROT[0]+=1; off=_ROT[0]%min(6,len(targets))
    return targets[off:off+6]+targets[:off]+targets[off+6:] if off else targets
def _ordered(targets):
    rank={k:i for i,k in enumerate(_PREF)}
    cat={spec["id"]:i for i,spec in enumerate(CATALOG)}
    # Keyed free tiers first (own quota, usually faster), then no-key
    # interleaved by _PREF so one IP-limited provider is not hammered.
    return sorted(targets,key=lambda t:(0,cat[t[0]["id"]]) if t[0]["key_set"]
                  else (1,rank.get((t[0]["id"],t[1]),50)))

# --- 24 Dec truncation fix -------------------------------------------------
# Live defect: Bangla CV reply ended mid-word ("সহজ ফ"). Root cause: chat
# passed max_tokens=550 (Bangla script is token-heavy, ~2-3x English) and
# _one ignored finish_reason, so a length cut was shown as a complete reply.
_NONLATIN = re.compile(r"[\u0980-\u09FF\u0900-\u097F\u0600-\u06FF]")
_TERMINAL = ".!?।…:;\"')]}»”’`*>"

def _effective_max_tokens(prompt, requested):
    """Token floor: Bangla/Hindi/Urdu replies need far more tokens than
    English for the same length. max_tokens is a cap, not usage — the
    model still stops naturally, so a higher floor costs nothing on
    short replies and prevents mid-word cuts on normal ones."""
    try:
        req = int(requested or 550)
    except Exception:
        req = 550
    floor = 900 if _NONLATIN.search(prompt or "") else 700
    return max(req, floor)

def _looks_truncated(text, finish_reason=None):
    """True when a reply was cut by the token limit: provider says
    finish_reason=length, or a long reply ends mid-word with no terminal
    punctuation (some free gateways omit finish_reason)."""
    if (finish_reason or "").lower() in ("length", "max_tokens", "token_limit"):
        return bool((text or "").strip())
    t = (text or "").rstrip()
    if len(t) < 300 or t.endswith("```"):
        return False
    return t[-1] not in _TERMINAL and (t[-1].isalnum() or "\u0980" <= t[-1] <= "\u09FF")

def _join_continuation(partial, cont):
    """Join a continuation onto a cut reply: no space when the cut was
    mid-word and the continuation resumes the word, single space when it
    starts a new word/sentence, keep paragraph breaks."""
    a, b = (partial or "").rstrip(), (cont or "").lstrip()
    if not a:
        return b
    if not b:
        return a
    if b[0] in ".,;:!?।)]}%":
        return a + b
    if a[-1] not in _TERMINAL and (b[0].islower() or "\u0980" <= b[0] <= "\u09FF"):
        return a + b  # mid-word resume, e.g. "সহজ ফ" + "রম্যাটে ..."
    return a + ("\n" if b[:1].isdigit() or b.startswith(("-", "•")) else " ") + b

def _cut_note(prompt):
    if re.search(r"[\u0980-\u09FF]", prompt or ""):
        return "\n\n[উত্তরটি মাঝপথে কেটে গেছে — 'আরও বলো' লিখলে বাকিটা দিচ্ছি।]"
    return "\n\n[Reply was cut off by the provider limit — ask 'continue' for the rest.]"

def _one(prompt,e,mname,timeout,max_tokens=550):
    key=(e["id"],mname)
    with _LOCK:
        if _FAIL.get(key,0)>time.time(): raise RuntimeError("circuit open "+str(key))
    budget=_effective_max_tokens(prompt,max_tokens)
    try:
        r=_SESSION.post(f"{e['base_url']}{e['chat_path']}",headers=_headers(e),
            json={"model":mname,"messages":system_messages(prompt),"max_tokens":budget,"temperature":0.4},
            timeout=(5,timeout))
        r.raise_for_status(); _ch=r.json()["choices"][0]
        text=(_ch["message"]["content"] or "").strip()
        _check_limit_text(text,e["id"])
        if not text: raise RuntimeError("empty reply")
        if _looks_truncated(text,_ch.get("finish_reason")):
            # One auto-continue on the SAME provider/model; if that fails,
            # say so honestly instead of showing a mid-word cut as done.
            try:
                _msgs=system_messages(prompt)+[
                    {"role":"assistant","content":text},
                    {"role":"user","content":"Continue exactly from where you stopped. "
                     "Do not repeat anything already written. Finish the cut word/"
                     "sentence first, then complete the answer briefly in the same language."}]
                r2=_SESSION.post(f"{e['base_url']}{e['chat_path']}",headers=_headers(e),
                    json={"model":mname,"messages":_msgs,"max_tokens":500,"temperature":0.4},
                    timeout=(5,min(timeout,15)))
                r2.raise_for_status()
                _cont=(r2.json()["choices"][0]["message"]["content"] or "").strip()
                _check_limit_text(_cont,e["id"])
                text=_join_continuation(text,_cont) if _cont else text+_cut_note(prompt)
                if _cont and _looks_truncated(text,r2.json()["choices"][0].get("finish_reason")):
                    text+=_cut_note(prompt)
            except Exception:
                text+=_cut_note(prompt)
        with _LOCK: _FAIL.pop(key,None)
        return text,e["id"],mname
    except Exception as err:
        resp=getattr(err,"response",None); code=getattr(resp,"status_code",None)
        cool=20
        if code in (401,403,404): cool=3600
        elif code==429:
            cool=60
            try: cool=min(3600,max(60,int(resp.headers.get("Retry-After",60))))
            except Exception: pass
        elif code and code>=500: cool=30
        with _LOCK: _FAIL[key]=time.time()+cool
        raise
def generate_detailed(prompt, timeout=None, now=None, model=None, max_tokens=550):
    """Hedged failover, 18s total cap: first target alone, next added
    every 4s only while waiting. Fast when healthy (1 quota unit),
    still escapes a hung/429 model in seconds."""
    timeout=min(timeout or float(os.environ.get("MODEL_TIMEOUT","20")),20)
    targets=_targets(model,now)
    if not targets: return None,None,None
    if not model or model=="auto": targets=_rotate(_ordered(targets))
    deadline=time.time()+18; last=None; idx=0; futs={}
    ex=ThreadPoolExecutor(max_workers=4)
    try:
        while time.time()<deadline:
            while idx<len(targets) and len(futs)<1+int((18-(deadline-time.time()))//2) and len(futs)<4:
                e,m=targets[idx]; idx+=1
                futs[ex.submit(_one,prompt,e,m,min(timeout,max(5,deadline-time.time())),max_tokens)]=True
            if not futs: break
            try:
                for f in as_completed(list(futs),timeout=min(2,max(1,deadline-time.time()))):
                    futs.pop(f,None)
                    try: return f.result()
                    except Exception as err: last=err
            except Exception as err: last=err  # hedge tick: loop adds next
            if idx>=len(targets) and not futs: break
    finally: ex.shutdown(wait=False,cancel_futures=True)
    if last: raise last
    return None,None,None


def generate(prompt, timeout=None, now=None, model=None, max_tokens=550):
    return generate_detailed(prompt, timeout=timeout, now=now, model=model, max_tokens=max_tokens)[0]


def generate_stream(prompt, timeout=None, now=None, model=None):
    """Yield tokens from the first usable provider that starts streaming."""
    timeout = timeout or float(os.environ.get("MODEL_STREAM_IDLE_TIMEOUT", "30"))
    import json
    tg=_targets(model, now)
    if not model or model=="auto": tg=_rotate(_ordered(tg))
    for e, mname in tg:
        started = False
        try:
            with _SESSION.post(f"{e['base_url']}{e['chat_path']}",
                    headers=_headers(e),
                    json={"model": mname, "stream": True,
                          "max_tokens": _effective_max_tokens(prompt, 900),
                          "messages": system_messages(prompt)},
                    stream=True, timeout=(5, timeout)) as r:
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
                            if not started:
                                _check_limit_text(tok, e["id"])
                            started = True
                            yield tok
            if started:
                return
        except Exception:
            if started:
                raise  # partial reply already sent; caller reports error
            continue  # nothing streamed yet -> try next provider
