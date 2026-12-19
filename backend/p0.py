"""AI LIFE RESCUE P0: local auth, CSRF/headers/rate-limit helpers,
emergency resources + contacts, scheduled auto-backup + restore drill.
Zero cost, stdlib crypto (PBKDF2-HMAC-SHA256), no deploy/exposure.
"""
import hashlib, hmac, os, re, secrets, sqlite3, threading, time, uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = Path(os.environ.get("ALR_DB", ROOT / "ai_life_rescue.db"))
FILES_DIR = ROOT / "workspace_files"
SESSION_COOKIE = "alr_session"
CSRF_COOKIE = "alr_csrf"
SESSION_DAYS = 7
PBKDF2_ITERATIONS = 600_000
LOGIN_LIMIT = int(os.environ.get("ALR_LOGIN_LIMIT", "10"))
LOGIN_WINDOW = int(os.environ.get("ALR_LOGIN_WINDOW_SEC", "300"))
API_LIMIT = int(os.environ.get("ALR_API_LIMIT", "600"))
API_WINDOW = 60
BACKUP_INTERVAL = int(os.environ.get("ALR_BACKUP_INTERVAL_SEC", "3600"))
BACKUP_KEEP = int(os.environ.get("ALR_BACKUP_KEEP", "10"))

router = APIRouter(tags=["p0"])

def db():
    conn = sqlite3.connect(DB_PATH, timeout=30)
    conn.execute("PRAGMA journal_mode=WAL"); conn.execute("PRAGMA busy_timeout=30000")
    conn.execute("PRAGMA foreign_keys=ON"); conn.execute("PRAGMA synchronous=FULL")
    conn.row_factory = sqlite3.Row
    return conn

def now():
    return datetime.now(timezone.utc).isoformat()

def init_p0():
    FILES_DIR.mkdir(exist_ok=True)
    c = db()
    c.executescript("""
    CREATE TABLE IF NOT EXISTS users(id TEXT PRIMARY KEY, username TEXT UNIQUE COLLATE NOCASE,
      pw_hash TEXT, role TEXT, created TEXT, email TEXT);
    CREATE TABLE IF NOT EXISTS sessions(token_hash TEXT PRIMARY KEY, user_id TEXT,
      csrf TEXT, expires TEXT, created TEXT);
    CREATE TABLE IF NOT EXISTS emergency_contacts(id TEXT PRIMARY KEY, name TEXT,
      phone TEXT, relation TEXT, notes TEXT, created TEXT);
    """)
    # v12.3 migration: email column on pre-existing DBs (existing users
    # keep working with email NULL; they can add one in Settings).
    cols = [r[1] for r in c.execute("PRAGMA table_info(users)")]
    if "email" not in cols:
        c.execute("ALTER TABLE users ADD COLUMN email TEXT")
    c.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_users_email "
              "ON users(email COLLATE NOCASE) WHERE email IS NOT NULL AND email<>''")
    c.commit(); c.close()

def normalize_email(raw):
    """Validated lower-case email, '' if blank; raises ValueError if bad."""
    email = (raw or "").strip().lower()
    if not email:
        return ""
    if len(email) > 254 or not re.fullmatch(
            r"[a-z0-9.!#$%&'*+/=?^_`{|}~-]+@[a-z0-9-]+(\.[a-z0-9-]+)+", email):
        raise ValueError("Enter a valid email address")
    return email

# ---------- passwords / sessions ----------
def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, PBKDF2_ITERATIONS)
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt.hex()}${dk.hex()}"

def verify_password(password: str, stored: str) -> bool:
    try:
        algo, iters, salt_hex, hash_hex = stored.split("$")
        if algo != "pbkdf2_sha256":
            return False
        dk = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt_hex), int(iters))
        return hmac.compare_digest(dk.hex(), hash_hex)
    except Exception:
        return False

# Precomputed-format dummy hash for constant-work login failures.
_DUMMY_PW_HASH = ("pbkdf2_sha256$600000$" + "00" * 16 + "$" + "00" * 32)

def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()

def create_session(user_id: str):
    token = secrets.token_urlsafe(32)
    csrf = secrets.token_urlsafe(32)
    expires = (datetime.now(timezone.utc) + timedelta(days=SESSION_DAYS)).isoformat()
    c = db()
    c.execute("INSERT INTO sessions VALUES(?,?,?,?,?)", (_token_hash(token), user_id, csrf, expires, now()))
    c.commit(); c.close()
    return token, csrf

def session_user(request: Request):
    token = request.cookies.get(SESSION_COOKIE)
    if not token:
        return None
    c = db()
    row = c.execute(
        "SELECT u.id,u.username,u.role,u.email,s.csrf,s.expires FROM sessions s JOIN users u ON u.id=s.user_id "
        "WHERE s.token_hash=?", (_token_hash(token),)).fetchone()
    c.close()
    if not row or row["expires"] <= now():
        if row:
            c = db(); c.execute("DELETE FROM sessions WHERE token_hash=?", (_token_hash(token),))
            c.commit(); c.close()
        return None
    return dict(row)

def user_count() -> int:
    c = db(); n = c.execute("SELECT COUNT(*) n FROM users").fetchone()["n"]; c.close(); return n

def _set_auth_cookies(resp: JSONResponse, token: str, csrf: str, request=None):
    _host = (request.headers.get("host", "") if request is not None else "").lower().split(":")[0]
    # Public tunnel = HTTPS only, so cookies get the Secure flag there too.
    secure = (os.environ.get("ALR_COOKIE_SECURE", "") == "1"
              or os.environ.get("ALR_ENV", "") == "production"
              or _host.endswith(".trycloudflare.com"))
    resp.set_cookie(SESSION_COOKIE, token, max_age=SESSION_DAYS * 86400, httponly=True,
                    samesite="lax", path="/", secure=secure)
    # CSRF cookie is readable by the SPA (double-submit); the session cookie stays httpOnly.
    resp.set_cookie(CSRF_COOKIE, csrf, max_age=SESSION_DAYS * 86400, httponly=False,
                    samesite="lax", path="/", secure=secure)
    return resp

# ---------- rate limiting (persistent in DB: survives restarts) ----------
_hits_lock = threading.Lock()
def _ensure_rate_table(c):
    c.execute("CREATE TABLE IF NOT EXISTS rate_buckets(key TEXT, window_start INTEGER, "
              "count INTEGER, PRIMARY KEY(key, window_start))")
def rate_limited(key: str, limit: int, window: int) -> bool:
    """Fixed-window counter in SQLite, atomic increment. Restart does not
    reset limits. Keys are hashed so IPs/usernames are not stored raw."""
    bucket = int(time.time() // window) * window
    hkey = hashlib.sha256(key.encode()).hexdigest()
    with _hits_lock:
        c = db(); _ensure_rate_table(c)
        c.execute("INSERT INTO rate_buckets VALUES(?,?,1) ON CONFLICT(key,window_start) "
                  "DO UPDATE SET count=count+1", (hkey, bucket))
        n = c.execute("SELECT count FROM rate_buckets WHERE key=? AND window_start=?",
                      (hkey, bucket)).fetchone()[0]
        if n % 50 == 0:  # opportunistic cleanup of old buckets
            c.execute("DELETE FROM rate_buckets WHERE window_start < ?", (bucket - 86400,))
        c.commit(); c.close()
    return n > limit
def reset_rate_limits():
    with _hits_lock:
        c = db(); _ensure_rate_table(c); c.execute("DELETE FROM rate_buckets")
        c.commit(); c.close()

# ---------- auth endpoints ----------
class AuthIn(BaseModel):
    username: str
    password: str
    invite_token: str = ""
    email: str = ""

@router.get("/api/auth/status")
def auth_status(request: Request):
    u = session_user(request)
    return {"authenticated": bool(u),
            "user": {"username": u["username"], "role": u["role"],
                     "email": u.get("email") or "",
                     "email_missing": not (u.get("email") or "")} if u else None,
            "setup_required": user_count() == 0,
            "public_registration": public_registration_enabled(),
            "csrf_token": u["csrf"] if u else None}

def public_registration_enabled() -> bool:
    """Open registration (v12.1). Owner kill-switch: set
    ALR_PUBLIC_REGISTRATION=0 to return to invite-only instantly."""
    return os.environ.get("ALR_PUBLIC_REGISTRATION", "1") != "0"

def owner_username() -> str:
    """Username allowed to claim the first (admin) account after a fresh
    DB. Set ALR_OWNER_USERNAME in the host env (never in code: the repo
    is public). Unset = first-account setup stays locked (fail-safe),
    so a stranger can never win the first-admin race on a public URL."""
    return os.environ.get("ALR_OWNER_USERNAME", "").strip().lower()

RESERVED_USERNAMES = {"admin", "administrator", "root", "system", "support",
                      "ai-life-rescue", "ailiferescue", "owner", "moderator"}

@router.post("/api/auth/register")
def register(body: AuthIn, request: Request):
    ip = request.client.host if request.client else "?"
    if rate_limited(f"register:{ip}", LOGIN_LIMIT, LOGIN_WINDOW):
        raise HTTPException(429, "Too many attempts. Wait a few minutes and retry.")
    username = body.username.strip()
    try:
        email = normalize_email(body.email)
    except ValueError as e:
        raise HTTPException(400, str(e))
    if not re.fullmatch(r"[A-Za-z0-9_.\-]{3,32}", username):
        raise HTTPException(400, "Username: 3-32 letters/numbers/._- only")
    if len(body.password) < 8:
        raise HTTPException(400, "Password must be at least 8 characters")
    if len(body.password) > 256:
        raise HTTPException(400, "Password too long (max 256 characters)")
    c = db(); c.execute("BEGIN IMMEDIATE")  # serialize first-admin + invite use
    if c.execute("SELECT 1 FROM users WHERE username=? COLLATE NOCASE", (username,)).fetchone():
        c.close(); raise HTTPException(409, "Username already exists. Log in instead.")
    if email and c.execute("SELECT 1 FROM users WHERE email=? COLLATE NOCASE", (email,)).fetchone():
        c.close(); raise HTTPException(409, "That email is already registered. Log in instead.")
    invite = None
    n_users = c.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    if n_users == 0 and username.lower() != owner_username():
        # First account becomes admin: owner-only claim, no race.
        c.close(); raise HTTPException(403, "Setup is reserved for the owner. Registration opens after owner setup.")
    if n_users > 0 and (username.lower() in RESERVED_USERNAMES
                        or (owner_username() and username.lower() == owner_username())):
        c.close(); raise HTTPException(400, "That username is reserved. Choose another.")
    if n_users > 0 and body.invite_token:
        # Optional invitation still honoured (can carry a role); a bogus or
        # expired token is rejected rather than silently ignored.
        from backend.hardening import _hash_token
        invite = c.execute("SELECT * FROM invitations WHERE token_hash=? AND used_by IS NULL",
                           (_hash_token(body.invite_token),)).fetchone()
        if not invite or invite["expires"] <= now():
            c.close(); raise HTTPException(403, "Invitation token is invalid or expired. Register without it, or ask the admin for a new one.")
    elif n_users > 0 and not public_registration_enabled():
        c.close(); raise HTTPException(403, "Registration is invite-only. Ask the admin for an invitation token.")
    role = "admin" if n_users == 0 else (invite["role"] if invite else "user")
    uid = uuid.uuid4().hex[:12]
    c.execute("INSERT INTO users(id,username,pw_hash,role,created,email) VALUES(?,?,?,?,?,?)", (uid, username, hash_password(body.password), role, now(), email or None))
    if invite:
        c.execute("UPDATE invitations SET used_by=? WHERE id=?", (uid, invite["id"]))
    c.commit(); c.close()
    # Auto-grant 2-month early access while seats remain (else free plan).
    plan = None
    try:
        from backend.v120 import _ensure_subscription
        plan = _ensure_subscription(uid)["plan"]
    except Exception:
        plan = None  # registration must not fail on plan bookkeeping
    if email:
        try:
            from backend.v125 import notify_welcome
            notify_welcome(email, username)  # no-op unless SMTP configured
        except Exception:
            pass
    token, csrf = create_session(uid)
    return _set_auth_cookies(JSONResponse({"ok": True, "username": username, "role": role,
                                           "email": email, "plan": plan, "csrf_token": csrf}), token, csrf, request)

class EmailIn(BaseModel):
    email: str

@router.post("/api/auth/email")
def set_own_email(body: EmailIn, request: Request):
    """Add/update own email (existing users without one; Settings prompt).
    Stored in the app DB; only the admin Users list can see all emails."""
    u = session_user(request)
    if not u:
        raise HTTPException(401, "Login required")
    try:
        email = normalize_email(body.email)
    except ValueError as e:
        raise HTTPException(400, str(e))
    if not email:
        raise HTTPException(400, "Enter a valid email address")
    c = db(); c.execute("BEGIN IMMEDIATE")
    if c.execute("SELECT 1 FROM users WHERE email=? COLLATE NOCASE AND id<>?",
                 (email, u["id"])).fetchone():
        c.close(); raise HTTPException(409, "That email is already registered to another account.")
    c.execute("UPDATE users SET email=? WHERE id=?", (email, u["id"]))
    c.commit(); c.close()
    return {"ok": True, "email": email}

@router.post("/api/auth/login")
def login(body: AuthIn, request: Request):
    ip = request.client.host if request.client else "?"
    if rate_limited(f"login:{ip}:{body.username.strip().lower()}", LOGIN_LIMIT, LOGIN_WINDOW):
        from backend.hardening import audit; audit("login_rate_limited", body.username.strip()[:64])
        raise HTTPException(429, "Too many login attempts. Wait a few minutes and retry.")
    c = db()
    u = c.execute("SELECT * FROM users WHERE username=? COLLATE NOCASE", (body.username.strip(),)).fetchone()
    c.close()
    # Constant-work login: unknown users still pay PBKDF2 cost (no timing
    # username enumeration); over-long passwords rejected before hashing.
    _stored = u["pw_hash"] if u else _DUMMY_PW_HASH
    _pw_ok = len(body.password) <= 256 and verify_password(body.password, _stored)
    if not u or not _pw_ok:
        # Audit for monitoring: username only, never the password.
        from backend.hardening import audit; audit("login_failed", body.username.strip()[:64])
        raise HTTPException(401, "Invalid username or password")
    token, csrf = create_session(u["id"])
    return _set_auth_cookies(JSONResponse({"ok": True, "username": u["username"], "role": u["role"], "csrf_token": csrf}), token, csrf, request)

@router.post("/api/auth/logout")
def logout(request: Request):
    token = request.cookies.get(SESSION_COOKIE)
    if token:
        c = db(); c.execute("DELETE FROM sessions WHERE token_hash=?", (_token_hash(token),)); c.commit(); c.close()
    resp = JSONResponse({"ok": True})
    resp.delete_cookie(SESSION_COOKIE, path="/")
    resp.delete_cookie(CSRF_COOKIE, path="/")
    return resp

# ---------- Emergency (safety-first; app never contacts services) ----------
EMERGENCY = {
    "country": "Bangladesh",
    "last_verified": "2026-12-12",
    "disclaimer": ("AI LIFE RESCUE cannot call or contact emergency services for you. "
                   "In immediate danger, call 999 yourself or ask someone nearby to call. "
                   "Numbers can change — if one does not answer, call 999."),
    "resources": [
        {"name": "National Emergency Service (police / fire / ambulance)", "number": "999",
         "hours": "24/7", "cost": "free", "tel": "tel:999"},
        {"name": "Shastho Batayon — national health advice (DGHS)", "number": "16263",
         "hours": "24/7", "cost": "local call rate may apply", "tel": "tel:16263"},
        {"name": "National Helpline — violence against women & children", "number": "109",
         "hours": "24/7", "cost": "free", "tel": "tel:109"},
        {"name": "Child Helpline", "number": "1098",
         "hours": "24/7", "cost": "free", "tel": "tel:1098"},
        {"name": "Kaan Pete Roi — emotional support & suicide prevention", "number": "09612-119911",
         "hours": "Daily 3pm-3am (not 24/7)", "cost": "normal call charges apply", "tel": "tel:+8809612119911"},
    ],
    "sources": [
        "https://healthindex.bd/en/emergency",
        "https://www.therapyroute.com/article/suicide-hotlines-and-crisis-lines-in-bangladesh-by-therapyroute",
        "https://www.mantraminds.com/international/bangladesh/local-support/",
    ],
    "first_aid_general": [
        "Call 999 first in any life-threatening emergency; follow the operator's instructions.",
        "Severe bleeding: press firmly on the wound with a clean cloth and keep pressure until help arrives.",
        "Burns: cool under clean running water; do not apply oils/pastes; seek medical care for large/deep burns.",
        "Choking (adult, cannot breathe/speak): encourage coughing; if it fails, trained back blows/abdominal thrusts — get trained, call 999.",
        "Unresponsive + not breathing normally: call 999, start CPR if trained, send someone for an AED if available.",
        "Poisoning: call 999 or 16263; do not induce vomiting unless a professional tells you to.",
        "This is general information only, not medical advice or diagnosis. When unsure, call 999 / 16263.",
    ],
    "crisis_support": [
        "If you might hurt yourself or cannot stay safe: call 999 now or go to the nearest hospital emergency department.",
        "To talk to someone: Kaan Pete Roi 09612-119911, daily 3pm-3am (not 24/7). Outside those hours call 999.",
        "Tell a trusted person near you and stay with people if you can. You deserve support; professional help matters.",
        "This app is not a counsellor and cannot assess risk. It will never pretend to have contacted anyone for you.",
    ],
}

@router.get("/api/emergency/resources")
def emergency_resources():
    return EMERGENCY

class ContactIn(BaseModel):
    name: str
    phone: str
    relation: str = ""
    notes: str = ""

@router.get("/api/emergency/contacts")
def list_contacts(request: Request):
    from backend.hardening import uid as _uid
    c = db(); rows = [dict(r) for r in c.execute("SELECT * FROM emergency_contacts WHERE user_id=? ORDER BY created", (_uid(),))]; c.close()
    return {"contacts": rows, "note": "Stored only in your local database. The app never calls them for you."}

@router.post("/api/emergency/contacts")
def add_contact(body: ContactIn, request: Request):
    from backend.hardening import uid as _uid
    if not body.name.strip() or not re.fullmatch(r"[+0-9][0-9 \-]{2,19}", body.phone.strip()):
        raise HTTPException(400, "Name and a valid phone number are required")
    cid = uuid.uuid4().hex[:12]; c = db()
    c.execute("INSERT INTO emergency_contacts(id,name,phone,relation,notes,created,user_id) VALUES(?,?,?,?,?,?,?)",
              (cid, body.name.strip(), body.phone.strip(), body.relation, body.notes, now(), _uid()))
    c.commit(); c.close(); return {"ok": True, "id": cid}

@router.delete("/api/emergency/contacts/{cid}")
def delete_contact(cid: str, request: Request, confirm: bool = False):
    from backend.hardening import uid as _uid
    if not confirm:
        raise HTTPException(400, "Sensitive action: pass ?confirm=true")
    c = db(); cur = c.execute("DELETE FROM emergency_contacts WHERE id=? AND user_id=?", (cid, _uid()))
    deleted = cur.rowcount; c.commit(); c.close()
    if not deleted:
        raise HTTPException(404, "Contact not found — it may already be deleted. Refresh the Emergency page.")
    return {"ok": True, "deleted": deleted}

# ---------- Auto-backup + restore drill ----------
def _backup_dir() -> Path:
    from backend.hardening import get_backup_dir
    return get_backup_dir()

def make_backup(prefix="auto-backup") -> Path:
    f = _backup_dir() / f"{prefix}-{datetime.now().strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:6]}.db"
    from backend.hardening import make_db_backup
    make_db_backup(f)
    return f

def _prune_backups():
    files = sorted(_backup_dir().glob("auto-backup-*.db"), key=lambda p: p.stat().st_mtime, reverse=True)
    for old in files[BACKUP_KEEP:]:
        try: old.unlink()
        except OSError: pass

def run_auto_backup(force=False):
    c = db()
    c.execute("CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY,value TEXT)")
    row = c.execute("SELECT value FROM settings WHERE key='last_auto_backup'").fetchone()
    last = float(row["value"]) if row else 0
    if not force and time.time() - last < BACKUP_INTERVAL:
        c.close(); return {"ok": True, "skipped": True, "last_auto_backup": last, "interval_sec": BACKUP_INTERVAL}
    f = make_backup()
    c.execute("INSERT INTO settings VALUES('last_auto_backup',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
              (str(time.time()),))
    c.commit(); c.close(); _prune_backups()
    return {"ok": True, "skipped": False, "path": f.name, "size": f.stat().st_size,
            "interval_sec": BACKUP_INTERVAL, "keep": BACKUP_KEEP}

_backup_thread = {"thread": None, "stop": threading.Event()}

def _backup_loop():
    while not _backup_thread["stop"].is_set():
        try: run_auto_backup()
        except Exception: pass
        _backup_thread["stop"].wait(60)

def start_auto_backup():
    if os.environ.get("ALR_AUTO_BACKUP", "1") == "0":
        return
    if _backup_thread["thread"] and _backup_thread["thread"].is_alive():
        return
    t = threading.Thread(target=_backup_loop, daemon=True, name="alr-auto-backup")
    _backup_thread["thread"] = t; t.start()

@router.get("/api/backup/auto/status")
def auto_backup_status():
    c = db()
    c.execute("CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY,value TEXT)")
    row = c.execute("SELECT value FROM settings WHERE key='last_auto_backup'").fetchone(); c.close()
    files = sorted(_backup_dir().glob("auto-backup-*.db"), key=lambda p: p.stat().st_mtime, reverse=True)
    return {"enabled": os.environ.get("ALR_AUTO_BACKUP", "1") != "0",
            "thread_running": bool(_backup_thread["thread"] and _backup_thread["thread"].is_alive()),
            "interval_sec": BACKUP_INTERVAL, "keep": BACKUP_KEEP,
            "last_auto_backup_epoch": float(row["value"]) if row else None,
            "backups": [{"path": f.name, "size": f.stat().st_size} for f in files]}

@router.post("/api/backup/auto/run")
def auto_backup_run():
    from backend.hardening import require_admin; require_admin()
    return run_auto_backup(force=True)

@router.post("/api/backup/drill")
def restore_drill():
    from backend.hardening import require_admin; require_admin()
    """Backup, restore into a TEMP copy, verify integrity — live DB untouched."""
    f = make_backup("drill-backup")
    tmp = _backup_dir() / f"drill-restore-{uuid.uuid4().hex[:6]}.db"
    try:
        src = sqlite3.connect(f); dst = sqlite3.connect(tmp); src.backup(dst); dst.close(); src.close()
        c = sqlite3.connect(tmp)
        integrity = c.execute("PRAGMA integrity_check").fetchone()[0]
        tables = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")]
        counts = {t: c.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0] for t in tables}
        c.close()
        ok = integrity == "ok" and "users" in tables
        return {"ok": ok, "backup": f.name, "integrity": integrity,
                "tables": tables, "counts": counts, "live_db_touched": False}
    finally:
        try: tmp.unlink()
        except OSError: pass

init_p0()
