"""AI LIFE RESCUE v12.0 — international SaaS layer (zero budget, honest).

Freemium tiers (free / early_access 2 months, no card, no auto-charge /
premium / pro — prices are HYPOTHESES, no payment is activated), usage
tracking with fair-use limits, owner-only admin analytics + user management,
public plans endpoint. No paid service, no fake revenue/users, no payment
collection. Early-access seats are capped by admin config (default 100).
"""
import threading, uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from backend.hardening import db, now, uid, require_admin, current_user
from backend.version import VERSION, BADGE

router = APIRouter(tags=["v12.0-saas"])

PLANS = {
    "free": {"name": "Free", "price_usd_month": 0, "ai_requests_day": 20,
             "ai_requests_month": 300, "features": [
                 "Basic AI assistant (local/free models)",
                 "Basic research", "Selected agents",
                 "Productivity + safety tools", "Task management"]},
    "early_access": {"name": "Early Access (2 months free)",
                     "price_usd_month": 0, "ai_requests_day": 100,
                     "ai_requests_month": 1500, "features": [
                         "Premium features for 60 days",
                         "No payment card, no automatic charges",
                         "Fair-use limits apply"]},
    "premium": {"name": "Premium (hypothesis, not for sale yet)",
                "price_usd_month": 9.99, "ai_requests_day": 300,
                "ai_requests_month": 6000, "features": [
                    "Higher AI limits", "Advanced research/agents",
                    "More automation"]},
    "pro": {"name": "Pro (hypothesis, not for sale yet)",
            "price_usd_month": 19.99, "ai_requests_day": 1000,
            "ai_requests_month": 20000, "features": [
                "Highest limits", "Team-ready (configurable)"]},
}
EARLY_ACCESS_DAYS = 60
DEFAULT_EARLY_CAP = 100


def _tables():
    c = db()
    c.executescript("""
    CREATE TABLE IF NOT EXISTS v120_subscriptions(
        user_id TEXT PRIMARY KEY, plan TEXT, status TEXT,
        started TEXT, expires TEXT, updated TEXT);
    CREATE TABLE IF NOT EXISTS v120_usage(
        id TEXT PRIMARY KEY, user_id TEXT, kind TEXT, units INTEGER,
        created TEXT);
    CREATE TABLE IF NOT EXISTS v120_config(key TEXT PRIMARY KEY, value TEXT);
    CREATE TABLE IF NOT EXISTS v120_suspended(user_id TEXT PRIMARY KEY,
        reason TEXT, created TEXT);
    """)
    c.commit(); c.close()


def _rows(sql, args=()):
    c = db(); out = [dict(r) for r in c.execute(sql, args)]; c.close()
    return out


def _exec(sql, args=()):
    c = db(); cur = c.execute(sql, args); c.commit(); c.close()
    return cur.rowcount


def _config(key, default):
    r = _rows("SELECT value FROM v120_config WHERE key=?", (key,))
    return r[0]["value"] if r else default


def _early_cap():
    try:
        return max(0, int(_config("early_access_cap", DEFAULT_EARLY_CAP)))
    except ValueError:
        return DEFAULT_EARLY_CAP


_ensure_lock = threading.Lock()

def _ensure_subscription(user_id):
    with _ensure_lock:
        return _ensure_subscription_locked(user_id)

def _ensure_subscription_locked(user_id):
    """First touch: grant 2-month early access while seats remain, else free.
    Expired early access downgrades to free — never auto-charges."""
    _tables()
    rows = _rows("SELECT * FROM v120_subscriptions WHERE user_id=?", (user_id,))
    nowdt = datetime.now(timezone.utc)
    if rows:
        sub = rows[0]
        if sub["plan"] == "early_access" and sub["expires"]:
            try:
                exp = datetime.fromisoformat(sub["expires"])
            except ValueError:
                exp = nowdt
            if exp < nowdt:
                _exec("UPDATE v120_subscriptions SET plan='free',"
                      "status='early_access_expired',updated=? WHERE user_id=?",
                      (now(), user_id))
                sub = _rows("SELECT * FROM v120_subscriptions WHERE user_id=?",
                            (user_id,))[0]
        return sub
    taken = _rows("SELECT COUNT(*) n FROM v120_subscriptions "
                  "WHERE plan='early_access'")[0]["n"]
    if taken < _early_cap():
        plan, status = "early_access", "active"
        expires = (nowdt + timedelta(days=EARLY_ACCESS_DAYS)).isoformat()
    else:
        plan, status, expires = "free", "active", None
    _exec("INSERT INTO v120_subscriptions VALUES(?,?,?,?,?,?)",
          (user_id, plan, status, now(), expires, now()))
    return _rows("SELECT * FROM v120_subscriptions WHERE user_id=?",
                 (user_id,))[0]


def _usage_counts(user_id):
    today = datetime.now(timezone.utc).date().isoformat()
    month = today[:7]
    day = _rows("SELECT COALESCE(SUM(units),0) n FROM v120_usage "
                "WHERE user_id=? AND substr(created,1,10)=?",
                (user_id, today))[0]["n"]
    mon = _rows("SELECT COALESCE(SUM(units),0) n FROM v120_usage "
                "WHERE user_id=? AND substr(created,1,7)=?",
                (user_id, month))[0]["n"]
    return int(day), int(mon)


@router.get("/api/v120/plans")
def plans():
    _tables()
    taken = _rows("SELECT COUNT(*) n FROM v120_subscriptions "
                  "WHERE plan='early_access'")[0]["n"]
    return {"version": VERSION, "badge": BADGE, "plans": PLANS,
            "early_access": {"days": EARLY_ACCESS_DAYS, "cap": _early_cap(),
                             "taken": taken,
                             "seats_left": max(0, _early_cap() - taken),
                             "card_required": False,
                             "auto_charge": False},
            "payment_status": "NOT ACTIVATED — prices are hypotheses; "
                              "no one is charged. Paddle/Polar are the "
                              "researched merchant-of-record options; "
                              "activation needs owner approval + verified "
                              "payout."}


@router.get("/api/v120/me/subscription")
def my_subscription():
    sub = _ensure_subscription(uid())
    day, mon = _usage_counts(uid())
    plan = PLANS.get(sub["plan"], PLANS["free"])
    return {"subscription": sub, "plan": plan,
            "usage": {"today": day, "month": mon,
                      "day_limit": plan["ai_requests_day"],
                      "month_limit": plan["ai_requests_month"]},
            "suspended": bool(_rows(
                "SELECT user_id FROM v120_suspended WHERE user_id=?",
                (uid(),)))}


class UsageIn(BaseModel):
    kind: str = "ai_request"
    units: int = 1


@router.post("/api/v120/me/usage")
def record_usage(b: UsageIn):
    """Fair-use gate: record one AI usage unit or 429 at plan limit."""
    if b.units < 1 or b.units > 100:
        raise HTTPException(400, "units must be 1-100")
    if _rows("SELECT user_id FROM v120_suspended WHERE user_id=?", (uid(),)):
        raise HTTPException(403, "account suspended by admin")
    sub = _ensure_subscription(uid())
    plan = PLANS.get(sub["plan"], PLANS["free"])
    day, mon = _usage_counts(uid())
    if day + b.units > plan["ai_requests_day"]:
        raise HTTPException(429, "daily fair-use limit reached for your "
                                 "plan; resets tomorrow (UTC)")
    if mon + b.units > plan["ai_requests_month"]:
        raise HTTPException(429, "monthly fair-use limit reached for your plan")
    _exec("INSERT INTO v120_usage VALUES(?,?,?,?,?)",
          (uuid.uuid4().hex, uid(), b.kind[:40], b.units, now()))
    day, mon = _usage_counts(uid())
    return {"recorded": b.units, "usage": {"today": day, "month": mon},
            "plan": sub["plan"]}


# ---------------------------------------------------------------- admin
@router.get("/api/v120/admin/overview")
def admin_overview():
    require_admin(); _tables()
    def count(sql, args=()):
        try:
            return _rows(sql, args)[0]["n"]
        except Exception:
            return None  # table may not exist on fresh installs
    today = datetime.now(timezone.utc).date().isoformat()
    week = (datetime.now(timezone.utc).date() - timedelta(days=7)).isoformat()
    month = (datetime.now(timezone.utc).date() - timedelta(days=30)).isoformat()
    by_plan = {r["plan"]: r["n"] for r in _rows(
        "SELECT plan,COUNT(*) n FROM v120_subscriptions GROUP BY plan")}
    return {
        "users_total": count("SELECT COUNT(*) n FROM users"),
        "users_new_7d": count(
            "SELECT COUNT(*) n FROM users WHERE substr(created,1,10)>=?",
            (week,)),
        "active_today": count(
            "SELECT COUNT(DISTINCT user_id) n FROM v120_usage "
            "WHERE substr(created,1,10)=?", (today,)),
        "active_7d": count(
            "SELECT COUNT(DISTINCT user_id) n FROM v120_usage "
            "WHERE substr(created,1,10)>=?", (week,)),
        "active_30d": count(
            "SELECT COUNT(DISTINCT user_id) n FROM v120_usage "
            "WHERE substr(created,1,10)>=?", (month,)),
        "by_plan": by_plan,
        "early_access_cap": _early_cap(),
        "ai_usage_total": count(
            "SELECT COALESCE(SUM(units),0) n FROM v120_usage"),
        "feedback_total": count("SELECT COUNT(*) n FROM v117_feedback"),
        "revenue_usd": 0,
        "revenue_note": "Payments NOT activated — revenue is honestly $0.",
        "ai_cost_note": "Local Ollama / free tiers only; no paid API active.",
    }


@router.get("/api/v120/admin/users")
def admin_users():
    require_admin(); _tables()
    users = _rows("SELECT id,username,role,created FROM users ORDER BY created")
    subs = {r["user_id"]: r for r in _rows("SELECT * FROM v120_subscriptions")}
    suspended = {r["user_id"] for r in _rows("SELECT user_id FROM v120_suspended")}
    for u in users:
        s = subs.get(u["id"])
        u["plan"] = s["plan"] if s else None
        u["expires"] = s["expires"] if s else None
        u["suspended"] = u["id"] in suspended
    return {"users": users}


class AdminUserIn(BaseModel):
    user_id: str
    plan: str | None = None
    extend_days: int = 0
    suspend: bool | None = None
    reason: str = ""


@router.post("/api/v120/admin/users/manage")
def admin_manage(b: AdminUserIn):
    require_admin(); _tables()
    if not _rows("SELECT id FROM users WHERE id=?", (b.user_id,)):
        raise HTTPException(404, "user not found")
    if b.plan is not None:
        if b.plan not in PLANS:
            raise HTTPException(400, "unknown plan")
        _ensure_subscription(b.user_id)
        expires = None
        if b.plan == "early_access":
            expires = (datetime.now(timezone.utc) +
                       timedelta(days=EARLY_ACCESS_DAYS)).isoformat()
        _exec("UPDATE v120_subscriptions SET plan=?,status='admin_set',"
              "expires=?,updated=? WHERE user_id=?",
              (b.plan, expires, now(), b.user_id))
    if b.extend_days:
        if not (1 <= b.extend_days <= 365):
            raise HTTPException(400, "extend_days must be 1-365")
        sub = _ensure_subscription(b.user_id)
        base = datetime.now(timezone.utc)
        if sub["expires"]:
            try:
                base = max(base, datetime.fromisoformat(sub["expires"]))
            except ValueError:
                pass
        _exec("UPDATE v120_subscriptions SET plan='early_access',"
              "status='extended',expires=?,updated=? WHERE user_id=?",
              ((base + timedelta(days=b.extend_days)).isoformat(),
               now(), b.user_id))
    if b.suspend is True:
        _exec("INSERT OR REPLACE INTO v120_suspended VALUES(?,?,?)",
              (b.user_id, b.reason[:200], now()))
    elif b.suspend is False:
        _exec("DELETE FROM v120_suspended WHERE user_id=?", (b.user_id,))
    return {"ok": True,
            "subscription": _rows(
                "SELECT * FROM v120_subscriptions WHERE user_id=?",
                (b.user_id,))[0]}


class CapIn(BaseModel):
    early_access_cap: int


@router.post("/api/v120/admin/config")
def admin_config(b: CapIn):
    require_admin(); _tables()
    if not (0 <= b.early_access_cap <= 100000):
        raise HTTPException(400, "cap must be 0-100000")
    _exec("INSERT OR REPLACE INTO v120_config VALUES('early_access_cap',?)",
          (str(b.early_access_cap),))
    return {"early_access_cap": _early_cap()}
