"""AI LIFE RESCUE v11.5 — free safety + media tools (all local, zero cost).

Safety: scam/phishing checker (heuristics, never fetches the URL),
password-strength checker (never stored/logged/echoed), digital-safety
checklist, document-expiry reminders (no document numbers accepted),
Bangla voice upgrade notes, emergency drafts (never auto-calls).

Media: video maker from prompt+picture (PIL frames + ffmpeg Ken Burns /
slideshow — NOT AI video generation), basic image edit (PIL), video edit
(trim/merge/subtitle-burn/resize 9:16/mute/replace audio via ffmpeg).
If ffmpeg is missing every video endpoint returns an honest blocked
result — nothing is faked.
"""
import base64, io, math, re, shutil, subprocess, uuid
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import RedirectResponse
from pydantic import BaseModel

from backend.hardening import db, now, uid, audit, safe_user_path
from backend.version import VERSION, BADGE

router = APIRouter(tags=["v11.5-free-tools"])
MAX_IMAGE_B64 = 12_000_000          # ~9 MB image
MAX_VIDEO_BYTES = 200_000_000       # 200 MB per upload


@router.get("/privacy.html")
@router.get("/privacy")
def privacy_redirect():
    """Canonical privacy page lives at /static/privacy.html; bare
    /privacy.html 404'd on Railway (live test 2026-12-25)."""
    return RedirectResponse(url="/static/privacy.html", status_code=307)

# ---------------------------------------------------------------- scam check
OFFICIAL = {
    "google.com", "accounts.google.com", "myaccount.google.com",
    "support.google.com", "gmail.com", "youtube.com", "www.youtube.com",
    "facebook.com", "www.facebook.com", "instagram.com", "www.instagram.com",
    "whatsapp.com", "www.whatsapp.com", "meta.com", "www.meta.com",
    "microsoft.com", "www.microsoft.com", "apple.com", "www.apple.com",
    "paypal.com", "www.paypal.com", "amazon.com", "www.amazon.com",
    # Bangladesh mobile money (official sites verified 2026-12-24):
    # bKash = bkash.com, Nagad = nagad.com.bd. Without these the real
    # sites were flagged "not bkash's official domain" (+25).
    "bkash.com", "www.bkash.com", "nagad.com.bd", "www.nagad.com.bd",
}
BRANDS = ["google", "gmail", "facebook", "instagram", "whatsapp", "youtube",
          "microsoft", "apple", "paypal", "amazon", "bkash", "nagad", "meta"]
LOOKALIKES = ["g00gle", "faceb00k", "facebok", "instagran", "lnstagram",
              "whatsap", "whats4pp", "y0utube", "micros0ft", "rnicrosoft",
              "paypa1", "amaz0n", "app1e", "bkash-", "nagad-"]
SHORTENERS = {"bit.ly", "tinyurl.com", "t.co", "goo.gl", "rb.gy", "cutt.ly",
              "shorturl.at", "is.gd", "tiny.cc", "rebrand.ly"}
TEXT_SIGNALS = [
    (r"\b(otp|one[- ]time code|verification code|pin code)\b.*\b(share|send|tell|give)\b|\b(share|send|tell|give)\b.*\b(otp|code|pin)\b",
     50, "Asks you to share an OTP/code/PIN — real companies never ask this."),
    (r"\b(password)\b.*\b(share|send|tell|confirm|verify)\b",
     30, "Asks about your password — never share it."),
    (r"\b(urgent|immediately|within \d+ (minutes|hours)|account (will be )?(deleted|closed|blocked|suspended)|last warning|act now)\b",
     15, "Urgency/threat pressure ('act now or account deleted')."),
    (r"\b(gift card|crypto|bitcoin|usdt|send money|pay (a )?fee|processing fee|release fee)\b",
     25, "Asks for money/gift cards/crypto/fees."),
    (r"\b(you (have )?won|lottery|prize|free iphone|claim your (prize|reward|money))\b",
     20, "Too-good-to-be-true prize/lottery claim."),
    (r"\b(anydesk|teamviewer|screen ?share|remote access|install this app)\b",
     25, "Asks for remote access / screen sharing."),
    (r"\b(bank|bkash|nagad|rocket)\b.*\b(blocked|verify|update|kyc)\b|\b(kyc|verify your account)\b.*\b(link|click)\b",
     15, "Bank/mobile-money verification pressure."),
    (r"\b(click (here|the link)|login (here|now)|verify now)\b",
     10, "Pushes you to click/login through their link."),
    # --- Bangla / Banglish (2026-12-24): the audience's real bKash/Nagad
    # scams arrive in Bangla/Banglish, and every pattern above is English
    # \b-regex, so those messages scored 0 = "No scam signals detected".
    # No \b around Bangla alternatives (combining marks break boundaries);
    # bare দিন ("day") only counts with কোডটা/পিনটা/OTP-টা phrasing.
    (r"(?:\botp\b|\bpin\b|\bcode\b|কোড|পিন).{0,30}(?:পাঠান|পাঠাও|বলুন|বলো|\bpathan\b|\bpathao\b|\bbolun\b|\bbolen\b)"
     r"|(?:কোডটা|কোডটি|পিনটা|\botp\s*টা\b|\b(?:otp|pin|code)\s*ta\b).{0,20}(?:দিন|\bdin\b)"
     r"|(?:পাঠান|বলুন|\bpathan\b|\bbolun\b).{0,30}(?:\botp\b|\bpin\b|\bcode\b|কোড|পিন)",
     50, "Asks you to share an OTP/code/PIN — বিকাশ/নগদ কখনো OTP বা PIN চায় না, কাউকে দেবেন না।"),
    (r"(?:পাসওয়ার্ড|\bpassword\b).{0,25}(?:পাঠান|বলুন|\bpathan\b|\bbolun\b|\bdin\b)",
     30, "Asks for your password (Bangla/Banglish) — never share it."),
    (r"(?:অ্যাকাউন্ট|একাউন্ট|\baccount\b).{0,25}(?:বন্ধ|ব্লক|\bbondho\b|\bblock\b|\bblok\b)"
     r"|বন্ধ হয়ে যাবে|ব্লক হয়ে যাবে|\bbondho hoye jabe\b|\bblock hoye jabe\b"
     r"|তাড়াতাড়ি|এখনই|\btaratari\b|\btaratary\b|\bekhoni\b",
     15, "Urgency/threat pressure in Bangla/Banglish ('অ্যাকাউন্ট বন্ধ হয়ে যাবে, তাড়াতাড়ি…')."),
    (r"(?:বিকাশ|নগদ|\bbkash\b|\bnagad\b).{0,30}(?:ভেরিফাই|আপডেট|বন্ধ|ব্লক|\bverify\b|\bupdate\b|\bkyc\b|\bbondho\b|\bblock\b)",
     15, "bKash/Nagad verification or account-block pressure — check only inside the official app."),
    (r"(?:টাকা|\btaka\b).{0,20}(?:পাঠান|পাঠাও|\bpathan\b|\bpathao\b)"
     r"|(?:ফি|চার্জ).{0,15}(?:দিন|পাঠান)|\b(?:fee|charge)\b.{0,15}\b(?:din|pathan)\b",
     20, "Asks you to send money / pay a fee (Bangla/Banglish) — verify by calling the person's known number first."),
    (r"লটারি|পুরস্কার|জিতেছেন|জিতছেন|\blottery\b|\bpurushkar\b|\bpuraskar\b|\bjitechen\b|\bjitsen\b",
     20, "Prize/lottery claim in Bangla/Banglish — real prizes never ask for a fee or OTP first."),
    (r"ক্লিক করুন|ক্লিক করো|লিংকে ঢুক|লিংকে ক্লিক|লগইন করুন"
     r"|\bclick korun\b|\bclick koro\b|\blink ?e click\b|\blogin korun\b"
     r"|\blink ?e click kore login\b|লিংকে ক্লিক করে লগইন",
     10, "Pushes you to click/login through their link (Bangla/Banglish)."),
    # --- Fix3 2026-12-25: live Day11 scenario scored 0/100. Real BD scam
    # calls say "OTP chaise" (asked for), not "OTP pathan"; impersonate
    # bKash/Nagad by phone; promise "add money chalu kore dibe".
    (r"(?:\botp\b|\bpin\b|\bpassword\b|\bcode\b|ওটিপি|পিন|পাসওয়ার্ড|কোড).{0,25}"
     r"(?:\bchaise\b|\bchaiche\b|\bchaisilo\b|\bchai\b|\bchao\b|\bchan\b|\bdao\b|\bdaw\b|\bdin\b|চাইছে|চেয়েছে|চাই|দাও|দিন)"
     r"|(?:\bchaise\b|\bchaiche\b|চাইছে|চেয়েছে).{0,25}(?:\botp\b|\bpin\b|\bpassword\b|ওটিপি|পিন|পাসওয়ার্ড)",
     40, "Asks for OTP/PIN/password (chaise/dao) — bKash/Nagad/bank NEVER ask this. Do not share, even if they know your name/number."),
    (r"(?:\bbkash\b|\bnagad\b|\brocket\b|বিকাশ|নগদ|রকেট).{0,35}"
     r"(?:\btheke call\b|\bcall kore\b|\bcall koreche\b|\bbolchi\b|\bboltesi\b|\boffice theke\b|থেকে কল|কল করে|বলছি|অফিস থেকে)"
     r"|(?:\bcall kore\b|কল করে).{0,35}(?:\bbkash\b|\bnagad\b|\brocket\b|বিকাশ|নগদ|রকেট)",
     25, "Caller claims to be bKash/Nagad/Rocket — hang up and call the official number yourself (bKash 16247) or check inside the official app."),
    (r"\badd money\b.{0,25}(?:\bchalu\b|চালু)|(?:\baccount\b|\bservice\b|অ্যাকাউন্ট|সার্ভিস).{0,20}(?:\bchalu kore\b|চালু করে)"
     r"|\bchalu kore (?:dibe|dibo|debe|dicche)\b|চালু করে (?:দিবে|দেব|দিচ্ছে)"
     r"|\bbondho hoye jabe\b.{0,30}(?:\botp\b|\bpin\b)|বন্ধ হয়ে যাবে.{0,30}(?:ওটিপি|পিন)",
     25, "Promises to 'activate' add-money/account or threatens closure unless you act — classic impersonation script. Real providers never need your OTP to activate anything."),
    # --- 2026-12-26 fault fix: fake-job fee/NID and direct NID asks
    # scored low (job + fee + NID + OTP is the standard BD fake-job
    # script; a real employer never collects fee/NID-photo/OTP up front).
    (r"(?:\bjob\b|\bchakri\b|\bniog\b|\bniyog\b|চাকরি|নিয়োগ).{0,40}"
     r"(?:\bfee\b|\btaka\b|\bnid\b|\botp\b|টাকা|এনআইডি|ওটিপি|ফি)"
     r"|(?:\bfee\b|\bnid\b|এনআইডি).{0,40}(?:\bjob\b|\bchakri\b|চাকরি|নিয়োগ)",
     35, "Job offer asks for fee/taka/NID/OTP — real jobs never collect a fee, NID photo or OTP before hiring. Verify on the company's official site/number."),
    (r"(?:\bnid\b|এনআইডি|জাতীয় পরিচয়পত্র).{0,30}"
     r"(?:\bchaise\b|\bchaiche\b|\bdao\b|\bdaw\b|\bpathan\b|\bpathao\b|\bdin\b|চাইছে|চেয়েছে|দাও|পাঠান|দিন)"
     r"|(?:\bchaise\b|\bchaiche\b|চাইছে|চেয়েছে).{0,30}(?:\bnid\b|এনআইডি)",
     40, "Asks you to send your NID — NID photo/number enables identity fraud. Do not send it to unknown people/pages; verify through official channels first."),
]


def scam_score(text):
    """(score 0-100, signals, official_domains_found) for chat safety.

    Same TEXT_SIGNALS as the scam-check endpoint plus simple official-
    domain detection, so safety_intent can warn inside chat without
    duplicating patterns. Endpoint behaviour is unchanged."""
    text = (text or "")[:5000]
    low = text.lower()
    score, signals = 0, []
    for pattern, pts, msg in TEXT_SIGNALS:
        if re.search(pattern, low):
            score += pts; signals.append(msg)
    urls = re.findall(r"https?://[^\s<>'\"]+", text)
    urls += re.findall(r"www\.[^\s<>'\"]+", text, flags=re.I)
    urls += re.findall(
        r"(?<![\w@./-])(?:[a-z0-9-]+\.)+(?:com|net|org|xyz|top|site|online|"
        r"info|io|me|link|click|live|shop|store|bd)(?:/[^\s<>'\"]*)?",
        text, flags=re.I)
    official, seen = [], set()
    for raw in urls[:5]:
        host = (urlparse(raw if "://" in raw else "https://" + raw)
                .hostname or "").lower().rstrip(".")
        if not host or host in seen:
            continue
        seen.add(host)
        if host in OFFICIAL or any(host.endswith("." + d) for d in OFFICIAL):
            official.append(host)
            continue
        if host in SHORTENERS:
            score += 15; signals.append(f"Shortened link ({host}) hides the real destination.")
        for like in LOOKALIKES:
            if like in host:
                score += 35; signals.append(f"Lookalike domain '{host}' imitates a real brand.")
                break
        for brand in BRANDS:
            if brand in host:
                score += 25
                signals.append(f"'{brand}' appears in '{host}', but that is not {brand}'s official domain.")
                break
    return min(score, 100), signals, official


class ScamIn(BaseModel):
    text: str = ""
    url: str = ""


@router.post("/api/v115/safety/scam-check")
def scam_check(b: ScamIn):
    text = (b.text or "")[:5000]
    urls = [b.url.strip()] if b.url.strip() else []
    urls += re.findall(r"https?://[^\s<>'\"]+", text)
    # Scam SMS/WhatsApp links usually have NO scheme ("bkash-verify.xyz/login",
    # "www.bkash-login.top") and the frontend sends only text, so scheme-less
    # domains were never parsed as URLs at all (2026-12-24). The lookbehind
    # keeps emails (info@nagad.com.bd) and the domain inside an https:// URL
    # from double-matching.
    urls += re.findall(r"www\.[^\s<>'\"]+", text, flags=re.I)
    urls += re.findall(
        r"(?<![\w@./-])(?:[a-z0-9-]+\.)+(?:com|net|org|xyz|top|site|online|"
        r"info|io|me|link|click|live|shop|store|bd)(?:/[^\s<>'\"]*)?",
        text, flags=re.I)
    seen, deduped = set(), []
    for u in urls:
        u = u.rstrip(".,;:!?)]}'\"")
        key = re.sub(r"^https?://", "", u.lower())
        key = key[4:] if key.startswith("www.") else key
        if u and key not in seen:
            seen.add(key); deduped.append(u)
    urls = deduped
    score, signals = 0, []
    low = text.lower()
    for pattern, pts, msg in TEXT_SIGNALS:
        if re.search(pattern, low):
            score += pts; signals.append(msg)
    for raw in urls[:5]:
        u = urlparse(raw if "://" in raw else "https://" + raw)
        host = (u.hostname or "").lower()
        if not host:
            continue
        # Subdomains of an official domain are official too (an attacker
        # cannot register secure.bkash.com); exact-match only flagged them.
        if host in OFFICIAL or any(host.endswith("." + d) for d in OFFICIAL):
            signals.append(f"{host} is an official domain — still type addresses yourself instead of clicking links in messages.")
            continue
        if re.fullmatch(r"\d{1,3}(\.\d{1,3}){3}", host):
            score += 30; signals.append(f"Link uses a raw IP address ({host}), not a real company domain.")
        if host in SHORTENERS:
            score += 15; signals.append(f"Shortened link ({host}) hides the real destination.")
        if "xn--" in host:
            score += 20; signals.append("Punycode domain (xn--) can imitate a real brand name visually.")
        if "@" in raw.split("/")[2] if len(raw.split("/")) > 2 else False:
            score += 25; signals.append("URL contains '@' — the real site is what comes after it, a classic trick.")
        if host.count(".") >= 3:
            score += 10; signals.append(f"Many subdomains ({host}) — brand names in subdomains do not make it official.")
        for like in LOOKALIKES:
            if like in host:
                score += 35; signals.append(f"Lookalike domain '{host}' imitates a real brand.")
        for brand in BRANDS:
            if brand in host and not any(host == d or host.endswith("." + d) for d in OFFICIAL):
                score += 25
                signals.append(f"'{brand}' appears in '{host}', but that is not {brand}'s official domain.")
                break
        if u.scheme == "http":
            score += 10; signals.append("Link is http (not https) — never enter passwords there.")
        if re.search(r"(login|verify|secure|update|confirm|signin)", u.path.lower()):
            score += 10; signals.append("Link path pushes login/verify on a non-official domain.")
    score = min(score, 100)
    verdict = ("HIGH RISK — looks like a scam/phishing attempt" if score >= 50 else
               "SUSPICIOUS — be careful, verify through official channels" if score >= 25 else
               "No strong scam signals found — still stay careful" if score > 0 else
               "No scam signals found by these checks — that does NOT prove it is safe")
    audit("scam_check", f"score={score}")
    return {"score": score, "verdict": verdict, "signals": signals,
            "advice": ["Do not click links or call numbers in the message.",
                       "Open the official app/site yourself by typing the address.",
                       "Never share OTP, PIN, or password with anyone.",
                       "If you already shared a code or money, use the Recovery page now and contact your bank/mobile-money provider."],
            "honest_limit": "Heuristic checker only — it never visits the link and cannot guarantee a message is safe. When unsure, treat it as a scam."}


# ---------------------------------------------------------- password strength
COMMON = {"password", "123456", "123456789", "qwerty", "abc123", "111111",
          "123123", "admin", "letmein", "welcome", "monkey", "dragon",
          "iloveyou", "bangladesh", "dhaka", "12345678", "password1",
          "football", "sunshine", "master", "shadow", "superman"}


class PasswordIn(BaseModel):
    password: str


@router.post("/api/v115/safety/password-strength")
def password_strength(b: PasswordIn):
    pw = b.password or ""
    # Never stored, logged, audited with content, or echoed back.
    tips, score = [], 0
    classes = sum(bool(re.search(p, pw)) for p in (r"[a-z]", r"[A-Z]", r"\d", r"[^A-Za-z0-9]"))
    pool = (26 if re.search(r"[a-z]", pw) else 0) + (26 if re.search(r"[A-Z]", pw) else 0) \
        + (10 if re.search(r"\d", pw) else 0) + (33 if re.search(r"[^A-Za-z0-9]", pw) else 0)
    entropy = round(len(pw) * math.log2(pool), 1) if pool and pw else 0
    if len(pw) >= 16: score += 2
    elif len(pw) >= 12: score += 1
    else: tips.append("Use at least 12 characters (16+ is better) — a passphrase of 4+ random words works well.")
    if classes >= 3: score += 1
    else: tips.append("Mix lowercase, UPPERCASE, numbers, and symbols.")
    if pw.lower() in COMMON or any(c in pw.lower() for c in ("password", "qwerty", "123456")):
        score = 0; tips.append("This contains a very common password pattern attackers try first.")
    if re.search(r"(.)\1\1", pw): tips.append("Avoid repeated characters like 'aaa'.")
    if re.search(r"(012|123|234|345|456|567|678|789|abc|bcd|cde)", pw.lower()):
        tips.append("Avoid sequences like '123' or 'abc'.")
    if entropy >= 80: score += 1
    score = max(0, min(4, score))
    label = ["Very weak", "Weak", "Fair", "Strong", "Very strong"][score]
    if score >= 3 and not tips:
        tips.append("Good. Use a different password for every account and turn on two-factor authentication.")
    return {"score": score, "label": label, "length": len(pw),
            "character_classes": classes, "entropy_bits_estimate": entropy,
            "tips": tips,
            "privacy": "Checked locally by this app only. The password was not stored, logged, or sent anywhere. Still, prefer checking a similar pattern rather than your exact real password."}


# ------------------------------------------------------- digital safety list
SAFETY_CHECKLIST = [
    {"id": "unique_passwords", "label": "Different password for every important account"},
    {"id": "two_factor", "label": "Two-factor authentication ON (Gmail, Facebook, WhatsApp, Instagram, YouTube)"},
    {"id": "recovery_info", "label": "Recovery email + phone are mine and up to date"},
    {"id": "otp_rule", "label": "I never share OTP/PIN/password with anyone, ever"},
    {"id": "official_apps", "label": "Apps installed only from official stores; links typed myself"},
    {"id": "updates", "label": "Phone/PC and browser updates are ON"},
    {"id": "screen_lock", "label": "Screen lock (PIN/fingerprint/face) on phone and PC"},
    {"id": "backup", "label": "Important photos/documents backed up in 2 places"},
    {"id": "linked_devices", "label": "WhatsApp/Facebook linked devices checked — only mine"},
    {"id": "privacy_settings", "label": "Social privacy settings reviewed (who can see posts/phone)"},
    {"id": "emergency_contacts", "label": "Emergency contacts saved in this app"},
    {"id": "doc_expiry", "label": "Document expiry dates (passport/NID/license) noted below"},
]


def _safety_progress():
    c = db()
    try:
        rows = c.execute("SELECT key FROM settings WHERE key LIKE ? AND value='1'",
                         (f"{uid()}:safety:%",)).fetchall()
    finally:
        c.close()
    done = {r["key"].rsplit(":", 1)[-1] for r in rows}
    return {"done": sorted(done), "total": len(SAFETY_CHECKLIST),
            "completed": sum(1 for i in SAFETY_CHECKLIST if i["id"] in done)}


@router.get("/api/v115/safety/checklist")
def safety_checklist():
    return {"items": SAFETY_CHECKLIST, "progress": _safety_progress()}


@router.post("/api/v115/safety/checklist")
async def safety_checklist_toggle(request: Request):
    body = await request.json()
    item, done = body.get("item"), body.get("done")
    if item not in {i["id"] for i in SAFETY_CHECKLIST} or not isinstance(done, bool):
        raise HTTPException(400, "unknown item or done must be true/false")
    key = f"{uid()}:safety:{item}"
    c = db()
    if done:
        c.execute("INSERT INTO settings VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value='1'", (key, "1"))
    else:
        c.execute("DELETE FROM settings WHERE key=?", (key,))
    c.commit(); c.close()
    return {"ok": True, "progress": _safety_progress()}


# --------------------------------------------------------- document expiry
def _ensure_doc_table():
    c = db()
    c.execute("""CREATE TABLE IF NOT EXISTS doc_expiry(
        id TEXT PRIMARY KEY, name TEXT, doc_type TEXT, expiry_date TEXT,
        remind_days INTEGER, created TEXT, user_id TEXT)""")
    c.commit(); c.close()


class DocIn(BaseModel):
    name: str
    doc_type: str = "document"
    expiry_date: str
    remind_days: int = 30


@router.get("/api/v115/safety/documents")
def list_documents():
    _ensure_doc_table()
    c = db()
    rows = [dict(r) for r in c.execute(
        "SELECT * FROM doc_expiry WHERE user_id=? ORDER BY expiry_date", (uid(),))]
    c.close()
    today = date.today()
    for r in rows:
        try:
            days = (date.fromisoformat(r["expiry_date"]) - today).days
        except ValueError:
            days = None
        r["days_left"] = days
        r["status"] = ("expired" if days is not None and days < 0 else
                       "expiring_soon" if days is not None and days <= r["remind_days"] else "ok")
    return {"documents": rows,
            "note": "Names + dates only. Never store document numbers here."}


@router.post("/api/v115/safety/documents")
async def add_document(request: Request):
    body = await request.json()
    forbidden = {"number", "doc_number", "document_number", "nid", "passport_number", "id_number"}
    if forbidden & {str(k).lower() for k in body}:
        raise HTTPException(400, "Do not store document numbers here — name and expiry date only.")
    try:
        doc = DocIn(**body)
        date.fromisoformat(doc.expiry_date)
    except Exception:
        raise HTTPException(400, "name and expiry_date (YYYY-MM-DD) required")
    if not doc.name.strip() or not (0 <= doc.remind_days <= 365):
        raise HTTPException(400, "name required; remind_days 0-365")
    _ensure_doc_table()
    did = uuid.uuid4().hex[:12]
    c = db()
    c.execute("INSERT INTO doc_expiry VALUES(?,?,?,?,?,?,?)",
              (did, doc.name.strip()[:80], doc.doc_type.strip()[:40],
               doc.expiry_date, doc.remind_days, now(), uid()))
    c.commit(); c.close()
    return {"ok": True, "id": did}


@router.delete("/api/v115/safety/documents/{did}")
def delete_document(did: str, confirm: bool = False):
    if not confirm:
        raise HTTPException(400, "Sensitive action: pass ?confirm=true")
    _ensure_doc_table()
    c = db()
    c.execute("DELETE FROM doc_expiry WHERE id=? AND user_id=?", (did, uid()))
    c.commit(); c.close()
    return {"ok": True}


# ------------------------------------------------------------- voice + 999
@router.get("/api/v115/safety/voice-notes")
def voice_notes():
    return {
        "title": "Bangla voice — free options, honest limits",
        "options": [
            {"name": "Browser voice (built in, free)",
             "detail": "This app uses your browser's speechSynthesis. Bangla (bn-BD) quality depends on voices installed on YOUR device — Chrome/Edge on Windows usually offer more voices. If Bangla sounds wrong or silent, your device likely has no Bangla voice installed.",
             "steps": ["Windows: Settings → Time & language → Speech → Add voices → Bangla, then restart the browser.",
                       "Use the 'Test Bangla voice' button on the Safety page."]},
            {"name": "edge-tts (free, needs internet)",
             "detail": "Microsoft Edge neural voices via the free edge-tts Python package include Bangla voices and sound much better, but it is an online service (text is sent to Microsoft) and is NOT bundled with this app. Install only if you accept that: pip install edge-tts.",
             "steps": ["pip install edge-tts", "edge-tts --voice bn-BD-NabanitaNeural --text \"আসসালামু আলাইকুম\" --write-media out.mp3"]},
            {"name": "Piper (free, offline)",
             "detail": "Piper is a free offline neural TTS. Voice availability for Bangla varies by release — check the official Piper voices list before relying on it. Not bundled; model files are separate downloads.",
             "steps": ["See github.com/rhasspy/piper for install + voice list."]},
        ],
        "honest_limit": "No Bangla voice is bundled with AI LIFE RESCUE today, and quality on your PC is NOT VERIFIED until you run the test button. Nothing here costs money.",
    }


class EmergencyIn(BaseModel):
    situation: str = ""
    location_text: str = ""


@router.post("/api/v115/safety/emergency-draft")
def emergency_draft(b: EmergencyIn):
    sit = b.situation.strip()[:200] or "I need urgent help"
    loc = b.location_text.strip()[:200]
    loc_en = f" My location: {loc}." if loc else " I will share my live location from my phone maps app."
    loc_bn = f" আমার অবস্থান: {loc}।" if loc else " আমি ফোনের ম্যাপ থেকে লাইভ লোকেশন শেয়ার করছি।"
    return {
        "call": {"number": "999", "tel": "tel:999",
                 "label": "Call 999 (Bangladesh national emergency)",
                 "note": "This app NEVER calls automatically. Tap only if you decide to call."},
        "message_draft_en": f"Emergency: {sit}.{loc_en} Please help / call me back urgently.",
        "message_draft_bn": f"জরুরি: {sit}।{loc_bn} দয়া করে সাহায্য করুন / জরুরি কল করুন।",
        "location_share_steps": [
            "Android Google Maps: tap your blue dot → Share your location → choose contact → Share.",
            "WhatsApp: open chat → attach (+) → Location → Share live location.",
            "Also say a nearby landmark/road name in your message — GPS can be imprecise."],
        "never_auto_call": True,
    }


# ------------------------------------------------------------------- media
def _ffmpeg():
    return shutil.which("ffmpeg")


def _save_output(rel: str) -> Path:
    f = safe_user_path(rel, write=True)
    f.parent.mkdir(parents=True, exist_ok=True)
    return f


def _decode_image(b64: str):
    if not b64 or len(b64) > MAX_IMAGE_B64:
        raise HTTPException(400, "image missing or too large (max ~9 MB)")
    try:
        raw = base64.b64decode(b64.split(",", 1)[-1], validate=True)
        from PIL import Image
        img = Image.open(io.BytesIO(raw)); img.verify()
        img = Image.open(io.BytesIO(raw)).convert("RGB")
    except Exception:
        raise HTTPException(400, "not a valid image")
    if img.width * img.height > 40_000_000:
        raise HTTPException(400, "image too large (max 40 megapixels)")
    return img


def _run_ffmpeg(cmd, timeout=300):
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    return r


class ImageEditIn(BaseModel):
    image_base64: str
    width: int = 0
    height: int = 0
    rotate: int = 0
    flip_horizontal: bool = False
    grayscale: bool = False
    brightness: float = 1.0
    contrast: float = 1.0
    saturation: float = 1.0
    crop_percent: int = 0
    text: str = ""


@router.post("/api/v115/media/image-edit")
def image_edit(b: ImageEditIn):
    from PIL import Image, ImageDraw, ImageEnhance, ImageFont, ImageOps
    img = _decode_image(b.image_base64)
    ops = []
    if 0 < b.crop_percent < 90:
        m = int(min(img.size) * b.crop_percent / 200)
        img = img.crop((m, m, img.width - m, img.height - m)); ops.append("crop")
    if b.rotate:
        img = img.rotate(-b.rotate % 360, expand=True); ops.append(f"rotate{b.rotate}")
    if b.flip_horizontal:
        img = ImageOps.mirror(img); ops.append("flip")
    if b.width or b.height:
        w = b.width or int(img.width * b.height / img.height)
        h = b.height or int(img.height * b.width / img.width)
        if not (16 <= w <= 4096 and 16 <= h <= 4096):
            raise HTTPException(400, "width/height must be 16-4096")
        img = img.resize((w, h)); ops.append(f"resize{w}x{h}")
    for name, factor, cls in (("brightness", b.brightness, ImageEnhance.Brightness),
                              ("contrast", b.contrast, ImageEnhance.Contrast),
                              ("saturation", b.saturation, ImageEnhance.Color)):
        if factor != 1.0:
            if not (0.1 <= factor <= 3.0):
                raise HTTPException(400, f"{name} must be 0.1-3.0")
            img = cls(img).enhance(factor); ops.append(name)
    if b.grayscale:
        img = ImageOps.grayscale(img).convert("RGB"); ops.append("grayscale")
    if b.text.strip():
        d = ImageDraw.Draw(img, "RGBA")
        try:
            font = ImageFont.load_default(size=max(18, img.width // 24))
        except Exception:
            font = ImageFont.load_default()
        d.rectangle([0, img.height - max(60, img.height // 8), img.width, img.height],
                    fill=(0, 0, 0, 160))
        d.multiline_text((16, img.height - max(60, img.height // 8) + 10),
                         b.text.strip()[:200], fill=(255, 255, 255), font=font)
        ops.append("text")
    rel = f"studio/edited-{uuid.uuid4().hex[:12]}.png"
    img.save(_save_output(rel))
    return {"ok": True, "path": rel, "download": f"/api/files/download?path={rel}",
            "width": img.width, "height": img.height, "operations": ops,
            "engine": "local Pillow edit (free, not AI generation)"}


class VideoMakeIn(BaseModel):
    prompt: str
    image_base64: str = ""
    seconds: int = 5
    aspect: str = "9:16"
    motion: str = "zoom"  # zoom | static


@router.post("/api/v115/media/video-maker")
def video_maker(b: VideoMakeIn):
    if not b.prompt.strip():
        raise HTTPException(400, "prompt text required")
    if not _ffmpeg():
        return {"ok": False, "blocked": True,
                "error": "ffmpeg not found. Install free ffmpeg (ffmpeg.org), then retry. No video faked."}
    sizes = {"9:16": (720, 1280), "16:9": (1280, 720), "1:1": (1080, 1080)}
    if b.aspect not in sizes:
        raise HTTPException(400, "aspect must be 9:16, 16:9, or 1:1")
    seconds = max(2, min(30, b.seconds))
    w, h = sizes[b.aspect]
    from PIL import Image, ImageDraw, ImageFont, ImageOps
    if b.image_base64:
        frame = ImageOps.fit(_decode_image(b.image_base64), (w, h))
        source = "your picture"
    else:
        from backend.phase3 import _art
        frame = _art(b.prompt, w, h, "")
        source = "local PIL placeholder art (NOT AI diffusion)"
    d = ImageDraw.Draw(frame, "RGBA")
    try:
        font = ImageFont.load_default(size=max(24, w // 20))
    except Exception:
        font = ImageFont.load_default()
    d.rectangle([0, h - max(110, h // 6), w, h], fill=(0, 0, 0, 165))
    d.multiline_text((24, h - max(110, h // 6) + 18), b.prompt.strip()[:220],
                     fill=(255, 255, 255), font=font)
    gid = uuid.uuid4().hex[:12]
    frame_rel = f"studio/vmaker-{gid}.png"
    frame_path = _save_output(frame_rel); frame.save(frame_path)
    rel = f"studio/vmaker-{gid}.mp4"; out = _save_output(rel)
    fps = 30
    if b.motion == "zoom":
        vf = (f"scale={w*2}:{h*2},zoompan=z='min(zoom+0.0015,1.25)':d={seconds*fps}"
              f":s={w}x{h}:fps={fps}")
        cmd = ["ffmpeg", "-y", "-loop", "1", "-i", str(frame_path),
               "-vf", vf, "-t", str(seconds), "-c:v", "libx264",
               "-pix_fmt", "yuv420p", str(out)]
    else:
        cmd = ["ffmpeg", "-y", "-loop", "1", "-i", str(frame_path),
               "-t", str(seconds), "-r", str(fps), "-c:v", "libx264",
               "-pix_fmt", "yuv420p", str(out)]
    r = _run_ffmpeg(cmd)
    if r.returncode != 0 or not out.exists():
        return {"ok": False, "blocked": True, "error": (r.stderr or "ffmpeg failed")[-500:]}
    return {"ok": True, "path": rel, "download": f"/api/files/download?path={rel}",
            "seconds": seconds, "aspect": b.aspect, "source": source,
            "engine": "ffmpeg Ken Burns/slideshow from a still picture — NOT AI video generation. "
                      "Real AI video needs a cloud tool or heavy local GPU model; never faked here."}


async def _store_upload(file: UploadFile, suffixes) -> Path:
    name = (file.filename or "upload").lower()
    ext = Path(name).suffix
    if ext not in suffixes:
        raise HTTPException(400, f"file type {ext or '?'} not allowed; use {sorted(suffixes)}")
    data = await file.read()
    if not data or len(data) > MAX_VIDEO_BYTES:
        raise HTTPException(400, "file empty or over 200 MB")
    rel = f"studio/upload-{uuid.uuid4().hex[:12]}{ext}"
    f = _save_output(rel); f.write_bytes(data)
    return f


def _blocked():
    return {"ok": False, "blocked": True,
            "error": "ffmpeg not found. Install free ffmpeg (ffmpeg.org), then retry. Nothing was faked."}


@router.get("/api/v115/media/status")
def media_status():
    return {"ffmpeg": bool(_ffmpeg()), "version": VERSION, "badge": BADGE,
            "tools": ["video maker (prompt+picture)", "image edit", "video trim",
                      "video merge", "burn subtitles", "resize 9:16",
                      "mute / replace audio"],
            "honest_limit": "All local + free. Video = ffmpeg slideshow/Ken Burns/editing, "
                            "NOT AI video generation. Image = Pillow edits / placeholder art, NOT AI diffusion."}


@router.post("/api/v115/media/video-trim")
async def video_trim(file: UploadFile = File(...), start: float = Form(0),
                     end: float = Form(0)):
    if not _ffmpeg(): return _blocked()
    if start < 0 or (end and end <= start):
        raise HTTPException(400, "end must be after start")
    src = await _store_upload(file, {".mp4", ".mov", ".mkv", ".webm"})
    rel = f"studio/trim-{uuid.uuid4().hex[:12]}.mp4"; out = _save_output(rel)
    cmd = ["ffmpeg", "-y", "-ss", str(start), "-i", str(src)]
    if end: cmd += ["-t", str(end - start)]
    cmd += ["-c:v", "libx264", "-c:a", "aac", "-pix_fmt", "yuv420p", str(out)]
    r = _run_ffmpeg(cmd)
    if r.returncode != 0 or not out.exists():
        return {"ok": False, "blocked": True, "error": (r.stderr or "ffmpeg failed")[-500:]}
    return {"ok": True, "path": rel, "download": f"/api/files/download?path={rel}", "engine": "ffmpeg trim"}


@router.post("/api/v115/media/video-merge")
async def video_merge(files: list[UploadFile] = File(...)):
    if not _ffmpeg(): return _blocked()
    if len(files) < 2:
        raise HTTPException(400, "merge needs at least 2 videos")
    if len(files) > 10:
        raise HTTPException(400, "max 10 videos per merge")
    srcs = [await _store_upload(f, {".mp4", ".mov", ".mkv", ".webm"}) for f in files]
    rel = f"studio/merge-{uuid.uuid4().hex[:12]}.mp4"; out = _save_output(rel)
    cmd = ["ffmpeg", "-y"]
    for s in srcs: cmd += ["-i", str(s)]
    n = len(srcs)
    filt = "".join(f"[{i}:v][{i}:a]" for i in range(n)) + f"concat=n={n}:v=1:a=1[v][a]"
    r = _run_ffmpeg(cmd + ["-filter_complex", filt, "-map", "[v]", "-map", "[a]",
                           "-c:v", "libx264", "-c:a", "aac", "-pix_fmt", "yuv420p", str(out)])
    if r.returncode != 0 or not out.exists():
        # retry without audio (some clips may have none)
        filt_v = "".join(f"[{i}:v]" for i in range(n)) + f"concat=n={n}:v=1:a=0[v]"
        r = _run_ffmpeg(cmd + ["-filter_complex", filt_v, "-map", "[v]",
                               "-c:v", "libx264", "-pix_fmt", "yuv420p", str(out)])
    if r.returncode != 0 or not out.exists():
        return {"ok": False, "blocked": True,
                "error": "merge failed (clips may have different sizes/codecs): " + (r.stderr or "")[-400:]}
    return {"ok": True, "path": rel, "download": f"/api/files/download?path={rel}",
            "clips": n, "engine": "ffmpeg concat merge"}


@router.post("/api/v115/media/video-subtitles")
async def video_subtitles(file: UploadFile = File(...),
                          subtitles: UploadFile = File(...)):
    if not _ffmpeg(): return _blocked()
    src = await _store_upload(file, {".mp4", ".mov", ".mkv", ".webm"})
    sub = await _store_upload(subtitles, {".srt", ".ass", ".vtt"})
    rel = f"studio/subbed-{uuid.uuid4().hex[:12]}.mp4"; out = _save_output(rel)
    sub_esc = str(sub).replace("\\", "/").replace(":", "\\:").replace("'", "\\'")
    r = _run_ffmpeg(["ffmpeg", "-y", "-i", str(src),
                     "-vf", f"subtitles='{sub_esc}'",
                     "-c:v", "libx264", "-c:a", "copy", "-pix_fmt", "yuv420p", str(out)])
    if r.returncode != 0 or not out.exists():
        return {"ok": False, "blocked": True, "error": (r.stderr or "ffmpeg failed")[-500:]}
    return {"ok": True, "path": rel, "download": f"/api/files/download?path={rel}",
            "engine": "ffmpeg burned-in subtitles (needs libass in your ffmpeg build)"}


@router.post("/api/v115/media/video-resize")
async def video_resize(file: UploadFile = File(...), aspect: str = Form("9:16")):
    if not _ffmpeg(): return _blocked()
    sizes = {"9:16": (720, 1280), "16:9": (1280, 720), "1:1": (1080, 1080)}
    if aspect not in sizes:
        raise HTTPException(400, "aspect must be 9:16, 16:9, or 1:1")
    w, h = sizes[aspect]
    src = await _store_upload(file, {".mp4", ".mov", ".mkv", ".webm"})
    rel = f"studio/resize-{uuid.uuid4().hex[:12]}.mp4"; out = _save_output(rel)
    vf = (f"scale={w}:{h}:force_original_aspect_ratio=decrease,"
          f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1")
    r = _run_ffmpeg(["ffmpeg", "-y", "-i", str(src), "-vf", vf,
                     "-c:v", "libx264", "-c:a", "aac", "-pix_fmt", "yuv420p", str(out)])
    if r.returncode != 0 or not out.exists():
        return {"ok": False, "blocked": True, "error": (r.stderr or "ffmpeg failed")[-500:]}
    return {"ok": True, "path": rel, "download": f"/api/files/download?path={rel}",
            "aspect": aspect, "engine": "ffmpeg resize with padding (no stretching)"}


@router.post("/api/v115/media/video-audio")
async def video_audio(file: UploadFile = File(...), mode: str = Form("mute"),
                      audio: UploadFile = File(None)):
    if not _ffmpeg(): return _blocked()
    if mode not in ("mute", "replace"):
        raise HTTPException(400, "mode must be mute or replace")
    src = await _store_upload(file, {".mp4", ".mov", ".mkv", ".webm"})
    rel = f"studio/audio-{uuid.uuid4().hex[:12]}.mp4"; out = _save_output(rel)
    if mode == "mute":
        cmd = ["ffmpeg", "-y", "-i", str(src), "-c:v", "copy", "-an", str(out)]
    else:
        if audio is None:
            raise HTTPException(400, "replace mode needs an audio file")
        aud = await _store_upload(audio, {".mp3", ".wav", ".m4a", ".aac", ".ogg"})
        cmd = ["ffmpeg", "-y", "-i", str(src), "-i", str(aud),
               "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac",
               "-shortest", str(out)]
    r = _run_ffmpeg(cmd)
    if r.returncode != 0 or not out.exists():
        return {"ok": False, "blocked": True, "error": (r.stderr or "ffmpeg failed")[-500:]}
    return {"ok": True, "path": rel, "download": f"/api/files/download?path={rel}",
            "mode": mode, "engine": "ffmpeg audio " + mode}
