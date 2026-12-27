"""AI LIFE RESCUE v12.5 advance features — all free / env-gated, no fake.

1. Google + Facebook OAuth login (authorization-code flow). Enabled only
   when GOOGLE_CLIENT_ID/GOOGLE_CLIENT_SECRET resp.
   FACEBOOK_CLIENT_ID/FACEBOOK_CLIENT_SECRET are set in the environment;
   otherwise status honestly reports NOT configured and start endpoints
   return 503 with setup steps. Account linking: a verified provider
   email matching an existing user links to that account; otherwise a
   new free account is created (first account ever = admin, same rule
   as password registration; ALR_PUBLIC_REGISTRATION=0 blocks new
   OAuth signups too). Secrets are env-only, never stored/returned.
2. Email notifications via SMTP env (SMTP_HOST/PORT/USER/PASSWORD/FROM):
   welcome email on signup, feedback notification to ALR_FEEDBACK_EMAIL,
   admin test-send. Disabled (honest no-op) when SMTP is unset.
3. AI image generation in Studio via free no-key fallback chain
   (OVHcloud SDXL -> Pollinations turbo/sana; v12.5.1, Pollinations
   flux/default 503/402 anonymous), server-side fetch, honest limits.
   Kill switch
   ALR_IMAGE_AI=0. Local PIL art remains available and labelled.
4. PWA readiness: /manifest.webmanifest (shortcuts + screenshots),
   /sw.js, icons, and /.well-known/assetlinks.json for TWA/Play Store
   (served only when ALR_ANDROID_PACKAGE + ALR_ANDROID_SHA256 are set).
Voice chat UI and stronger free models live in frontend/app.js and
backend/providers.py respectively.
"""
import base64, hashlib, os, re, secrets, smtplib, sqlite3, threading, time, uuid
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from pathlib import Path
from urllib.parse import quote, urlencode

import requests
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse
from pydantic import BaseModel

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = Path(os.environ.get("ALR_DB", ROOT / "ai_life_rescue.db"))
FILES_DIR = ROOT / "workspace_files"
FRONTEND = ROOT / "frontend"

router = APIRouter(tags=["v125"])


def db():
    conn = sqlite3.connect(DB_PATH, timeout=30)
    conn.execute("PRAGMA journal_mode=WAL"); conn.execute("PRAGMA busy_timeout=30000")
    conn.row_factory = sqlite3.Row
    return conn


def now():
    return datetime.now(timezone.utc).isoformat()


def ensure_tables():
    c = db()
    c.executescript("""
    CREATE TABLE IF NOT EXISTS oauth_accounts(
      provider TEXT, subject TEXT, user_id TEXT, email TEXT, created TEXT,
      PRIMARY KEY(provider, subject));
    CREATE TABLE IF NOT EXISTS oauth_states(
      state TEXT PRIMARY KEY, provider TEXT, expires TEXT);
    CREATE TABLE IF NOT EXISTS feedback(
      id TEXT PRIMARY KEY, user_id TEXT, message TEXT, created TEXT);
    """)
    c.commit(); c.close()


# ---------------------------------------------------------------- OAuth
PROVIDERS = {
    "google": {
        "name": "Google",
        "id_env": "GOOGLE_CLIENT_ID", "secret_env": "GOOGLE_CLIENT_SECRET",
        "auth_url": "https://accounts.google.com/o/oauth2/v2/auth",
        "token_url": "https://oauth2.googleapis.com/token",
        "userinfo_url": "https://openidconnect.googleapis.com/v1/userinfo",
        "scope": "openid email profile",
        "setup": ("Create a free OAuth client at console.cloud.google.com "
                  "(APIs & Services -> Credentials -> OAuth client ID -> Web), "
                  "add redirect URI {base}/api/auth/oauth/google/callback, "
                  "then set GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET env vars."),
    },
    "facebook": {
        "name": "Facebook",
        "id_env": "FACEBOOK_CLIENT_ID", "secret_env": "FACEBOOK_CLIENT_SECRET",
        "auth_url": "https://www.facebook.com/v21.0/dialog/oauth",
        "token_url": "https://graph.facebook.com/v21.0/oauth/access_token",
        "userinfo_url": "https://graph.facebook.com/me?fields=id,name,email",
        "scope": "email,public_profile",
        "setup": ("Create a free app at developers.facebook.com (Facebook Login), "
                  "add redirect URI {base}/api/auth/oauth/facebook/callback, "
                  "then set FACEBOOK_CLIENT_ID and FACEBOOK_CLIENT_SECRET env vars."),
    },
}


def _clean(v):
    return re.sub(r"\s+", "", v or "")


def oauth_configured(provider):
    spec = PROVIDERS[provider]
    return bool(_clean(os.environ.get(spec["id_env"]))
                and _clean(os.environ.get(spec["secret_env"])))


def _base_url(request):
    base = os.environ.get("ALR_PUBLIC_BASE_URL", "").strip().rstrip("/")
    if base:
        return base
    scheme = "https" if getattr(request.state, "https", False) else request.url.scheme
    return f"{scheme}://{request.headers.get('host', request.url.netloc)}"


@router.get("/api/auth/oauth/status")
def oauth_status(request: Request):
    ensure_tables()
    base = _base_url(request)
    out = {}
    for pid, spec in PROVIDERS.items():
        out[pid] = {
            "name": spec["name"], "configured": oauth_configured(pid),
            "start_url": f"/api/auth/oauth/{pid}/start" if oauth_configured(pid) else None,
            "redirect_uri": f"{base}/api/auth/oauth/{pid}/callback",
            "setup": None if oauth_configured(pid) else spec["setup"].format(base=base),
        }
    return {"providers": out,
            "note": "Social login is free but needs the owner's own OAuth app credentials (env vars). Until set, it is honestly disabled — password login always works."}


@router.get("/api/auth/oauth/{provider}/start")
def oauth_start(provider: str, request: Request):
    if provider not in PROVIDERS:
        raise HTTPException(404, "Unknown provider")
    spec = PROVIDERS[provider]
    if not oauth_configured(provider):
        raise HTTPException(503, f"{spec['name']} login is not configured yet. "
                            + spec["setup"].format(base=_base_url(request)))
    ensure_tables()
    state = secrets.token_urlsafe(32)
    c = db()
    c.execute("DELETE FROM oauth_states WHERE expires<=?", (now(),))
    c.execute("INSERT INTO oauth_states VALUES(?,?,?)",
              (state, provider,
               (datetime.now(timezone.utc) + timedelta(minutes=10)).isoformat()))
    c.commit(); c.close()
    params = {"client_id": _clean(os.environ[spec["id_env"]]),
              "redirect_uri": f"{_base_url(request)}/api/auth/oauth/{provider}/callback",
              "response_type": "code", "scope": spec["scope"], "state": state}
    if provider == "google":
        params["access_type"] = "online"; params["prompt"] = "select_account"
    return RedirectResponse(spec["auth_url"] + "?" + urlencode(params), status_code=302)


def _exchange_code(provider, code, request):
    """Code -> (subject, email, email_verified, display_name). Mockable in tests."""
    spec = PROVIDERS[provider]
    r = requests.post(spec["token_url"], data={
        "code": code,
        "client_id": _clean(os.environ[spec["id_env"]]),
        "client_secret": _clean(os.environ[spec["secret_env"]]),
        "redirect_uri": f"{_base_url(request)}/api/auth/oauth/{provider}/callback",
        "grant_type": "authorization_code"}, timeout=20)
    if not r.ok:
        raise HTTPException(502, f"{spec['name']} token exchange failed ({r.status_code})")
    token = r.json().get("access_token")
    if not token:
        raise HTTPException(502, f"{spec['name']} returned no access token")
    u = requests.get(spec["userinfo_url"],
                     headers={"Authorization": f"Bearer {token}"}, timeout=20)
    if not u.ok:
        raise HTTPException(502, f"{spec['name']} profile fetch failed ({u.status_code})")
    d = u.json()
    subject = str(d.get("sub") or d.get("id") or "")
    if not subject:
        raise HTTPException(502, f"{spec['name']} profile had no user id")
    email = (d.get("email") or "").strip().lower()
    verified = bool(d.get("email_verified")) if provider == "google" else bool(email)
    return subject, email, verified, (d.get("name") or "")


def _unique_username(c, base):
    base = re.sub(r"[^A-Za-z0-9_.-]", "", base or "")[:24] or "user"
    if len(base) < 3:
        base = (base + "user")[:24]
    name, i = base, 1
    while c.execute("SELECT 1 FROM users WHERE username=?", (name,)).fetchone():
        i += 1; name = f"{base[:24]}{i}"
    return name


def link_or_create_user(provider, subject, email, email_verified, display_name):
    """Returns (user_id, created_bool). Links by provider subject first,
    then by verified email; otherwise creates a free account."""
    from backend.p0 import hash_password, normalize_email, public_registration_enabled
    ensure_tables()
    try:
        email = normalize_email(email)
    except ValueError:
        email = ""
    c = db(); c.execute("BEGIN IMMEDIATE")
    row = c.execute("SELECT user_id FROM oauth_accounts WHERE provider=? AND subject=?",
                    (provider, subject)).fetchone()
    if row:
        c.commit(); c.close(); return row["user_id"], False
    user = None
    if email and email_verified:
        user = c.execute("SELECT id FROM users WHERE email=? COLLATE NOCASE",
                         (email,)).fetchone()
    created = False
    if user:
        uid = user["id"]
    else:
        n = c.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        if n > 0 and not public_registration_enabled():
            c.rollback(); c.close()
            raise HTTPException(403, "Registration is invite-only right now. "
                                "Ask the admin for an invitation, or log in with your password.")
        username = _unique_username(
            c, (email.split("@")[0] if email else display_name.replace(" ", "")))
        uid = uuid.uuid4().hex[:12]
        role = "admin" if n == 0 else "user"
        # Unusable random password: OAuth users can set one later via reset.
        c.execute("INSERT INTO users(id,username,pw_hash,role,created,email) "
                  "VALUES(?,?,?,?,?,?)",
                  (uid, username, hash_password(secrets.token_urlsafe(32)),
                   role, now(), email or None))
        created = True
    c.execute("INSERT OR IGNORE INTO oauth_accounts VALUES(?,?,?,?,?)",
              (provider, subject, uid, email or None, now()))
    c.commit(); c.close()
    if created:
        try:
            from backend.v120 import _ensure_subscription
            _ensure_subscription(uid)
        except Exception:
            pass
        if email:
            send_email_async(email, "Welcome to AI LIFE RESCUE",
                             "Welcome! Your free account is ready. "
                             "Early access is free for 2 months, no card, "
                             "no automatic charges.")
    return uid, created


@router.get("/api/auth/oauth/{provider}/callback")
def oauth_callback(provider: str, request: Request, code: str = "", state: str = ""):
    if provider not in PROVIDERS:
        raise HTTPException(404, "Unknown provider")
    if not oauth_configured(provider):
        raise HTTPException(503, f"{PROVIDERS[provider]['name']} login is not configured")
    if not code or not state:
        raise HTTPException(400, "Missing code/state from provider")
    ensure_tables()
    c = db()
    row = c.execute("SELECT provider,expires FROM oauth_states WHERE state=?",
                    (state,)).fetchone()
    if row:
        c.execute("DELETE FROM oauth_states WHERE state=?", (state,))
    c.commit(); c.close()
    if not row or row["provider"] != provider or row["expires"] <= now():
        raise HTTPException(400, "Login link expired or invalid. Please try again.")
    subject, email, verified, name = _exchange_code(provider, code, request)
    uid, created = link_or_create_user(provider, subject, email, verified, name)
    from backend.p0 import create_session, _set_auth_cookies
    token, csrf = create_session(uid)
    resp = RedirectResponse("/?oauth=" + ("welcome" if created else "ok"),
                            status_code=302)
    return _set_auth_cookies(resp, token, csrf, request)


@router.get("/api/auth/oauth/accounts")
def oauth_accounts(request: Request):
    from backend.p0 import session_user
    u = session_user(request)
    if not u:
        raise HTTPException(401, "Login required")
    ensure_tables()
    c = db()
    rows = [dict(r) for r in c.execute(
        "SELECT provider,email,created FROM oauth_accounts WHERE user_id=?",
        (u["id"],))]
    c.close()
    return {"linked": rows}


# ---------------------------------------------------------------- Email
def smtp_config():
    return {"host": os.environ.get("SMTP_HOST", "").strip(),
            "port": int(os.environ.get("SMTP_PORT", "587") or 587),
            "user": os.environ.get("SMTP_USER", "").strip(),
            "password": os.environ.get("SMTP_PASSWORD", ""),
            "from": os.environ.get("SMTP_FROM", "").strip()
                    or os.environ.get("SMTP_USER", "").strip(),
            "tls": os.environ.get("SMTP_TLS", "1") != "0"}


def smtp_configured():
    cfg = smtp_config()
    return bool(cfg["host"] and cfg["user"] and cfg["password"] and cfg["from"])


def send_email(to, subject, body):
    """Returns (ok, detail). Honest no-op when SMTP is not configured."""
    if not smtp_configured():
        return False, "not configured (set SMTP_HOST/SMTP_USER/SMTP_PASSWORD/SMTP_FROM env vars)"
    cfg = smtp_config()
    msg = EmailMessage()
    msg["From"] = cfg["from"]; msg["To"] = to; msg["Subject"] = subject
    msg.set_content(body)
    try:
        with smtplib.SMTP(cfg["host"], cfg["port"], timeout=20) as s:
            if cfg["tls"]:
                s.starttls()
            s.login(cfg["user"], cfg["password"])
            s.send_message(msg)
        return True, "sent"
    except Exception as e:
        return False, f"SMTP error: {str(e)[:200]}"


def send_email_async(to, subject, body):
    if not smtp_configured():
        return False
    threading.Thread(target=send_email, args=(to, subject, body),
                     daemon=True).start()
    return True


def notify_welcome(email, username):
    if not email:
        return False
    return send_email_async(
        email, "Welcome to AI LIFE RESCUE",
        f"Hi {username}, your free AI LIFE RESCUE account is ready. "
        "Early access is free for 2 months, no card, no automatic charges.")


@router.get("/api/v125/email/status")
def email_status_v125(request: Request):
    from backend.hardening import is_admin
    cfg = smtp_config()
    return {"configured": smtp_configured(),
            "host": cfg["host"] if is_admin() else ("configured" if cfg["host"] else ""),
            "feedback_email_set": bool(os.environ.get("ALR_FEEDBACK_EMAIL", "").strip()),
            "setup": ("Set SMTP_HOST, SMTP_PORT (587), SMTP_USER, SMTP_PASSWORD, "
                      "SMTP_FROM env vars (Gmail: use a free App Password). "
                      "Optional ALR_FEEDBACK_EMAIL receives feedback notices. "
                      "Until set, welcome/feedback emails are honestly off; "
                      "accounts and feedback still work in-app.")}


@router.post("/api/v125/email/test")
def email_test_v125(request: Request):
    from backend.p0 import session_user
    u = session_user(request)
    if not u or u["role"] != "admin":
        raise HTTPException(403, "Admin only")
    if not smtp_configured():
        return {"ok": False, "status": "not configured",
                "setup": email_status_v125(request)["setup"]}
    to = (u.get("email") or "").strip() or os.environ.get("ALR_FEEDBACK_EMAIL", "").strip()
    if not to:
        return {"ok": False, "status": "admin has no email saved and "
                "ALR_FEEDBACK_EMAIL is unset — add your email in Settings first"}
    ok, detail = send_email(to, "AI LIFE RESCUE email test",
                            "SMTP is working. Welcome and feedback emails will now send.")
    return {"ok": ok, "status": detail, "to": to}


class FeedbackIn(BaseModel):
    message: str


@router.post("/api/v125/feedback")
def feedback(body: FeedbackIn, request: Request):
    from backend.p0 import session_user
    u = session_user(request)
    if not u:
        raise HTTPException(401, "Login required")
    msg = body.message.strip()
    if not (3 <= len(msg) <= 4000):
        raise HTTPException(400, "Feedback: 3-4000 characters")
    ensure_tables()
    fid = uuid.uuid4().hex[:12]
    c = db()
    c.execute("INSERT INTO feedback VALUES(?,?,?,?)", (fid, u["id"], msg, now()))
    c.commit(); c.close()
    dest = os.environ.get("ALR_FEEDBACK_EMAIL", "").strip()
    emailed = bool(dest) and send_email_async(
        dest, "AI LIFE RESCUE feedback", f"From {u['username']}:\n\n{msg}")
    return {"ok": True, "id": fid, "email_notification": emailed,
            "note": ("Saved. Emailed to the owner." if emailed else
                     "Saved in-app. Email notification is off until SMTP + "
                     "ALR_FEEDBACK_EMAIL are configured.")}


@router.get("/api/v125/feedback")
def feedback_list(request: Request):
    from backend.p0 import session_user
    u = session_user(request)
    if not u or u["role"] != "admin":
        raise HTTPException(403, "Admin only")
    ensure_tables()
    c = db()
    rows = [dict(r) for r in c.execute(
        "SELECT f.id,f.message,f.created,u.username FROM feedback f "
        "LEFT JOIN users u ON u.id=f.user_id ORDER BY f.created DESC LIMIT 100")]
    c.close()
    return {"feedback": rows}


# ---------------------------------------------------------------- AI image
# v12.5.1 fallback chain (all free, no key; verified live from VM
# 2026-12-13): OVHcloud SDXL anonymous -> Pollinations turbo -> sana.
# Pollinations flux/default returned 503/402 anonymous (1 image/45s/IP
# free limit), so flux is no longer promised. OVH anonymous is
# ~2 req/min/IP/model and can 429; Pollinations can 402/503. Every
# failure falls through; final error lists what was tried. Never fake.
IMAGE_MODELS = ["auto", "flux", "turbo"]
IMAGE_PROVIDERS = [
    {"id": "ovh-sdxl", "name": "OVHcloud Stable Diffusion XL (free, no key)"},
    {"id": "pollinations-turbo", "name": "Pollinations turbo (free, no key)"},
    {"id": "pollinations-sana", "name": "Pollinations sana (free, no key)"},
]
IMAGE_NOTE = ("Free AI image, no key, best-effort fallback chain: "
              "OVHcloud SDXL -> Pollinations turbo/sana. Prompts are sent "
              "to the provider that answers; generation can be slow or "
              "rate-limited (OVH ~2/min/IP, Pollinations 1 image/45s/IP) "
              "and availability is not guaranteed. A provider that "
              "rate-limits us is rested (cooldown/backoff) instead of "
              "being hammered, and repeating the same prompt within an "
              "hour returns your cached image with no provider call. "
              "Local PIL art remains available offline and is labelled "
              "as not AI diffusion.")

# Provider cooldown/backoff state (27 Dec: all providers 429/402 and
# every retry hammered them again). A provider rests after a
# Retry-After response, or after 2 consecutive 429/402/503 failures;
# success clears it. In-memory only — a restart forgets it, honestly.
_IMAGE_STATE = {}   # provider_id -> {fails, down_until, last_error}
_IMAGE_LOCK = threading.Lock()
_IMAGE_CACHE = {}   # (user, prompt, w, h, model) -> (expiry, result dict)
_IMAGE_CACHE_TTL = 3600
_COOLDOWN_S = {429: 60, 402: 120, 503: 45, 502: 30}


class _ImageProviderError(RuntimeError):
    def __init__(self, message, status=None, retry_after=None):
        super().__init__(message)
        self.status = status
        self.retry_after = retry_after


def _retry_after_s(headers):
    raw = ""
    try:
        raw = (headers or {}).get("retry-after") or (headers or {}).get("Retry-After") or ""
    except Exception:
        return None
    raw = str(raw).strip()
    if raw.isdigit():
        return max(1, min(int(raw), 300))
    try:
        from email.utils import parsedate_to_datetime
        dt = parsedate_to_datetime(raw)
        if dt:
            return max(1, min(int(dt.timestamp() - time.time()), 300))
    except Exception:
        pass
    return None


def _image_cooldown_left(provider_id):
    with _IMAGE_LOCK:
        st = _IMAGE_STATE.get(provider_id) or {}
        return max(0, int(st.get("down_until", 0) - time.time())), st.get("last_error", "")


def _image_record(provider_id, error=None):
    with _IMAGE_LOCK:
        if error is None:
            _IMAGE_STATE.pop(provider_id, None)
            return
        st = _IMAGE_STATE.setdefault(
            provider_id, {"fails": 0, "down_until": 0, "last_error": ""})
        st["fails"] += 1
        st["last_error"] = str(error)[:120]
        status = getattr(error, "status", None)
        retry_after = getattr(error, "retry_after", None)
        if retry_after:
            st["down_until"] = time.time() + retry_after
        elif status in _COOLDOWN_S and st["fails"] >= 2:
            st["down_until"] = time.time() + _COOLDOWN_S[status] * min(st["fails"] - 1, 3)


def _reset_image_provider_state():
    with _IMAGE_LOCK:
        _IMAGE_STATE.clear()
        _IMAGE_CACHE.clear()
OVH_IMAGE_URL = ("https://oai.endpoints.kepler.ai.cloud.ovh.net/v1"
                 "/images/generations")
OVH_IMAGE_MODEL = os.environ.get("OVH_IMAGE_MODEL",
                                 "stable-diffusion-xl-base-v10")


@router.get("/api/studio/image-ai/status")
def image_ai_status():
    providers = []
    for x in IMAGE_PROVIDERS:
        left, last = _image_cooldown_left(x["id"])
        providers.append({**x, "cooling_down": left > 0,
                          "cooldown_seconds_left": left,
                          "last_error": last or None})
    return {"available": os.environ.get("ALR_IMAGE_AI", "1") != "0",
            "provider": " -> ".join(x["name"] for x in IMAGE_PROVIDERS),
            "providers": providers,
            "cached_prompts": len(_IMAGE_CACHE),
            "models": IMAGE_MODELS, "note": IMAGE_NOTE}


class AiImageIn(BaseModel):
    prompt: str
    width: int = 1024
    height: int = 1024
    model: str = "auto"


def _valid_image(content, ctype):
    if not content or len(content) < 1000 or len(content) > 12 * 1024 * 1024:
        return False
    if content[:8] == b"\x89PNG\r\n\x1a\n":
        return True
    if content[:3] == b"\xff\xd8\xff":
        return True
    return bool(ctype and ctype.startswith("image/")
                and content[:4] == b"RIFF")


def _fetch_ovh_image(prompt, width, height):
    size = f"{width}x{height}"
    r = requests.post(OVH_IMAGE_URL, timeout=120, json={
        "model": OVH_IMAGE_MODEL, "prompt": prompt[:500], "n": 1,
        "size": size, "response_format": "b64_json"})
    if not r.ok:
        raise _ImageProviderError(f"OVH SDXL {r.status_code}",
                                  status=r.status_code,
                                  retry_after=_retry_after_s(r.headers))
    data = (r.json().get("data") or [{}])[0]
    b64 = data.get("b64_json") or ""
    if not b64:
        raise RuntimeError("OVH SDXL returned no image data")
    content = base64.b64decode(b64)
    if not _valid_image(content, "image/png"):
        raise RuntimeError("OVH SDXL returned invalid image")
    return content, "image/png", "OVHcloud SDXL AI image (free, no key)"


def _fetch_pollinations_image(prompt, width, height, model):
    # Deterministic seed: same prompt+size+model -> same URL, so the
    # provider/CDN cache can answer instead of a fresh rate-limited
    # generation (a random seed defeated that cache every time).
    seed = int(hashlib.sha256(
        f"{prompt}|{width}x{height}|{model}".encode()).hexdigest()[:8], 16) % 1_000_000
    url = (f"https://image.pollinations.ai/prompt/{quote(prompt[:500])}"
           f"?width={width}&height={height}&model={model}&nologo=true"
           f"&seed={seed}")
    r = requests.get(url, timeout=90)
    if not r.ok:
        raise _ImageProviderError(f"Pollinations {model} {r.status_code}",
                                  status=r.status_code,
                                  retry_after=_retry_after_s(r.headers))
    ctype = r.headers.get("content-type", "")
    if not _valid_image(r.content, ctype):
        raise RuntimeError(f"Pollinations {model} returned no image")
    return (r.content, ctype or "image/jpeg",
            f"Pollinations AI image ({model}, free, no key)")


def _fetch_ai_image(prompt, width, height, model="auto"):
    """Returns (content, ctype, engine). Chain order depends on the
    requested style; 'flux' is kept as a legacy alias for best-available
    (Pollinations flux itself is 503 anonymous, never promised)."""
    ovh = ("ovh-sdxl", lambda: _fetch_ovh_image(prompt, width, height))
    turbo = ("pollinations-turbo",
             lambda: _fetch_pollinations_image(prompt, width, height, "turbo"))
    sana = ("pollinations-sana",
            lambda: _fetch_pollinations_image(prompt, width, height, "sana"))
    attempts = [turbo, ovh, sana] if model == "turbo" else [ovh, turbo, sana]
    errors, retry_in = [], 0
    for provider_id, attempt in attempts:
        left, last = _image_cooldown_left(provider_id)
        if left > 0:
            # Resting after 429/402/503: do not hammer it again.
            errors.append(f"{last or provider_id} (cooling down, retry in {left}s)")
            retry_in = max(retry_in, left)
            continue
        try:
            result = attempt()
        except Exception as e:  # provider down/limited -> next in chain
            _image_record(provider_id, e)
            errors.append(str(e)[:120])
            if getattr(e, "retry_after", None):
                retry_in = max(retry_in, e.retry_after)
            continue
        _image_record(provider_id)  # success clears cooldown/failures
        return result
    wait = f" Wait about {retry_in}s and retry" if retry_in else " Wait a minute and retry"
    raise HTTPException(
        502, "All free AI image providers are busy/limited right now ("
        + "; ".join(errors) + ")." + wait + ", or use "
        "local art (offline).")


@router.post("/api/studio/image-ai")
def studio_image_ai(body: AiImageIn, request: Request):
    if os.environ.get("ALR_IMAGE_AI", "1") == "0":
        raise HTTPException(503, "AI image generation is disabled (ALR_IMAGE_AI=0)")
    prompt = body.prompt.strip()
    if not (3 <= len(prompt) <= 500):
        raise HTTPException(400, "আগে ছবির বর্ণনা লিখুন (৩–৫০০ অক্ষর)।")
    if body.model not in IMAGE_MODELS:
        raise HTTPException(400, f"model must be one of {IMAGE_MODELS}")
    if not (256 <= body.width <= 1536 and 256 <= body.height <= 1536):
        raise HTTPException(400, "width/height 256-1536")
    from backend.p0 import rate_limited, session_user
    u = session_user(request)
    cache_key = (u["id"] if u else "anon", " ".join(prompt.lower().split()),
                 body.width, body.height, body.model)
    with _IMAGE_LOCK:
        hit = _IMAGE_CACHE.get(cache_key)
        if hit and hit[0] <= time.time():
            _IMAGE_CACHE.pop(cache_key, None)
            hit = None
    if hit and (FILES_DIR / hit[1]["path"]).exists():
        # Same prompt again (double-click / retry): serve the cached
        # image, no provider call, no rate-limit burn.
        return {**hit[1], "cached": True,
                "engine": hit[1]["engine"] + " (cached — same prompt, no provider call)"}
    if rate_limited(f"image-ai:{u['id'] if u else 'anon'}", 20, 3600):
        raise HTTPException(429, "Image limit: 20/hour. Free provider protection.")
    content, ctype, engine = _fetch_ai_image(prompt, body.width, body.height, body.model)
    ext = ".png" if "png" in ctype else ".jpg"
    gid = uuid.uuid4().hex[:12]
    rel = f"studio/ai-image-{gid}{ext}"
    f = FILES_DIR / rel
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_bytes(content)
    try:
        from backend.hardening import uid as _uid
        c = db()
        c.execute("INSERT INTO generations(id,kind,prompt,enhanced,path,engine,created,user_id) "
                  "VALUES(?,?,?,?,?,?,?,?)",
                  (gid, "image", prompt, prompt, rel, engine, now(), _uid()))
        c.commit(); c.close()
    except Exception:
        pass  # history is best-effort; the image file is the deliverable
    result = {"ok": True, "id": gid, "path": rel,
              "download": f"/api/files/download?path={rel}",
              "engine": engine, "note": IMAGE_NOTE, "cached": False}
    with _IMAGE_LOCK:
        if len(_IMAGE_CACHE) >= 20:
            _IMAGE_CACHE.pop(next(iter(_IMAGE_CACHE)), None)
        _IMAGE_CACHE[cache_key] = (time.time() + _IMAGE_CACHE_TTL, result)
    return result


# ---------------------------------------------------------------- PWA / TWA
@router.get("/manifest.webmanifest")
def manifest():
    f = FRONTEND / "manifest.webmanifest"
    if not f.exists():
        raise HTTPException(404, "manifest missing")
    return FileResponse(f, media_type="application/manifest+json")


@router.get("/sw.js")
def service_worker():
    f = FRONTEND / "sw.js"
    if not f.exists():
        raise HTTPException(404, "service worker missing")
    return FileResponse(f, media_type="application/javascript",
                        headers={"Service-Worker-Allowed": "/",
                                 "Cache-Control": "no-cache"})


@router.get("/.well-known/assetlinks.json")
def assetlinks():
    pkg = os.environ.get("ALR_ANDROID_PACKAGE", "").strip()
    sha = os.environ.get("ALR_ANDROID_SHA256", "").strip()
    if not pkg or not sha:
        raise HTTPException(404, "Android TWA not configured: set "
                            "ALR_ANDROID_PACKAGE and ALR_ANDROID_SHA256 "
                            "(see PLAY_STORE_TWA.md)")
    return JSONResponse([{
        "relation": ["delegate_permission/common.handle_all_urls"],
        "target": {"namespace": "android_app", "package_name": pkg,
                   "sha256_cert_fingerprints": [sha]}}])


@router.get("/api/v125/features")
def features_status(request: Request):
    return {
        "version": "12.7.0",
        "oauth": {p: oauth_configured(p) for p in PROVIDERS},
        "email_notifications": smtp_configured(),
        "ai_image": os.environ.get("ALR_IMAGE_AI", "1") != "0",
        "voice_chat": "browser SpeechRecognition + speechSynthesis (Chrome/Edge; graceful unsupported message)",
        "pwa": (FRONTEND / "manifest.webmanifest").exists(),
        "android_twa": bool(os.environ.get("ALR_ANDROID_PACKAGE")),
        "payments": "NOT activated (no charging without owner approval)",
    }
