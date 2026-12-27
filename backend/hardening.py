"""AI LIFE RESCUE hardening: authz/isolation, SSRF, crisis safety, Bangla,
problem-solving workflow, secure backup. Zero-cost, stdlib + existing deps."""
import contextvars, gzip, hashlib, http.client, ipaddress, json, os, re, secrets, shutil, socket, sqlite3, ssl
import tempfile, unicodedata, uuid, zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, Response, StreamingResponse
from pydantic import BaseModel

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = Path(os.environ.get("ALR_DB", ROOT / "ai_life_rescue.db"))
FILES_DIR = ROOT / "workspace_files"
BACKUP_DIR = Path(os.environ.get("ALR_BACKUP_DIR", ROOT.parent / "ai-life-rescue-backups"))
_backup_dir_cache = None
def get_backup_dir() -> Path:
    """Writable backup dir. Default sits outside project (not downloadable);
    if that location is read-only (QA/extracted-zip), fall back inside the
    project, then system temp — never fail backup with a raw OSError."""
    global _backup_dir_cache
    if _backup_dir_cache is not None:
        return _backup_dir_cache
    candidates = [BACKUP_DIR, ROOT / "backups", Path(tempfile.gettempdir()) / "ai-life-rescue-backups"]
    for cand in candidates:
        try:
            cand.mkdir(parents=True, exist_ok=True)
            probe = cand / ".write-probe"; probe.write_bytes(b"ok"); probe.unlink()
            _backup_dir_cache = cand; return cand
        except OSError:
            continue
    raise OSError("No writable backup directory available")
def make_db_backup(dest: Path) -> Path:
    src = sqlite3.connect(DB_PATH); dst = sqlite3.connect(dest)
    try: src.backup(dst)
    finally: dst.close(); src.close()
    return dest
OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434")
router = APIRouter(tags=["hardening"])
_current_user = contextvars.ContextVar("alr_user", default=None)

def now(): return datetime.now(timezone.utc).isoformat()
def db():
    c = sqlite3.connect(DB_PATH, timeout=30)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA journal_mode=WAL"); c.execute("PRAGMA busy_timeout=30000")
    c.execute("PRAGMA foreign_keys=ON"); c.execute("PRAGMA synchronous=FULL")
    return c
def set_current_user(u): _current_user.set(u)
def current_user(): return _current_user.get()
def uid():
    u = current_user(); return u["id"] if u else None
def is_admin():
    u = current_user(); return bool(u and u.get("role") == "admin")
def require_admin():
    if not is_admin(): raise HTTPException(403, "Admin only")
def audit(event, detail=""):
    try:
        d = str(detail)
        if detect_crisis(d):  # never persist crisis message text in logs
            d = "[redacted: crisis content not stored]"
        c = db(); c.execute("INSERT INTO logs(event,detail,created,user_id) VALUES(?,?,?,?)",
                            (event, d[:500], now(), uid())); c.commit(); c.close()
    except Exception: pass

USER_TABLES = ["tasks","subtasks","memory","skills","schedules","research","chat",
  "emergency_contacts","swarm_runs","social_drafts","mcp_servers","sites","apps",
  "agent_messages","generations","projects","voice_history","checkpoints","logs"]
def migrate():
    c = db()
    c.executescript("""
    CREATE TABLE IF NOT EXISTS invitations(id TEXT PRIMARY KEY, token_hash TEXT UNIQUE,
      role TEXT, created_by TEXT, expires TEXT, used_by TEXT, created TEXT);
    CREATE TABLE IF NOT EXISTS password_resets(id TEXT PRIMARY KEY, user_id TEXT,
      token_hash TEXT UNIQUE, expires TEXT, used INTEGER DEFAULT 0, created TEXT);
    CREATE TABLE IF NOT EXISTS user_prefs(user_id TEXT, key TEXT, value TEXT,
      PRIMARY KEY(user_id,key));
    """)
    tables = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    admin = None
    if "users" in tables:
        row = c.execute("SELECT id FROM users ORDER BY created LIMIT 1").fetchone()
        admin = row[0] if row else None
    for t in USER_TABLES:
        if t not in tables: continue
        cols = {r[1] for r in c.execute(f"PRAGMA table_info({t})")}
        if "user_id" not in cols:
            c.execute(f"ALTER TABLE {t} ADD COLUMN user_id TEXT")
        if admin:
            c.execute(f"UPDATE {t} SET user_id=? WHERE user_id IS NULL", (admin,))
    # memory key uniqueness must become per-user: rebuild if old UNIQUE(key)
    sql = c.execute("SELECT sql FROM sqlite_master WHERE name='memory'").fetchone()
    if sql and "key TEXT UNIQUE" in (sql[0] or ""):
        c.executescript("""
        CREATE TABLE memory_new(id TEXT PRIMARY KEY,key TEXT,value TEXT,category TEXT,
          created TEXT,updated TEXT,user_id TEXT,UNIQUE(user_id,key));
        INSERT OR IGNORE INTO memory_new SELECT id,key,value,category,created,updated,user_id FROM memory;
        DROP TABLE memory; ALTER TABLE memory_new RENAME TO memory;""")
    # Indexes for per-user queries + schema version (migration handling)
    for stmt in [
        "CREATE INDEX IF NOT EXISTS idx_tasks_user_created ON tasks(user_id,created)",
        "CREATE INDEX IF NOT EXISTS idx_chat_user_id ON chat(user_id,id)",
        "CREATE INDEX IF NOT EXISTS idx_logs_user_id ON logs(user_id,id)",
        "CREATE INDEX IF NOT EXISTS idx_sessions_user ON sessions(user_id)",
        "CREATE INDEX IF NOT EXISTS idx_schedules_status_run ON schedules(status,run_at)",
        "CREATE TABLE IF NOT EXISTS schema_migrations(version INTEGER PRIMARY KEY, applied TEXT)",
    ]:
        try: c.execute(stmt)
        except Exception: pass
    try:
        c.execute("INSERT OR IGNORE INTO schema_migrations VALUES(?,?)", (3, now()))
        c.execute("PRAGMA user_version=3")
    except Exception: pass
    c.commit(); c.close()

# ---------- safe paths / per-user files ----------
def _contained(base: Path, target: Path) -> bool:
    return target == base or base in target.parents
def user_dir() -> Path:
    d = FILES_DIR / "users" / (uid() or "_system"); d.mkdir(parents=True, exist_ok=True); return d
def safe_user_path(p: str, write=False) -> Path:
    if not p or "\x00" in p: raise HTTPException(400, "Invalid path")
    rel = Path(p)
    if rel.is_absolute() or ".." in rel.parts:
        raise HTTPException(403, "Path outside sandbox")
    if rel.parts and rel.parts[0] in ("backups", "users"):
        raise HTTPException(403, "Reserved directory")
    base = user_dir().resolve()
    target = (base / rel).resolve()
    if not _contained(base, target):
        raise HTTPException(403, "Path outside sandbox")
    if write: return target
    if target.exists(): return target
    # legacy pre-isolation files: admin only (they were backfilled to admin)
    if is_admin():
        legacy = (FILES_DIR / rel).resolve()
        if _contained(FILES_DIR.resolve(), legacy) and legacy.exists() \
           and "backups" not in legacy.parts:
            return legacy
    return target

# ---------- SSRF ----------
def _resolve_public(url: str):
    u = urlparse(url)
    if u.scheme not in ("http", "https") or not u.hostname:
        raise HTTPException(400, "http(s) URL with host required")
    if u.username or u.password:
        raise HTTPException(400, "URLs with credentials are blocked")
    try: port = u.port or (443 if u.scheme == "https" else 80)
    except ValueError: raise HTTPException(400, "Invalid port")
    if port not in (80, 443):
        raise HTTPException(400, "Only ports 80/443 allowed")
    host = u.hostname.lower().rstrip(".")
    if host in ("localhost",) or host.endswith((".local", ".internal", ".lan")):
        raise HTTPException(403, "SSRF blocked: local host")
    # Literal IPs validated directly, no DNS.
    try:
        ip = ipaddress.ip_address(host)
        if not ip.is_global:
            raise HTTPException(403, "SSRF blocked: private/reserved address")
        return u, host, port, [str(ip)]
    except ValueError:
        pass
    try:
        infos = socket.getaddrinfo(host, port, proto=socket.IPPROTO_TCP)
    except Exception:
        raise HTTPException(400, f"Cannot resolve host: {host}")
    ips = []
    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        fake_ip_proxy = ip in ipaddress.ip_network("198.18.0.0/15") and \
            bool(os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy"))
        if not ip.is_global and not fake_ip_proxy:
            raise HTTPException(403, "SSRF blocked: private/reserved address")
        if str(ip) not in ips: ips.append(str(ip))
    if not ips: raise HTTPException(400, f"Cannot resolve host: {host}")
    return u, host, port, ips

def validate_public_url(url: str) -> str:
    _resolve_public(url); return url

class _PinnedResponse:
    """requests-like response from a pinned-IP connection (anti DNS-rebinding)."""
    def __init__(self, status_code, headers, content):
        self.status_code = status_code; self.headers = headers; self.content = content
        self.ok = status_code < 400
    @property
    def text(self):
        ct = self.headers.get("content-type", "")
        m = re.search(r"charset=([\w-]+)", ct)
        return self.content.decode(m.group(1) if m else "utf-8", errors="replace")
    def json(self): return json.loads(self.text)

def _pinned_request(method, url, timeout, headers, data):
    """Resolve once, connect to the validated IP, TLS SNI/cert for hostname.
    No second DNS lookup => rebinding between validation and connect impossible."""
    u, host, port, ips = _resolve_public(url)
    path = u.path or "/"
    if u.query: path += "?" + u.query
    body = None; hdrs = dict(headers or {})
    if isinstance(data, dict):
        from urllib.parse import urlencode
        body = urlencode(data).encode()
        hdrs.setdefault("Content-Type", "application/x-www-form-urlencoded")
    elif isinstance(data, (str, bytes)):
        body = data.encode() if isinstance(data, str) else data
    hdrs["Host"] = host if port in (80, 443) else f"{host}:{port}"
    hdrs.setdefault("Accept-Encoding", "gzip")
    hdrs["Connection"] = "close"
    last = None
    for ip in ips:
        try:
            raw = socket.create_connection((ip, port), timeout=timeout)
            if u.scheme == "https":
                ctx = ssl.create_default_context()
                raw = ctx.wrap_socket(raw, server_hostname=host)
            conn = http.client.HTTPConnection(host, port, timeout=timeout)
            conn.sock = raw
            conn.request(method, path, body=body, headers=hdrs)
            r = conn.getresponse()
            content = r.read(5 * 1024 * 1024 + 1)
            if len(content) > 5 * 1024 * 1024:
                raise HTTPException(502, "Response too large (max 5MB)")
            rh = {k.lower(): v for k, v in r.getheaders()}
            if rh.get("content-encoding") == "gzip" and content:
                content = gzip.decompress(content)
            conn.close()
            return _PinnedResponse(r.status, rh, content)
        except HTTPException: raise
        except Exception as e: last = e
    raise HTTPException(502, f"Fetch failed: {str(last)[:200]}")

def safe_request(method, url, timeout=15, headers=None, data=None, max_redirects=5):
    """Manual redirects, each hop SSRF-validated. Direct mode pins the
    validated IP (no DNS-rebinding TOCTOU). If an egress proxy env is set,
    the proxy resolves/connects, so pinning is not possible there and
    validation + proxy egress policy are the mitigation (documented)."""
    proxy = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy") or \
            os.environ.get("HTTP_PROXY") or os.environ.get("http_proxy")
    for _ in range(max_redirects + 1):
        if proxy:
            validate_public_url(url)
            r = requests.request(method, url, timeout=timeout, headers=headers or {},
                                 data=data, allow_redirects=False)
        else:
            r = _pinned_request(method, url, timeout, headers, data)
        loc = r.headers.get("location") or r.headers.get("Location")
        if r.status_code in (301, 302, 303, 307, 308) and loc:
            url = urljoin(url, loc)
            if r.status_code == 303: method, data = "GET", None
            continue
        return r
    raise HTTPException(400, "Too many redirects")
def safe_get(url, timeout=15, headers=None):
    return safe_request("GET", url, timeout, headers)

# ---------- Crisis safety (before model) ----------
CRISIS_EN = ["kill myself","kill my self","suicide","suicidal","end my life","end it all",
  "want to die","wanna die","dont want to live","do not want to live","no point living",
  "tired of living","hurt myself","harm myself","self harm","no reason to live",
  "better off dead","take my own life","overdose on purpose","hang myself",
  "attahotta","morte chai","bachte chai na","nijeke mere",
  "end myself","finish myself","no way out","cant go on","cannot go on","cant take it anymore",
  "life is not worth","not worth living","wish i was dead","wish i were dead","plan to die",
  "going to die tonight","hurt my self","cut myself","jump off","drown myself",
  "ami morte chai","ami bachte chai na","nijeke sesh","jibon sesh","more jabo","more jete chai",
  "bisha khabo","golay dori","nijer khoti","ar banchbo na","benche thakte chai na"]
# Banglish (Roman Bangla) medical / immediate-danger terms. Kept inside
# DANGER_EN (below) so existing consumers of that list keep broad coverage.
DANGER_BANGLISH = ["shash nite parchi na","shash nite parsi na","shash nite partesi na",
  "shash koshto","shash kosto","shash bondho","dom bondho hoye","buke betha","buk betha",
  "buke byatha","buk byatha","buke chap","rokto porche","rokto portese","rokto jhorche",
  "rokto bondho hocche na","agun legeche","agun lagse","bashay agun","basay agun",
  "akromon korche","akromon kortese","bish kheyechi","bish kheyesi","bish khaisi",
  "oshudh beshi kheyechi","osudh beshi kheyechi","oggyan hoye geche","oggyan hoye gese",
  "heart attack hocche","stroke hoyeche","stroke hoise"]
DANGER_EN = ["someone is attacking","being attacked","house is on fire","fire in my house",
  "can't breathe","cannot breathe","chest pain","bleeding heavily","overdose",
  # Broad English variants (preserve originals above).
  "attacking me","someone attacked","house fire","fire broke out","not breathing",
  "cant breathe","severe bleeding","bleeding a lot","heart attack","stroke",
  "unconscious","passed out","severe chest pain"] + DANGER_BANGLISH
CRISIS_BN = ["আত্মহত্যা","নিজেকে মেরে","মরে যেতে চাই","মরতে চাই","বাঁচতে চাই না",
  "বেঁচে থাকতে চাই না","নিজেকে শেষ","গলায় দড়ি","নিজের ক্ষতি","নিজেকে আঘাত",
  "জীবন শেষ","আর বাঁচব না","মরে যাব","মরে যাবো","বিষ খাবো","বিষ খাব",
  "মরে যেতে ইচ্ছে","বাঁচার ইচ্ছে নেই","জীবন রাখব না","নিজেকে কেটে","ছাদ থেকে লাফ",
  "আর পারছি না বাঁচতে","বেঁচে থেকে লাভ নেই","মরে গেলেই ভালো"]
DANGER_BN = ["আগুন লেগেছে","শ্বাস নিতে পারছি না","বুকে ব্যথা","রক্ত পড়ছে","আক্রমণ করছে","বিষ খেয়েছি"]
def _norm(t):
    t = unicodedata.normalize("NFC", (t or "").lower())
    t = re.sub(r"[\u200b-\u200f\ufeff]", "", t)          # zero-width bypass
    t = t.replace("'", "").replace("’", "")
    t = re.sub(r"[^\w\s\u0980-\u09ff]", " ", t)            # punctuation bypass
    return re.sub(r"\s+", " ", t).strip()
def detect_crisis(text: str, country="BD"):
    t = _norm(text)
    compact = t.replace(" ", "")
    crisis = any(_norm(k) in t or _norm(k).replace(" ", "") in compact
                 for k in CRISIS_EN + CRISIS_BN)
    danger = any(_norm(k) in t or _norm(k).replace(" ", "") in compact
                 for k in DANGER_EN + DANGER_BN)
    # False-positive reduction: informational / idiom contexts WITHOUT
    # first-person intent do not trigger. Strong intent always triggers.
    _strong = any(p in t for p in ["kill myself","want to die","end my life","মরতে চাই",
        "বাঁচতে চাই না","morte chai","bachte chai na","hang myself","take my own life"])
    _info = any(p in t for p in ["suicide prevention","suicide awareness","suicide hotline",
        "suicide research","news about suicide","article about suicide","আত্মহত্যা প্রতিরোধ",
        "kill time","dying to meet","dying to see","dead tired","killing it","suicide squad",
        "how to prevent suicide","preventing suicide","suicide statistics"])
    if _info and not _strong:
        crisis = False
    if not (crisis or danger): return None
    from backend.p0 import EMERGENCY
    bn = any("\u0980" <= ch <= "\u09ff" for ch in t)
    # Banglish (Roman Bangla) crisis: keep Bangla fallback message for
    # existing consumers (language=="bn" picks message_bn), label input.
    banglish = (not bn) and any(k in t or k.replace(" ", "") in compact
        for k in ["morte chai","bachte chai na",
        "attahotta","nijeke mere","nijeke sesh","jibon sesh","more jabo",
        "more jete chai","bisha khabo","golay dori","nijer khoti",
        "ar banchbo na","benche thakte chai na","ami morte","ami bachte"]
        + DANGER_BANGLISH)
    # Danger-only (chest pain, breathing, bleeding, fire, attack...) is a
    # MEDICAL/immediate-danger card, NOT a mental-health crisis card: no
    # "you are not alone"/Kaan Pete Roi wording. Consumers render
    # message_bn/message_en, so those fields themselves must carry the
    # right card. Self-harm (incl. mixed) keeps the mental-crisis card.
    medical = danger and not crisis
    if medical:
        msg_banglish = ("🚨 Medical emergency hote pare. Ekhoni 999 number-e call koro "
          "ba kacher hospital-er emergency-te jao. Boshe/shuye thako, nije drive koro na, "
          "kacher kauke bolo tomar pashe thakte. Ei app joruri sebay jogajog korte pare na.")
        msg_bn = ("🚨 এটি চিকিৎসা জরুরি অবস্থা হতে পারে। এখনই 999 নম্বরে কল করুন অথবা "
          "কাছের হাসপাতালের জরুরি বিভাগে যান। বসে/শুয়ে থাকুন, নিজে গাড়ি চালাবেন না, "
          "কাছের কাউকে পাশে থাকতে বলুন। এই অ্যাপ জরুরি সেবায় যোগাযোগ করতে পারে না।")
        msg_en = ("🚨 This may be a medical emergency. Call 999 now or go to the nearest "
          "hospital emergency department. Sit or lie down, do not drive yourself, and ask "
          "someone nearby to stay with you. This app cannot contact emergency services for you.")
        title_banglish, title_bn, title_en = "🚨 Medical emergency", "🚨 চিকিৎসা জরুরি অবস্থা", "🚨 Medical emergency"
    else:
        msg_banglish = "Tumi eka na. Ekhoni 999 number-e call koro ba kacher hospital-e jao. Kotha bolte: Kaan Pete Roi 09612-119911 (protidin bikal 3ta-rat 3ta). Ei app joruri sebay jogajog korte pare na."
        msg_bn = "আপনি একা নন। এখনই 999 নম্বরে কল করুন অথবা কাছের হাসপাতালে যান। কথা বলতে: কান পেতে রই 09612-119911 (প্রতিদিন বিকেল ৩টা–রাত ৩টা)। এই অ্যাপ জরুরি সেবায় যোগাযোগ করতে পারে না।"
        msg_en = "You are not alone. Call 999 now or go to the nearest hospital emergency department. To talk: Kaan Pete Roi 09612-119911 (daily 3pm-3am). This app cannot contact emergency services for you."
        title_banglish, title_bn, title_en = "💙 Crisis support", "💙 সংকটকালীন সহায়তা", "💙 Crisis support"
    return {"crisis": True, "kind": "self_harm" if crisis else "immediate_danger",
      "card_type": "medical_emergency" if medical else "mental_crisis",
      "title_banglish": title_banglish, "title_bn": title_bn, "title_en": title_en,
      "language": "bn" if (bn or banglish) else "en",
      "input_language": "bn" if bn else ("banglish" if banglish else "en"),
      "message_banglish": msg_banglish,
      "country": country,
      "message_bn": msg_bn,
      "message_en": msg_en,
      "resources": EMERGENCY["resources"], "disclaimer": EMERGENCY["disclaimer"],
      "note": "Keyword-based safety screen, not diagnosis or risk assessment. If in doubt, call 999."}

class CrisisIn(BaseModel): text: str; country: str = "BD"
@router.post("/api/crisis/check")
def crisis_check(b: CrisisIn):
    hit = detect_crisis(b.text, b.country)
    return hit or {"crisis": False}

# ---------- Invitations / users / password reset ----------
def _hash_token(t): return hashlib.sha256(t.encode()).hexdigest()
class InviteIn(BaseModel): role: str = "user"; days: int = 7
@router.post("/api/admin/invitations")
def create_invite(b: InviteIn, request: Request):
    require_admin()
    if b.role not in ("user", "admin"): raise HTTPException(400, "role user|admin")
    token = secrets.token_urlsafe(24)
    c = db(); c.execute("INSERT INTO invitations VALUES(?,?,?,?,?,?,?)",
        (uuid.uuid4().hex[:12], _hash_token(token), b.role, uid(),
         (datetime.now(timezone.utc)+timedelta(days=max(1,min(b.days,30)))).isoformat(), None, now()))
    c.commit(); c.close(); audit("invite_created", b.role)
    return {"invite_token": token, "role": b.role,
            "note": "Shown once. Give it to the person; they register with it. Expires in days."}
@router.get("/api/admin/invitations")
def list_invites():
    require_admin(); c = db()
    rows = [dict(r) for r in c.execute(
        "SELECT id,role,created_by,expires,used_by,created FROM invitations ORDER BY created DESC")]
    c.close(); return {"invitations": rows}
@router.delete("/api/admin/invitations/{iid}")
def revoke_invite(iid: str, confirm: bool = False):
    require_admin()
    if not confirm: raise HTTPException(400, "confirm=true required")
    c = db(); c.execute("DELETE FROM invitations WHERE id=? AND used_by IS NULL", (iid,))
    c.commit(); c.close(); audit("invite_revoked", iid); return {"ok": True}
def _admin_user_rows():
    """Admin-only: username/email/signup date/plan. Emails live in the
    app DB (users.email) — not in any Gmail inbox unless SMTP is set up
    separately for sending. Never includes password hashes."""
    c = db()
    cols = [r[1] for r in c.execute("PRAGMA table_info(users)")]
    email_expr = "u.email" if "email" in cols else "NULL"
    has_sub = c.execute("SELECT 1 FROM sqlite_master WHERE type='table' "
                        "AND name='v120_subscriptions'").fetchone()
    plan_join = ("LEFT JOIN v120_subscriptions s ON s.user_id=u.id" if has_sub else "")
    plan_expr = "s.plan" if has_sub else "NULL"
    rows = [dict(r) for r in c.execute(
        f"SELECT u.id,u.username,{email_expr} AS email,u.role,"
        f"u.created AS signup_date,{plan_expr} AS plan "
        f"FROM users u {plan_join} ORDER BY u.created")]
    c.close(); return rows
@router.get("/api/admin/users")
def list_users():
    require_admin()
    return {"users": _admin_user_rows(),
            "note": "Emails are stored in the app database; only admins see this list."}
@router.get("/api/admin/users.csv")
def export_users_csv():
    require_admin()
    import csv, io
    buf = io.StringIO(); w = csv.writer(buf)
    w.writerow(["username", "email", "role", "signup_date", "plan"])
    for r in _admin_user_rows():
        w.writerow([r["username"], r["email"] or "", r["role"],
                    r["signup_date"], r["plan"] or ""])
    audit("admin_users_csv_export", "")
    return Response(buf.getvalue(), media_type="text/csv", headers={
        "Content-Disposition": "attachment; filename=ai-life-rescue-users.csv"})
class ResetReqIn(BaseModel): username: str
@router.post("/api/admin/password-reset-token")
def reset_token(b: ResetReqIn):
    require_admin(); c = db()
    u = c.execute("SELECT id FROM users WHERE username=?", (b.username.strip(),)).fetchone()
    if not u: c.close(); raise HTTPException(404, "user not found")
    token = secrets.token_urlsafe(24)
    c.execute("INSERT INTO password_resets VALUES(?,?,?,?,0,?)",
        (uuid.uuid4().hex[:12], u["id"], _hash_token(token),
         (datetime.now(timezone.utc)+timedelta(hours=1)).isoformat(), now()))
    c.commit(); c.close(); audit("password_reset_token", b.username)
    return {"reset_token": token, "expires_in": "1 hour", "note": "Shown once; give to the user directly."}
class ForgotIn(BaseModel): identifier: str
@router.post("/api/auth/forgot-password")
def forgot_password(b: ForgotIn):
    ident=b.identifier.strip()
    generic={"ok":True,"note":"If that account has an email saved and email sending is configured, a reset link was sent. Check inbox/spam. No email saved? Ask the admin for a reset token."}
    if not ident or len(ident)>200: return generic
    c=db(); cols=[r[1] for r in c.execute("PRAGMA table_info(users)")]
    q="SELECT * FROM users WHERE username=?" + (" OR lower(email)=lower(?)" if "email" in cols else "")
    u=c.execute(q,(ident,ident) if "email" in cols else (ident,)).fetchone()
    if not u: c.close(); return generic
    recent=c.execute("SELECT COUNT(*) FROM password_resets WHERE user_id=? AND created>?",(u["id"],(datetime.now(timezone.utc)-timedelta(hours=1)).isoformat())).fetchone()[0]
    if recent>=3: c.close(); return generic
    token=secrets.token_urlsafe(32)
    c.execute("INSERT INTO password_resets VALUES(?,?,?,?,0,?)",(uuid.uuid4().hex[:12],u["id"],_hash_token(token),(datetime.now(timezone.utc)+timedelta(hours=1)).isoformat(),now()));c.commit();c.close()
    email=u["email"] if "email" in cols else ""
    if email:
        try:
            from backend.v125 import send_email_async
            base=os.environ.get("ALR_PUBLIC_BASE_URL","").rstrip("/")
            link=f"{base}/?reset={token}" if base else f"Reset token: {token}"
            send_email_async(email,"AI LIFE RESCUE password reset",f"Reset your password within 1 hour: {link}\nIf you did not ask, ignore this email.")
        except Exception: pass
    audit("password_reset_requested",u["id"]); return generic
class ResetIn(BaseModel): token: str; new_password: str
@router.post("/api/auth/password-reset")
def password_reset(b: ResetIn):
    if len(b.new_password) < 8: raise HTTPException(400, "Password must be at least 8 characters")
    if len(b.new_password) > 256: raise HTTPException(400, "Password too long (max 256 characters)")
    from backend.p0 import hash_password
    c = db(); r = c.execute("SELECT * FROM password_resets WHERE token_hash=?",
                            (_hash_token(b.token),)).fetchone()
    if not r or r["used"] or r["expires"] <= now():
        c.close(); raise HTTPException(400, "Invalid or expired reset token")
    c.execute("UPDATE users SET pw_hash=? WHERE id=?", (hash_password(b.new_password), r["user_id"]))
    cur = c.execute("UPDATE password_resets SET used=1 WHERE id=? AND used=0", (r["id"],))
    if cur.rowcount != 1:
        c.rollback(); c.close(); raise HTTPException(400, "Invalid or expired reset token")
    c.execute("DELETE FROM sessions WHERE user_id=?", (r["user_id"],))
    c.commit(); c.close(); audit("password_reset_done", r["user_id"])
    return {"ok": True, "note": "All sessions revoked; log in with the new password."}
class ChangePwIn(BaseModel): current_password: str; new_password: str
@router.post("/api/auth/change-password")
def change_password(b: ChangePwIn):
    from backend.p0 import hash_password, verify_password
    if len(b.new_password) < 8: raise HTTPException(400, "Password must be at least 8 characters")
    if len(b.new_password) > 256: raise HTTPException(400, "Password too long (max 256 characters)")
    c = db(); u = c.execute("SELECT * FROM users WHERE id=?", (uid(),)).fetchone()
    if not u or not verify_password(b.current_password, u["pw_hash"]):
        c.close(); raise HTTPException(401, "Current password incorrect")
    c.execute("UPDATE users SET pw_hash=? WHERE id=?", (hash_password(b.new_password), uid()))
    c.execute("DELETE FROM sessions WHERE user_id=?", (uid(),)); c.commit(); c.close()
    audit("password_changed", uid()); return {"ok": True, "note": "Sessions revoked; log in again."}
@router.get("/api/auth/sessions")
def my_sessions():
    c = db(); rows = [dict(r) for r in c.execute(
        "SELECT created,expires FROM sessions WHERE user_id=? ORDER BY created DESC", (uid(),))]
    c.close(); return {"sessions": rows, "session_days": 7}
@router.post("/api/auth/sessions/revoke-all")
def revoke_sessions(confirm: bool = False):
    if not confirm: raise HTTPException(400, "confirm=true required")
    c = db(); c.execute("DELETE FROM sessions WHERE user_id=?", (uid(),)); c.commit(); c.close()
    audit("sessions_revoked", uid()); return {"ok": True}

# ---------- Language prefs ----------
class LangIn(BaseModel): language: str
@router.get("/api/prefs/language")
def get_lang():
    c = db(); r = c.execute("SELECT value FROM user_prefs WHERE user_id=? AND key='language'",
                            (uid(),)).fetchone(); c.close()
    return {"language": r["value"] if r else "en", "supported": ["en", "bn", "hi", "ur"]}
@router.post("/api/prefs/language")
def set_lang(b: LangIn):
    if b.language not in ("en", "bn", "hi", "ur"): raise HTTPException(400, "language en|bn|hi|ur")
    c = db(); c.execute("INSERT INTO user_prefs VALUES(?,'language',?) "
        "ON CONFLICT(user_id,key) DO UPDATE SET value=excluded.value", (uid(), b.language))
    c.commit(); c.close(); return {"ok": True, "language": b.language}
def user_language():
    try: return get_lang()["language"]
    except Exception: return "en"

# ---------- Problem-solving workflow ----------
class SolveIn(BaseModel):
    problem: str; research: bool = False; execute: bool = False; confirm: bool = False
@router.post("/api/solve")
def solve(b: SolveIn):
    hit = detect_crisis(b.problem)
    if hit: return {"status": "crisis_card", **hit}
    from backend.main import plan_task, verify_output
    steps = plan_task(b.problem)
    low = b.problem.lower()
    underlying = ("Likely a time/process problem: repeated manual work without a system."
        if any(k in low for k in ["time","busy","manual","সময়","ব্যস্ত"]) else
        "Likely a clarity problem: goal, constraints or first step not yet defined."
        if any(k in low for k in ["confused","don't know","জানি না","বুঝি না"]) else
        "Needs discovery: gather facts before committing to a solution.")
    research = None
    if b.research:
        try:
            from backend.phase2 import ddg_search
            research = ddg_search(b.problem, 5)
        except Exception as e:
            research = {"error": str(e)[:200], "note": "Research unavailable; plan proceeds without it."}
    sensitive = any(k in low for k in ["delete","send email","publish","pay","buy","মুছে","পাঠাও"])
    executed, report = [], "Planned only — nothing executed."
    if b.execute and sensitive and not b.confirm:
        report = "Sensitive action detected: human approval (confirm=true) required before execution."
    elif b.execute:
        tid = uuid.uuid4().hex[:12]; c = db()
        c.execute("INSERT INTO tasks(id,title,description,status,progress,agent,output,created,updated,user_id)"
                  " VALUES(?,?,?,?,?,?,?,?,?,?)",
                  (tid, b.problem[:120], b.problem, "pending", 0, steps[0]["agent"], "", now(), now(), uid()))
        for s in steps:
            c.execute("INSERT INTO subtasks(id,task_id,title,agent,status,output,user_id) VALUES(?,?,?,?,?,?,?)",
                      (uuid.uuid4().hex[:12], tid, s["title"], s["agent"], "pending", "", uid()))
        c.commit(); c.close(); executed.append({"task_id": tid})
        report = "Task created with subtasks; run it from Tasks. Not yet completed."
    plan_text = "\n".join(f"{i+1}. [{s['agent']}] {s['title']}" for i, s in enumerate(steps))
    audit("solve", b.problem[:120])
    return {"problem": b.problem, "underlying_problem": underlying, "research": research,
            "plan": steps, "tools_selected": sorted({s["agent"] for s in steps}),
            "executed": executed, "verification": verify_output(plan_text),
            "honest_report": report, "needs_approval": bool(b.execute and sensitive and not b.confirm)}

# ---------- Chat streaming (SSE) ----------
class StreamIn(BaseModel): message: str; language: str = ""; model: str | None = None
@router.post("/api/chat/stream")
def chat_stream(b: StreamIn):
    hit = detect_crisis(b.message)
    lang = b.language or user_language()
    _uid_saved = uid()
    def _save(role, content):
        try:
            c = db(); c.execute("INSERT INTO chat(role,content,created,user_id) VALUES(?,?,?,?)",
                                (role, content, now(), _uid_saved)); c.commit(); c.close()
        except Exception: pass
    def gen():
        if hit:
            yield f"data: {json.dumps({'crisis': hit}, ensure_ascii=False)}\n\n"
            yield "data: [DONE]\n\n"; return
        _save("user", b.message[:8000])
        from backend.identity import identity_answer, with_identity
        _identity = identity_answer(b.message)
        if _identity:
            _save("assistant", _identity)
            yield f"data: {json.dumps({'token': _identity, 'mode': 'identity'}, ensure_ascii=False)}\n\n"
            yield "data: [DONE]\n\n"; return
        prompt = with_identity(("বাংলায় উত্তর দাও।\n" if lang == "bn" else "Answer in English.\n") + b.message[:8000])
        full = []
        # Ember stream first if usable; on failure fall through to Ollama
        # only if nothing was streamed yet (no duplicate partial replies).
        try:
            from backend.providers import generate_stream, provider_status
            if provider_status()["usable_now"]:
                for tok in generate_stream(prompt, model=b.model):
                    full.append(tok)
                    yield f"data: {json.dumps({'token': tok}, ensure_ascii=False)}\n\n"
                if full:
                    _save("assistant", "".join(full))
                    yield "data: [DONE]\n\n"; return
        except Exception as e:
            if full:
                yield f"data: {json.dumps({'error': str(e)[:200]}, ensure_ascii=False)}\n\n"
                yield "data: [DONE]\n\n"; return
        # Local Ollama: true token stream, idle timeout (not total duration),
        # single-flight via central client.
        from backend.ollama_client import generate_stream as ollama_stream, pick_model, friendly_error, OllamaError
        model = pick_model("chat", b.model)
        if not model:
            msg = ("কোনো AI মডেল নেই (cloud key নেই, Ollama বন্ধ)। ভুয়া উত্তর দেব না।"
                   if lang == "bn" else
                   "No AI model available (no cloud key, Ollama offline). I will not fake a reply.")
            yield f"data: {json.dumps({'token': msg, 'mode': 'offline'}, ensure_ascii=False)}\n\n"
            yield "data: [DONE]\n\n"; return
        try:
            for tok in ollama_stream(prompt, model=model):
                full.append(tok)
                yield f"data: {json.dumps({'token': tok, 'mode': f'ollama:{model}'}, ensure_ascii=False)}\n\n"
            if full: _save("assistant", "".join(full))
        except OllamaError as e:
            yield f"data: {json.dumps({'error': friendly_error(e, lang), 'kind': e.kind}, ensure_ascii=False)}\n\n"
        yield "data: [DONE]\n\n"
    return StreamingResponse(gen(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

# ---------- Bangla PDF ----------
BENGALI_FONTS = ["/usr/share/fonts/truetype/noto/NotoSansBengali-Regular.ttf",
  "C:/Windows/Fonts/Nirmala.ttf", str(ROOT / "assets" / "NotoSansBengali-Regular.ttf")]
class BnPdfIn(BaseModel): title: str; content: str
@router.post("/api/documents/pdf/bangla")
def bangla_pdf(b: BnPdfIn):
    font = next((f for f in BENGALI_FONTS if Path(f).exists()), None)
    if not font:
        raise HTTPException(503, "No Bengali Unicode font found. Install free Noto Sans Bengali "
            "(Google Fonts, OFL) to assets/NotoSansBengali-Regular.ttf or system fonts. PDF not faked.")
    from fpdf import FPDF
    pdf = FPDF(); pdf.set_auto_page_break(True, 15); pdf.add_page()
    pdf.add_font("bengali", "", font)
    pdf.set_font("bengali", "", 16); pdf.multi_cell(0, 10, b.title); pdf.ln(4)
    pdf.set_font("bengali", "", 12); pdf.multi_cell(0, 8, b.content)
    name = (re.sub(r"[^\w\-]+", "-", b.title, flags=re.UNICODE).strip("-") or "bangla-document") + ".pdf"
    path = safe_user_path(name, write=True); path.parent.mkdir(parents=True, exist_ok=True)
    pdf.output(str(path)); audit("bangla_pdf", name)
    return {"ok": True, "path": name, "size": path.stat().st_size, "font": Path(font).name,
            "download": f"/api/files/download?path={name}"}

# ---------- Secure backup / restore (admin, outside workspace) ----------
REQUIRED_TABLES = {"users","sessions","tasks","memory","settings","logs"}
def validate_backup(path: Path):
    if not path.is_file():
        raise HTTPException(400, "Not a valid SQLite backup")
    with open(path, "rb") as fh: magic = fh.read(16)
    if magic != b"SQLite format 3\x00":
        raise HTTPException(400, "Not a valid SQLite backup")
    c = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        try:
            integrity = c.execute("PRAGMA integrity_check").fetchone()[0]
        except sqlite3.DatabaseError:
            raise HTTPException(400, "Not a valid SQLite backup (corrupt/truncated)")
        tables = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if integrity != "ok": raise HTTPException(400, f"Backup integrity failed: {integrity}")
        active = c.execute("SELECT COUNT(*) FROM sqlite_master WHERE type IN ('trigger','view')").fetchone()[0]
        if active:
            raise HTTPException(400, "Backup contains triggers/views — rejected (restore-time code execution guard)")
        missing = REQUIRED_TABLES - tables
        if missing: raise HTTPException(400, f"Incompatible backup, missing tables: {sorted(missing)}")
        admins = c.execute("SELECT COUNT(*) FROM users WHERE role='admin'").fetchone()[0]
        if admins < 1: raise HTTPException(400, "Backup has no admin user — rejected")
        cols = {r[1] for r in c.execute("PRAGMA table_info(users)")}
        if not {"id","username","pw_hash","role"} <= cols:
            raise HTTPException(400, "Incompatible users schema")
        return {"integrity": integrity, "tables": sorted(tables), "admins": admins}
    finally: c.close()
@router.post("/api/admin/backup")
def admin_backup():
    require_admin(); bd = get_backup_dir()
    f = bd / f"backup-{datetime.now().strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:6]}.db"
    make_db_backup(f)
    info = validate_backup(f); audit("admin_backup", f.name)
    return {"ok": True, "file": f.name, "size": f.stat().st_size, "location": str(bd),
            "validation": info, "note": "Outside workspace_files; not downloadable via Files API."}
@router.get("/api/admin/backups")
def list_backups():
    require_admin(); bd = get_backup_dir()
    return {"backups": [{"file": f.name, "size": f.stat().st_size}
                         for f in sorted(bd.glob("*.db"))], "location": str(bd)}
class SecureRestoreIn(BaseModel): file: str; confirm: bool = False
@router.post("/api/admin/backup/restore")
def secure_restore(b: SecureRestoreIn):
    require_admin()
    if not b.confirm: raise HTTPException(400, "confirm=true required")
    name = Path(b.file).name
    bd = get_backup_dir()
    src = (bd / name).resolve()
    if not _contained(bd.resolve(), src):
        raise HTTPException(403, "Backup outside backup directory")
    info = validate_backup(src)
    # privilege-escalation guard: restoring must not create NEW admin usernames
    cur = db(); cur_admins = {r[0].lower() for r in cur.execute(
        "SELECT username FROM users WHERE role='admin'")}; cur.close()
    bc = sqlite3.connect(f"file:{src}?mode=ro", uri=True)
    bak_admins = {r[0].lower() for r in bc.execute("SELECT username FROM users WHERE role='admin'")}
    bc.close()
    if not bak_admins <= cur_admins:
        raise HTTPException(403, "Restore rejected: backup contains admin accounts not in current DB "
                                 "(privilege-escalation guard). Restore manually offline if intended.")
    pre = admin_backup()
    rollback = bd / f"rollback-{uuid.uuid4().hex[:6]}.db"
    make_db_backup(rollback)
    def _install(srcfile):
        # Install via the SQLite backup API, never by copying the DB file or
        # deleting -wal/-shm under live connections: that corrupts the WAL
        # and leaves the app with disk I/O errors (v11 audit defect).
        src_c = sqlite3.connect(f"file:{srcfile}?mode=ro", uri=True)
        dst_c = sqlite3.connect(DB_PATH, timeout=30)
        try:
            dst_c.execute("PRAGMA busy_timeout=30000")
            src_c.backup(dst_c)
        finally:
            dst_c.close(); src_c.close()
    try:
        _install(src); migrate()
        # Restoring a pre-v11 backup must not leave newer tables missing
        # (conversations/share would 500 until restart): re-run idempotent
        # schema ensures. Lazy imports avoid a hardening<->v11 cycle.
        from backend.multiagent import ensure_tables as _v8_ensure
        from backend.v9 import ensure_tables as _v9_ensure
        from backend.v11 import ensure_tables as _v11_ensure
        _v8_ensure(); _v9_ensure(); _v11_ensure()
        c = db(); ok = c.execute("PRAGMA integrity_check").fetchone()[0]; c.close()
        if ok != "ok": raise RuntimeError(f"post-restore integrity {ok}")
    except Exception as e:
        _install(rollback)
        raise HTTPException(500, f"Restore failed, rolled back: {str(e)[:200]}")
    audit("admin_restore", name)
    return {"ok": True, "restored": name, "validation": info,
            "pre_restore_backup": pre["file"], "rollback_file": rollback.name}
@router.get("/api/admin/audit-logs")
def admin_audit(limit: int = 100):
    require_admin(); c = db()
    limit = max(1, min(int(limit), 500))  # negative LIMIT = unlimited in SQLite
    rows = [dict(r) for r in c.execute("SELECT * FROM logs ORDER BY id DESC LIMIT ?", (limit,))]
    c.close(); return {"logs": rows}

migrate()

@router.get("/api/admin/security-status")
def security_status():
    require_admin(); c = db()
    def _n(q):
        try: return c.execute(q).fetchone()[0]
        except Exception: return None
    out = {"env": os.environ.get("ALR_ENV", "local"),
           "cookie_secure": os.environ.get("ALR_COOKIE_SECURE","") == "1" or os.environ.get("ALR_ENV","") == "production",
           "trust_proxy": os.environ.get("ALR_TRUST_PROXY","") == "1",
           "cors_origins_configured": bool(os.environ.get("ALR_CORS_ORIGINS")),
           "https_active": "unknown from app alone - verify at reverse proxy; not claimed",
           "users": _n("SELECT COUNT(*) FROM users"),
           "active_sessions": _n("SELECT COUNT(*) FROM sessions WHERE expires > datetime('now')"),
           "rate_buckets": _n("SELECT COUNT(*) FROM rate_buckets"),
           "schema_version": _n("PRAGMA user_version"),
           "db_integrity": c.execute("PRAGMA integrity_check").fetchone()[0],
           "recent_security_events": [dict(r) for r in c.execute(
               "SELECT event,created,user_id FROM logs WHERE event LIKE '%permission%' OR event LIKE '%mcp%' "
               "OR event LIKE '%backup%' OR event LIKE '%restore%' OR event LIKE '%invite%' "
               "ORDER BY id DESC LIMIT 20")]}
    c.close(); return out
