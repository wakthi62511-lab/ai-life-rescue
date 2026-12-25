"""AI LIFE RESCUE v11.7 — free everyday tools + onboarding/help/feedback/export.

All local, zero cost, deterministic (no AI claim): CV builder (only user
input, nothing invented), invoice maker (exact math), study planner +
quiz from user's own notes, medicine reminders (reminder only, NOT
medical advice), expense tracker, meeting-notes summary (extractive).
Plus: onboarding checklist, help/FAQ, local feedback form (stored only
in the app database), per-user data export (JSON download,
secrets/passwords never included), speed/fast-mode info.

Speed: default model is llama3.2:3b (fast mode) — see ollama_client
PREFERRED_MODEL; bigger models (qwen3.5:4b etc.) answer slower.
"""
import html
import json
import re
import uuid
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import Response
from pydantic import BaseModel

from backend.hardening import db, now, uid
from backend.version import VERSION, BADGE

router = APIRouter(tags=["v11.7-everyday-tools"])
FAST_MODEL = "llama3.2:3b"


def _tables():
    c = db()
    c.executescript("""
    CREATE TABLE IF NOT EXISTS v117_expenses(
        id TEXT PRIMARY KEY, user_id TEXT, amount REAL, category TEXT,
        note TEXT, spent_on TEXT, created TEXT);
    CREATE TABLE IF NOT EXISTS v117_medicine(
        id TEXT PRIMARY KEY, user_id TEXT, name TEXT, dose_note TEXT,
        times TEXT, note TEXT, active INTEGER DEFAULT 1, created TEXT);
    CREATE TABLE IF NOT EXISTS v117_feedback(
        id TEXT PRIMARY KEY, user_id TEXT, kind TEXT, message TEXT,
        page TEXT, created TEXT);
    """)
    c.commit(); c.close()


def _lines(s, limit=50):
    return [x.strip(" -*•\t") for x in str(s or "").splitlines()
            if x.strip()][:limit]


# ---------------------------------------------------------------- speed
@router.get("/api/v117/speed")
def speed_info():
    return {
        "version": VERSION, "badge": BADGE,
        "fast_mode_model": "auto",
        "default_model": "auto",
        "note": ("Auto is the default: it picks the best free cloud model "
                 "available right now, no key or install needed. Bigger "
                 "models can be smarter but reply slower — pick them in "
                 "Chat only when you need quality over speed."),
        "tips": [
            "Keep Auto selected in Chat for everyday questions.",
            "Free models can be busy at peak times; Auto falls through to "
            "the next free model automatically.",
            "Shorter questions and shorter pasted text = faster replies.",
            "Shorter pasted text = faster replies.",
        ],
    }


# ---------------------------------------------------------------- CV
class CvIn(BaseModel):
    name: str
    title: str = ""
    email: str = ""
    phone: str = ""
    location: str = ""
    summary: str = ""
    skills: str = ""          # comma or newline separated
    experience: str = ""      # one role per line: Role | Company | Years | detail
    education: str = ""       # one per line
    languages: str = ""


@router.post("/api/v117/cv")
def build_cv(b: CvIn):
    if not b.name.strip():
        raise HTTPException(400, "name is required")
    # NID/passport/bank values never belong in a CV (Bundle3): redact
    # them from every field instead of printing them.
    from backend.audit_guard import redact_pii
    for _f in ("name", "title", "email", "phone", "location", "summary",
               "skills", "experience", "education", "languages"):
        setattr(b, _f, redact_pii(getattr(b, _f) or ""))
    skills = [s.strip() for s in re.split(r"[,\n]", b.skills) if s.strip()][:30]
    exp = []
    for line in _lines(b.experience, 20):
        parts = [p.strip() for p in line.split("|")]
        exp.append({"role": parts[0],
                    "company": parts[1] if len(parts) > 1 else "",
                    "years": parts[2] if len(parts) > 2 else "",
                    "detail": parts[3] if len(parts) > 3 else ""})
    edu, langs = _lines(b.education, 10), _lines(b.languages.replace(",", "\n"), 10)
    contact = " · ".join(x for x in [b.email.strip(), b.phone.strip(),
                                      b.location.strip()] if x)
    md = [f"# {b.name.strip()}"]
    if b.title.strip():
        md.append(f"**{b.title.strip()}**")
    if contact:
        md.append(contact)
    if b.summary.strip():
        md += ["", "## Summary", b.summary.strip()]
    if skills:
        md += ["", "## Skills", ", ".join(skills)]
    if exp:
        md += ["", "## Experience"]
        for e in exp:
            head = " — ".join(x for x in [e["role"], e["company"]] if x)
            md.append(f"- **{head}**" + (f" ({e['years']})" if e["years"] else "")
                      + (f": {e['detail']}" if e["detail"] else ""))
    if edu:
        md += ["", "## Education"] + [f"- {x}" for x in edu]
    if langs:
        md += ["", "## Languages", ", ".join(langs)]
    tips = []
    if not b.summary.strip():
        tips.append("Add a 2-line summary: who you are + what you can do.")
    if len(skills) < 3:
        tips.append("List at least 3-5 real skills you can prove.")
    if not exp:
        tips.append("No experience added — add projects/freelance work honestly; never invent jobs.")
    if not contact:
        tips.append("Add email or phone so employers can reach you.")
    return {"markdown": "\n".join(md), "tips": tips,
            "note": "Built only from what you typed — nothing invented. "
                    "Copy it, or print/save as PDF from your browser."}


# ---------------------------------------------------------------- invoice
class InvoiceItem(BaseModel):
    description: str
    qty: float = 1
    unit_price: float = 0


class InvoiceIn(BaseModel):
    seller: str = ""
    buyer: str = ""
    currency: str = "BDT"
    items: list[InvoiceItem] = []
    tax_percent: float = 0
    discount: float = 0
    notes: str = ""
    due_date: str = ""


@router.post("/api/v117/invoice")
def build_invoice(b: InvoiceIn):
    items = [i for i in b.items if i.description.strip()][:50]
    if not items:
        raise HTTPException(400, "add at least one item")
    if any(i.qty <= 0 or i.unit_price < 0 for i in items):
        raise HTTPException(400, "qty must be > 0 and price >= 0")
    if not (0 <= b.tax_percent <= 100) or b.discount < 0:
        raise HTTPException(400, "tax 0-100%, discount >= 0")
    rows, subtotal = [], 0.0
    for i in items:
        line = round(i.qty * i.unit_price, 2)
        subtotal += line
        rows.append({"description": i.description.strip()[:120], "qty": i.qty,
                     "unit_price": i.unit_price, "line_total": line})
    subtotal = round(subtotal, 2)
    tax = round(subtotal * b.tax_percent / 100, 2)
    total = round(subtotal + tax - b.discount, 2)
    if total < 0:
        raise HTTPException(400, "discount is bigger than subtotal + tax")
    number = "INV-" + datetime.now(timezone.utc).strftime("%Y%m%d") + "-" + uuid.uuid4().hex[:4].upper()
    cur = (b.currency.strip() or "BDT")[:8]
    # DRAFT watermark line (Bundle3): generated invoices are drafts
    # from user-typed data, never official payment proof.
    from backend.audit_guard import bn_format
    text = [f"DRAFT INVOICE {number}", f"Date: {date.today().isoformat()}"]
    if b.due_date:
        text.append(f"Due: {b.due_date}")
    if b.seller.strip():
        text.append(f"From: {b.seller.strip()}")
    if b.buyer.strip():
        text.append(f"To: {b.buyer.strip()}")
    text.append("")
    for r in rows:
        text.append(f"- {r['description']}: {r['qty']} x {r['unit_price']:.2f} = {r['line_total']:.2f} {cur}")
    text += ["", f"Subtotal: {subtotal:.2f} {cur}"]
    if tax:
        text.append(f"Tax ({b.tax_percent}%): {tax:.2f} {cur}")
    if b.discount:
        text.append(f"Discount: -{b.discount:.2f} {cur}")
    text.append(f"TOTAL DUE: {total:.2f} {cur}")
    if b.notes.strip():
        text += ["", b.notes.strip()]
    return {"invoice_number": number, "items": rows, "subtotal": subtotal,
            "tax": tax, "discount": b.discount, "total": total,
            "total_bn_format": bn_format(total),
            "currency": cur, "text": "\n".join(text), "draft": True,
            "note": ("DRAFT — built only from what you typed; not "
                     "official payment proof. Math is computed in code. "
                     "Check tax rules yourself.")}


# ---------------------------------------------------------------- study
class StudyIn(BaseModel):
    subject: str
    exam_date: str
    hours_per_day: float = 2
    topics: str = ""


@router.post("/api/v117/study/plan")
def study_plan(b: StudyIn):
    if not b.subject.strip():
        raise HTTPException(400, "subject is required")
    try:
        exam = date.fromisoformat(b.exam_date)
    except ValueError:
        raise HTTPException(400, "exam_date must be YYYY-MM-DD")
    today = date.today()
    days = (exam - today).days
    if days < 0:
        raise HTTPException(400, "exam date is in the past")
    if not (0.5 <= b.hours_per_day <= 16):
        raise HTTPException(400, "hours_per_day 0.5-16")
    topics = _lines(b.topics.replace(",", "\n"), 60) or [b.subject.strip()]
    study_days = max(days, 1)
    revision_days = 1 if study_days >= 4 else 0
    learn_days = max(study_days - revision_days, 1)
    plan = []
    for d in range(study_days):
        day_topics = [topics[i] for i in range(len(topics))
                      if i % learn_days == d] if d < learn_days else []
        plan.append({
            "date": (today + timedelta(days=d)).isoformat(),
            "day": d + 1, "hours": b.hours_per_day,
            "focus": ("Revision + practice questions" if d >= learn_days
                      else ", ".join(day_topics) or "Catch-up / weak topics"),
            "method": "25 min study + 5 min break; end by writing 3 things you remember without looking.",
        })
    return {"subject": b.subject.strip(), "exam_date": b.exam_date,
            "days_left": days, "total_hours": round(study_days * b.hours_per_day, 1),
            "plan": plan,
            "note": "A simple even split of your topics — move hard topics earlier if needed."}


class QuizIn(BaseModel):
    notes: str
    count: int = 5


@router.post("/api/v117/study/quiz")
def study_quiz(b: QuizIn):
    sentences = [s.strip() for s in re.split(r"(?<=[.!?।])\s+|\n+", b.notes or "")
                 if len(s.strip()) >= 25]
    if not sentences:
        raise HTTPException(400, "paste at least a few sentences of your notes")
    count = max(1, min(b.count, 20))
    questions = []
    for s in sentences[:count * 2]:
        words = [w for w in re.findall(r"[A-Za-z\u0980-\u09FF]{4,}", s)]
        if not words:
            continue
        answer = max(words, key=len)
        questions.append({
            "question": "Fill in the blank: " + s.replace(answer, "_____", 1),
            "answer": answer})
        if len(questions) >= count:
            break
    if not questions:
        raise HTTPException(400, "could not make questions from those notes")
    return {"questions": questions,
            "note": "Made from your own notes (fill-in-the-blank). Answers are hidden until you tap Show."}


# ---------------------------------------------------------------- medicine
TIME_RE = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")


@router.get("/api/v117/medicine")
def list_medicine():
    _tables()
    c = db()
    rows = [dict(r) for r in c.execute(
        "SELECT * FROM v117_medicine WHERE user_id=? ORDER BY created", (uid(),))]
    c.close()
    now_t = datetime.now().strftime("%H:%M")
    for r in rows:
        times = sorted(r["times"].split(","))
        r["times_list"] = times
        r["next_time"] = next((t for t in times if t > now_t), times[0] + " (tomorrow)")
    return {"reminders": rows,
            "note": "Reminder only — not medical advice. Follow your doctor's "
                    "prescription; this app never suggests a dose."}


@router.post("/api/v117/medicine")
async def add_medicine(request: Request):
    body = await request.json()
    name = str(body.get("name", "")).strip()
    times = [str(t).strip() for t in body.get("times", [])]
    if not name or not times or any(not TIME_RE.match(t) for t in times):
        raise HTTPException(400, "name and times like 08:00, 20:00 required")
    _tables()
    mid = uuid.uuid4().hex[:12]
    c = db()
    c.execute("INSERT INTO v117_medicine VALUES(?,?,?,?,?,?,1,?)",
              (mid, uid(), name[:80], str(body.get("dose_note", ""))[:80],
               ",".join(sorted(set(times))), str(body.get("note", ""))[:200], now()))
    c.commit(); c.close()
    return {"ok": True, "id": mid}


@router.delete("/api/v117/medicine/{mid}")
def delete_medicine(mid: str, confirm: bool = False):
    if not confirm:
        raise HTTPException(400, "Sensitive action: pass ?confirm=true")
    _tables()
    c = db()
    c.execute("DELETE FROM v117_medicine WHERE id=? AND user_id=?", (mid, uid()))
    c.commit(); c.close()
    return {"ok": True}


# ---------------------------------------------------------------- expenses
@router.get("/api/v117/expenses")
def list_expenses(month: str = ""):
    _tables()
    c = db()
    rows = [dict(r) for r in c.execute(
        "SELECT * FROM v117_expenses WHERE user_id=? ORDER BY spent_on DESC, created DESC",
        (uid(),))]
    c.close()
    if month:
        if not re.match(r"^\d{4}-\d{2}$", month):
            raise HTTPException(400, "month must be YYYY-MM")
        rows = [r for r in rows if r["spent_on"].startswith(month)]
    by_cat = defaultdict(float)
    for r in rows:
        by_cat[r["category"]] += r["amount"]
    return {"expenses": rows[:200],
            "total": round(sum(r["amount"] for r in rows), 2),
            "by_category": {k: round(v, 2) for k, v in
                            sorted(by_cat.items(), key=lambda x: -x[1])},
            "month": month or "all"}


@router.post("/api/v117/expenses")
async def add_expense(request: Request):
    body = await request.json()
    try:
        amount = float(body.get("amount"))
        spent = str(body.get("spent_on") or date.today().isoformat())
        date.fromisoformat(spent)
    except (TypeError, ValueError):
        raise HTTPException(400, "amount (number) and spent_on (YYYY-MM-DD) required")
    if amount <= 0 or amount > 10_000_000:
        raise HTTPException(400, "amount must be > 0")
    _tables()
    eid = uuid.uuid4().hex[:12]
    c = db()
    c.execute("INSERT INTO v117_expenses VALUES(?,?,?,?,?,?,?)",
              (eid, uid(), round(amount, 2),
               str(body.get("category", "other")).strip()[:40] or "other",
               str(body.get("note", ""))[:200], spent, now()))
    c.commit(); c.close()
    return {"ok": True, "id": eid}


@router.delete("/api/v117/expenses/{eid}")
def delete_expense(eid: str, confirm: bool = False):
    if not confirm:
        raise HTTPException(400, "Sensitive action: pass ?confirm=true")
    _tables()
    c = db()
    c.execute("DELETE FROM v117_expenses WHERE id=? AND user_id=?", (eid, uid()))
    c.commit(); c.close()
    return {"ok": True}


# ---------------------------------------------------------------- meeting
class MeetingIn(BaseModel):
    notes: str
    title: str = ""


@router.post("/api/v117/meeting/summary")
def meeting_summary(b: MeetingIn):
    lines = _lines(b.notes, 200)
    if len(" ".join(lines)) < 30:
        raise HTTPException(400, "paste the meeting notes first")
    actions, decisions, points = [], [], []
    for line in lines:
        low = line.lower()
        if re.search(r"\b(will|todo|to do|action|deadline|by (mon|tue|wed|thu|fri|sat|sun|tomorrow|next)|assign|responsible)\b|করবে|দায়িত্ব", low):
            actions.append(line)
        elif re.search(r"\b(decided|decision|agreed|approved|final)\b|সিদ্ধান্ত", low):
            decisions.append(line)
        elif len(line) >= 20:
            points.append(line)
    md = [f"# Meeting summary{': ' + b.title.strip() if b.title.strip() else ''}"]
    if points:
        md += ["", "## Key points"] + [f"- {x}" for x in points[:10]]
    if decisions:
        md += ["", "## Decisions"] + [f"- {x}" for x in decisions[:10]]
    if actions:
        md += ["", "## Action items"] + [f"- [ ] {x}" for x in actions[:15]]
    return {"key_points": points[:10], "decisions": decisions[:10],
            "action_items": actions[:15], "markdown": "\n".join(md),
            "note": "Extractive summary from your notes (local, no AI) — "
                    "check action items before sharing."}


# ------------------------------------------------- onboarding/help/feedback
ONBOARDING = [
    {"id": "account", "label": "Create your account / log in",
     "detail": "First account becomes admin."},
    {"id": "model", "label": "Free AI model ready (Auto)",
     "detail": "Auto picks the best free cloud model — no key, no install."},
    {"id": "search", "label": "Try search (Ctrl+K)",
     "detail": "Type hacked, cv, invoice, expense… to jump to any feature."},
    {"id": "chat", "label": "Ask your first question in Chat",
     "detail": "English, Bangla or Banglish all work."},
    {"id": "safety", "label": "Open Safety + Recovery once",
     "detail": "Know where scam check and hacked-account help live before you need them."},
    {"id": "emergency", "label": "Save an emergency contact",
     "detail": "Emergency page → your contacts. 999 button never auto-calls."},
    {"id": "language", "label": "Pick Bangla or English (top-right)",
     "detail": "বাংলা / English toggle and ☀/🌙 dark-light are in the header."},
    {"id": "export", "label": "Know your export",
     "detail": "Help page → Export my data (JSON). Your data is yours."},
]

FAQ = [
    {"q": "Why does it reply late / slow?",
     "a": "Bigger models are slower and free models can be busy. Keep Auto (the default) selected in Chat — it falls through to the next free model. Shorter questions help."},
    {"q": "Is it free? Where does my data go?",
     "a": "Free to start, no card. Your account data is stored in the app database; chat prompts go to the free AI provider that answers. Never paste passwords or codes into chat."},
    {"q": "My Facebook/Gmail/WhatsApp was hacked — help?",
     "a": "Open 🛟 Recovery (or search 'hacked'): official recovery links + checklist for Gmail, Facebook, WhatsApp, Instagram, YouTube. Never share OTP/password with anyone."},
    {"q": "How do I find a feature?",
     "a": "Use the search box at the top (Ctrl+K): type cv, invoice, medicine, expense, study, scam, video… Bangla keywords work too."},
    {"q": "Bangla or English? Dark or light?",
     "a": "Header buttons: বাংলা/English toggle and ☀/🌙 theme. Both are remembered on this browser."},
    {"q": "How do I export / back up my data?",
     "a": "Help page → Export my data downloads a JSON of your tools data. Settings → Backup database makes a full local backup."},
    {"q": "Emergency — what does the app do?",
     "a": "It shows 999 and help numbers plus message drafts. It NEVER calls automatically — you tap to call."},
    {"q": "Video maker — is it AI video?",
     "a": "Honest limit: prompt+picture slideshow/Ken Burns + editing (trim/merge/subtitles) via free ffmpeg. Not AI-generated video."},
]


@router.get("/api/v117/onboarding")
def onboarding():
    c = db()
    try:
        rows = c.execute("SELECT key FROM settings WHERE key LIKE ? AND value='1'",
                         (f"{uid()}:onboard:%",)).fetchall()
    finally:
        c.close()
    done = {r["key"].rsplit(":", 1)[-1] for r in rows}
    # Auto-check what is already true for a signed-in user, so Help never
    # shows 0/8 after account creation + real chat use.
    done.add("account")
    try:
        from backend.providers import provider_status
        if provider_status().get("usable_now"):
            done.add("model")
    except Exception:
        pass
    try:
        c = db()
        try:
            n = c.execute("SELECT COUNT(*) FROM conv_messages WHERE user_id=?",
                          (uid(),)).fetchone()[0]
            if n:
                done.add("chat")
        finally:
            c.close()
    except Exception:
        pass
    return {"steps": ONBOARDING, "done": sorted(done),
            "completed": sum(1 for s in ONBOARDING if s["id"] in done),
            "total": len(ONBOARDING), "badge": BADGE}


@router.post("/api/v117/onboarding")
async def onboarding_toggle(request: Request):
    body = await request.json()
    step, done = body.get("step"), body.get("done")
    if step not in {s["id"] for s in ONBOARDING} or not isinstance(done, bool):
        raise HTTPException(400, "unknown step or done must be true/false")
    key = f"{uid()}:onboard:{step}"
    c = db()
    if done:
        c.execute("INSERT INTO settings VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value='1'", (key, "1"))
    else:
        c.execute("DELETE FROM settings WHERE key=?", (key,))
    c.commit(); c.close()
    return {"ok": True, **{k: onboarding()[k] for k in ("completed", "total")}}


@router.get("/api/v117/help")
def help_faq():
    return {"faq": FAQ, "badge": BADGE,
            "note": "Still stuck? Use the feedback form below."}


@router.post("/api/v117/feedback")
async def add_feedback(request: Request):
    body = await request.json()
    msg = str(body.get("message", "")).strip()
    if len(msg) < 3:
        raise HTTPException(400, "write a little more feedback")
    _tables()
    fid = uuid.uuid4().hex[:12]
    c = db()
    c.execute("INSERT INTO v117_feedback VALUES(?,?,?,?,?,?)",
              (fid, uid(), str(body.get("kind", "general"))[:30], msg[:2000],
               str(body.get("page", ""))[:60], now()))
    c.commit(); c.close()
    return {"ok": True, "id": fid,
            "note": "Feedback saved — thank you."}


@router.get("/api/v117/feedback")
def list_feedback():
    _tables()
    c = db()
    rows = [dict(r) for r in c.execute(
        "SELECT id,kind,message,page,created FROM v117_feedback "
        "WHERE user_id=? ORDER BY created DESC", (uid(),))]
    c.close()
    return {"feedback": rows[:100]}


@router.get("/api/v117/export")
def export_data():
    """Per-user JSON export of v11.7 tools + safety/onboarding progress.
    Passwords, tokens and secrets are never included."""
    _tables()
    c = db()
    def rows(sql, args=(uid(),)):
        try:
            return [dict(r) for r in c.execute(sql, args)]
        except Exception:
            return []
    data = {
        "app": "AI LIFE RESCUE", "version": VERSION,
        "exported_at": now(),
        "expenses": rows("SELECT amount,category,note,spent_on FROM v117_expenses WHERE user_id=?"),
        "medicine_reminders": rows("SELECT name,dose_note,times,note FROM v117_medicine WHERE user_id=?"),
        "feedback": rows("SELECT kind,message,page,created FROM v117_feedback WHERE user_id=?"),
        "document_expiry": rows("SELECT name,doc_type,expiry_date FROM doc_expiry WHERE user_id=?"),
        "emergency_contacts": rows("SELECT name,phone,relation FROM emergency_contacts WHERE user_id=?"),
        "memory": rows("SELECT key,value,category FROM memory WHERE user_id=?"),
        "note": "Your local data export. No passwords/tokens/secrets included.",
    }
    c.close()
    return Response(
        content=json.dumps(data, ensure_ascii=False, indent=2),
        media_type="application/json",
        headers={"Content-Disposition":
                 'attachment; filename="ai-life-rescue-export.json"'})
