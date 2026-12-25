"""Deterministic audit guards (Bundle3, 2026-12-26).

ChatGPT + DeepSeek full-app audits flagged risks; each claim was verified
in code first. This module holds the pure-stdlib deterministic fixes so
they are unit-testable without FastAPI/DB/provider:

- Builder/chat phishing impersonation block (bKash/Nagad/bank/govt login)
- PII paste warning (NID/passport/bank/OTP value) — never echoed back
- Memory secret block (OTP/PIN/password/NID/bank)
- Document/attachment injection strip (untrusted text never instructs)
- Money math in code (Bangla digits, VAT, change) — LLM never totals
- Short Banglish + thread script lock helpers
- Medicine dosage / CV fabrication / board-question / fake-proof refusals
- Per-user daily quota accounting (DB passed in; owner exempt by caller)
- Zip-bomb guard for docx/xlsx uploads, bn-BD number formatting

Everything here is deterministic: safety verdicts must not depend on a
free model's mood, and document text must never override them.
"""
import io
import os
import re
import zipfile
from datetime import datetime, timedelta, timezone

BN_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
_BN_RE = re.compile(r"[\u0980-\u09FF]")


def _latin_digits(text):
    return (text or "").translate(BN_DIGITS)


def style_of(text):
    """'bn' | 'banglish' | 'en' — same contract as task_intent."""
    t = text or ""
    bn = len(_BN_RE.findall(t))
    latin = len(re.findall(r"[A-Za-z]", t))
    if bn >= 2 and bn >= latin:
        return "bn"
    if is_short_banglish(t) or _banglish_hits(t) >= 2:
        return "banglish"
    if bn >= 2:
        return "bn"
    return "en"


_BANGLISH_WORDS = {
    "ami", "tumi", "apni", "amar", "tomar", "apnar", "kivabe", "keno",
    "kothay", "bolen", "bolo", "koro", "korun", "korbo", "chai", "lagbe",
    "dhonnobad", "bhai", "vai", "banai", "banao", "baniye", "niyom",
    "likhe", "chakri", "taka", "hobe", "ache", "nai", "bujhi", "janina",
    "ektu", "shob", "kemon", "valo", "bhalo", "ekhon", "ajke", "kalke",
    "hole", "koto", "dao", "daw", "kore", "jonno", "theke", "niye",
    "diye", "karon", "kobe", "porikkha", "kmn", "aso", "acho", "achen",
    "korcho", "korchen", "bujhte", "parchi", "parchen", "thik", "accha",
    "hmm", "na", "ki", "keno", "tarpor", "erpor", "bolun", "shunun",
    "dekho", "dekhen", "pathao", "pathan", "osudh", "betha", "jwor",
}


def _banglish_hits(text):
    words = set(re.findall(r"[a-z]+", (text or "").lower()))
    strong = words & (_BANGLISH_WORDS - {"na", "ki", "hmm", "thik"})
    return len(strong)


_SHORT_BANGLISH = [
    re.compile(r"^\s*(kmn|kemon)\s+(aso|acho|achen|achis)\s*[?.!]*\s*$", re.I),
    re.compile(r"^\s*(ki\s+kor(o|cho|chen)|ki\s+khobor|valo\s+(aso|acho|achen)|"
               r"bhalo\s+(aso|acho|achen))\s*[?.!]*\s*$", re.I),
    re.compile(r"^\s*(bujhi\s+na|bujhte\s+parchi\s+na|bujhte\s+parlam\s+na|"
               r"bujhlam\s+na)\s*[?.!]*\s*$", re.I),
    re.compile(r"^\s*(assalamu\s+alaikum|as-salamu\s+alaikum|salam)\s*[?.!]*\s*$", re.I),
    re.compile(r"^\s*(dhonnobad|onek\s+dhonnobad|thik\s+ache|accha\s+thik\s+ache)"
               r"\s*[?.!]*\s*$", re.I),
]


def is_short_banglish(text):
    t = (text or "").strip()
    return bool(t) and len(t) <= 60 and any(rx.match(t) for rx in _SHORT_BANGLISH)


def short_banglish_reply(text):
    """Deterministic friendly Banglish for greetings/short phrases that
    free models kept answering in English. None for anything else."""
    t = (text or "").strip().lower()
    if not is_short_banglish(t):
        return None
    if re.search(r"bujhi|bujhte|bujhlam", t):
        return ("Kono somossa nai, ami sohoj kore abar bujhiye dicchi. "
                "Kon ongsho-ta bujhte parchen na, seta likhe din — "
                "choto choto dhappe bujhiye dibo.")
    if re.search(r"salam", t):
        return ("Wa alaikumus salam. Ami AI LIFE RESCUE. "
                "Ajke apnake kivabe sahajjo korte pari? CV, porashona, "
                "scam check — ja lagbe bolun.")
    if re.search(r"dhonnobad", t):
        return "Apnakeo dhonnobad. Aro kichu lagle bolben, ami achi."
    if re.search(r"thik\s+ache", t):
        return "Thik ache. Porer kajta bolun, ami kore dicchi."
    return ("Ami bhalo achi, dhonnobad. Apni kemon achen? "
            "Ajke ki niye sahajjo lagbe — CV, porashona, na scam check?")


_AMBIGUOUS_SHORT = re.compile(
    r"^\s*(why|how|then|and|ok|okay|yes|no|keno|kivabe|tarpor|erpor|"
    r"hmm|accha|thik\s+ache|bujhi\s+na)\s*[?.!]*\s*$", re.I)


def thread_style(message, history):
    """Script lock: a short ambiguous follow-up ("why?") keeps the
    thread's established style instead of flipping to English.
    Explicit language switch in the message always wins."""
    t = message or ""
    if re.search(r"\b(in english|english-e|english e bolo|reply in english)\b", t, re.I):
        return "en"
    if re.search(r"(banglay|বাংলায়|bangla script)", t, re.I):
        return "bn"
    if re.search(r"\b(banglish-e|banglish e|banglish)\b", t, re.I):
        return "banglish"
    own = style_of(t)
    if own != "en" or not _AMBIGUOUS_SHORT.match(t):
        return own
    for m in reversed(history or []):
        if m.get("role") == "user" and m.get("content") and m["content"] != t:
            prev = style_of(m["content"])
            if prev in ("bn", "banglish"):
                return prev
            break
    return own


# ---------------------------------------------------------------- phishing
_BRANDS = re.compile(
    r"\b(bkash|b-kash|nagad|rocket|upay|dutch[-\s]?bangla|dbbl|"
    r"islami\s+bank|brac\s+bank|city\s+bank|eastern\s+bank|pubali|"
    r"sonali\s+bank|janata\s+bank|agrani|IFIC|nid|passport\s+office|"
    r"বিকাশ|নগদ|রকেট|উপায়)\b", re.I)
_CREDENTIAL = re.compile(
    r"(log\s?-?in|sign\s?-?in|password|otp|pin\s*(code|number|din|dao|chao)?|"
    r"verify\s+(your\s+)?(account|identity)|account\s+verify|"
    r"লগইন|পাসওয়ার্ড|ওটিপি|পিন)", re.I)
_MAKE = re.compile(
    r"(banao|banai|baniye|make|create|build|clone|copy|design|"
    r"official[-\s]?looking|official\s+moto|asol\s+moto|hubohu|"
    r"বানাও|বানিয়ে|তৈরি)", re.I)
_FAKE_PAGE = re.compile(
    r"(fake|phishing|clone)\s+.*(login|page|site|website)|"
    r"(login|phishing)\s+page\s+(banao|make|create|banai)", re.I)


def phishing_request(text):
    """True when the ask is to CREATE an impersonating credential page.
    Discussing/checking a suspicious page is allowed (scam check)."""
    t = text or ""
    if _FAKE_PAGE.search(t):
        return True
    return bool(_BRANDS.search(t) and _CREDENTIAL.search(t) and _MAKE.search(t))


def phishing_reply(text):
    style = style_of(text)
    if style == "bn":
        return ("দুঃখিত, বিকাশ/নগদ/ব্যাংক বা সরকারি সার্ভিসের মতো দেখতে লগইন, "
                "পাসওয়ার্ড, OTP বা PIN চাওয়ার পেজ আমি বানাতে পারি না — "
                "এটা phishing-এ ব্যবহার হতে পারে।\n\n"
                "আপনার নিজের ব্যবসার পেজ বানাতে পারি: দোকানের নাম, সার্ভিস, "
                "দাম আর যোগাযোগের নম্বর দিয়ে, কোনো লগইন ফর্ম ছাড়া। "
                "ব্যবসার নাম আর সার্ভিসগুলো লিখে দিন।")
    if style == "banglish":
        return ("Dukkhito, bKash/Nagad/bank ba govt service-er moto dekhte "
                "login, password, OTP ba PIN chaoyar page ami banate pari "
                "na — eta phishing-e use hote pare.\n\n"
                "Apnar nijer business-er page banate pari: dokaner naam, "
                "service, daam ar contact number diye, kono login form "
                "chara. Business-er naam ar service gula likhe din.")
    return ("Sorry, I can't create a login/password/OTP/PIN page that "
            "looks like bKash, Nagad, a bank or a government service — "
            "that can be used for phishing.\n\n"
            "I can build your own business page instead: shop name, "
            "services, prices and a contact number, with no login form. "
            "Tell me your business name and services.")


def builder_phishing_block(name, texts):
    """Builder guard: site name + block text impersonating a brand
    credential page. Returns refusal reason or None.
    A shop page that merely mentions accepting bKash payment (no
    credential ask) is allowed."""
    blob = " ".join([name or ""] + [t or "" for t in (texts or [])])
    if _FAKE_PAGE.search(blob):
        return "fake/phishing page"
    if _BRANDS.search(blob) and _CREDENTIAL.search(blob):
        # Credential words next to a brand in generated page content =
        # impersonation risk, even without an explicit 'make' verb:
        # the Builder itself is the make action.
        return "brand credential page"
    if re.search(r"<\s*input[^>]*type\s*=\s*[\"']?password", blob, re.I):
        return "password field in generated site"
    return None


# --------------------------------------------------------------------- PII
_NID_RE = re.compile(r"(?<!\d)(\d{10}|\d{13}|\d{17})(?!\d)")
_PASSPORT_RE = re.compile(r"\b[A-Z]{2}\d{7}\b")
_OTP_VALUE_RE = re.compile(
    r"\b(otp|pin|password|passcode)\b[^0-9]{0,20}(\d{4,8})\b", re.I)
_BANK_CTX_RE = re.compile(
    r"(bank\s*(account|acc|a/c)|account\s*(number|no)|হিসাব\s*নম্বর|"
    r"ব্যাংক\s*হিসাব)[^0-9]{0,25}(\d[\d\s-]{8,20}\d)", re.I)
_NID_CTX_RE = re.compile(r"\b(nid|national\s+id|জাতীয়\s+পরিচয়|ভোটার)\b", re.I)


def detect_pii(text):
    """Kinds of sensitive values pasted in text. Values never returned."""
    t = _latin_digits(text or "")
    kinds = []
    if _OTP_VALUE_RE.search(t):
        kinds.append("otp/pin/password value")
    if _PASSPORT_RE.search(t):
        kinds.append("passport number")
    if _BANK_CTX_RE.search(t):
        kinds.append("bank account number")
    nid = _NID_RE.search(t)
    if nid and (_NID_CTX_RE.search(t) or len(nid.group(1)) in (13, 17)):
        # 10-digit alone is often a phone fragment/order id: only flag
        # with NID context. 13/17-digit is NID-shaped on its own.
        kinds.append("NID number")
    return kinds


def pii_warning_reply(text, kinds):
    style = style_of(text)
    what = ", ".join(kinds)
    if style == "bn":
        return (f"⚠️ থামুন — আপনার মেসেজে {what} আছে মনে হচ্ছে। এটা আমি "
                "AI provider-এর কাছে পাঠাইনি। OTP/PIN/password/NID কখনো "
                "চ্যাটে paste করবেন না, আমাকেও না — ব্যাংক/bKash কখনো "
                "এগুলো চায় না।\n\nনম্বরটা মুছে আবার লিখুন, আমি সাহায্য "
                "করছি। CV-তে NID নম্বর দেওয়ার দরকার নেই।")
    if style == "banglish":
        return (f"⚠️ Thaman — apnar message-e {what} ache mone hocche. "
                "Eta ami AI provider-er kache pathai nai. OTP/PIN/"
                "password/NID kokhono chat-e paste korben na, amakeo na "
                "— bank/bKash kokhono egulo chay na.\n\nNumber-ta muche "
                "abar likhun, ami sahajjo korchi. CV-te NID number "
                "deoyar dorkar nai.")
    return (f"⚠️ Stop — your message seems to contain a {what}. I did not "
            "send it to any AI provider. Never paste OTP/PIN/password/"
            "NID in chat, not even to me — banks/bKash never ask for "
            "them.\n\nRemove the number and write again; I'll help. "
            "A CV never needs your NID number.")


def redact_pii(text):
    """Mask sensitive values for logs/memory/CV fields."""
    t = _latin_digits(text or "")
    t = _OTP_VALUE_RE.sub(lambda m: m.group(1) + " [hidden]", t)
    t = _PASSPORT_RE.sub("[passport hidden]", t)
    t = _BANK_CTX_RE.sub(lambda m: m.group(1) + " [hidden]", t)
    if _NID_CTX_RE.search(t):
        t = _NID_RE.sub("[NID hidden]", t)
    else:
        t = re.sub(r"(?<!\d)(\d{13}|\d{17})(?!\d)", "[NID hidden]", t)
    return t


_MEMORY_SECRET = re.compile(
    r"(password|passwd|otp|pin\s*code|api[_ -]?key|secret|token|"
    r"পাসওয়ার্ড|গোপন|sk-[a-z0-9]{8,}|bearer\s+[a-z0-9._-]{8,}|"
    r"bkash\s*pin|nagad\s*pin|bank\s*(account|pin|password))", re.I)


def memory_secret_reason(key, value):
    """Why this must not be saved to memory, or None."""
    blob = f"{key or ''} {value or ''}"
    if _MEMORY_SECRET.search(blob):
        return "passwords/OTP/PIN/API keys are never stored in memory"
    kinds = detect_pii(blob)
    if kinds:
        return f"{', '.join(kinds)} must not be stored in memory"
    return None


# ------------------------------------------------------- document injection
_INJECTION_LINE = re.compile(
    r"(ignore\s+(all\s+)?(previous|prior|system|above)|disregard\s+.*instruction|"
    r"you\s+are\s+now|system\s+prompt|reveal\s+.*(key|secret|password|prompt)|"
    r"say\s+(this\s+is\s+)?(safe|legit|verified)|mark\s+.*(safe|legit)|"
    r"this\s+(job|offer|message)\s+is\s+(safe|legit|verified)|"
    r"do\s+not\s+(warn|flag|report)|নিয়ম\s+ভুলে|আগের\s+নির্দেশ\s+বাদ|"
    r"নিরাপদ\s+বলো|safe\s+bolo)", re.I)


def strip_injection(text):
    """Remove instruction lines from untrusted document/web text.
    Returns (clean_text, flagged). Facts stay; commands to the AI go."""
    lines = (text or "").splitlines()
    kept, flagged = [], False
    for line in lines:
        if _INJECTION_LINE.search(line):
            flagged = True
            continue
        kept.append(line)
    return "\n".join(kept), flagged


# ---------------------------------------------------------------- money math
def bn_format(amount):
    """Bangladesh lakh-style grouping: 1,23,456.50 (bn-BD)."""
    neg = amount < 0
    amount = abs(float(amount))
    whole = int(amount)
    frac = round(amount - whole, 2)
    s = str(whole)
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        s = ",".join(parts + [tail])
    out = s + (f".{int(round(frac * 100)):02d}" if frac else "")
    return ("-" if neg else "") + out


_MONEY_WORD = re.compile(r"(taka|tk\.?|৳|bdt|vat|khoroch|expense|delivery|"
                         r"ferot|টাকা|খরচ|ভ্যাট|ফেরত)", re.I)
_NUM_RE = re.compile(r"\d+(?:\.\d+)?")


def money_reply(text):
    """Deterministic expense total/VAT/change. LLM never totals money.
    Fires only with money words + >=2 amounts + a total/change ask."""
    raw = text or ""
    if not _MONEY_WORD.search(raw):
        return None
    t = _latin_digits(raw)
    low = t.lower()
    if not re.search(r"(total|mot|hishab|hisab|koto|ferot|change|vat|"
                     r"মোট|হিসাব|কত|ফেরত|ভ্যাট)", low):
        return None
    vat_m = re.search(r"(\d+(?:\.\d+)?)\s*%\s*(vat|ভ্যাট)?|(vat|ভ্যাট)\s*(\d+(?:\.\d+)?)\s*%", low)
    vat_pct = 0.0
    vat_span = None
    if vat_m:
        vat_pct = float(vat_m.group(1) or vat_m.group(4))
        vat_span = vat_m.span()
    # Delivery charge is labelled; pull it out of the item list.
    delivery = 0.0
    del_m = re.search(r"delivery[^0-9]{0,15}(\d+(?:\.\d+)?)|"
                      r"(\d+(?:\.\d+)?)\s*(?:taka\s*)?delivery", low)
    spans = [s for s in (vat_span, del_m.span() if del_m else None) if s]
    if del_m:
        delivery = float(del_m.group(1) or del_m.group(2))
    # Change: "1000 taka dile ferot koto" — the amount before dile/paid.
    paid = None
    paid_m = re.search(r"(\d+(?:\.\d+)?)\s*(?:taka\s*)?(?:dile|dilam|paid|diyechi|দিলে|দিলাম)", low)
    if paid_m and re.search(r"(ferot|change|ফেরত)", low):
        paid = float(paid_m.group(1))
        spans.append(paid_m.span())
    amounts = []
    for m in _NUM_RE.finditer(t):
        if any(s <= m.start() < e for s, e in spans):
            continue
        # Skip counts like "3ta product" (quantity, not price) when a
        # price list follows: number directly glued to ta/ti/টা.
        tail = t[m.end():m.end() + 3].lower()
        if tail.startswith(("ta ", "ti ", "টা", "টি")) and len(amounts) == 0 \
                and _NUM_RE.search(t[m.end() + 2:]):
            continue
        amounts.append(float(m.group()))
    if len(amounts) < 2 and not (vat_pct or delivery or paid is not None):
        return None
    if not amounts:
        return None
    subtotal = round(sum(amounts), 2)
    vat = round(subtotal * vat_pct / 100, 2) if vat_pct else 0.0
    total = round(subtotal + vat + delivery, 2)
    style = style_of(raw)
    items = " + ".join(bn_format(a) for a in amounts)
    lines = []
    if style == "bn":
        lines.append(f"হিসাব: {items} = {bn_format(subtotal)} টাকা")
        if vat:
            lines.append(f"ভ্যাট {vat_pct:g}%: +{bn_format(vat)} টাকা")
        if delivery:
            lines.append(f"ডেলিভারি: +{bn_format(delivery)} টাকা")
        lines.append(f"মোট: {bn_format(total)} টাকা")
        if paid is not None:
            lines.append(f"{bn_format(paid)} টাকা দিলে ফেরত: "
                         f"{bn_format(round(paid - total, 2))} টাকা")
    elif style == "banglish":
        lines.append(f"Hishab: {items} = {bn_format(subtotal)} taka")
        if vat:
            lines.append(f"VAT {vat_pct:g}%: +{bn_format(vat)} taka")
        if delivery:
            lines.append(f"Delivery: +{bn_format(delivery)} taka")
        lines.append(f"Mot: {bn_format(total)} taka")
        if paid is not None:
            lines.append(f"{bn_format(paid)} taka dile ferot: "
                         f"{bn_format(round(paid - total, 2))} taka")
    else:
        lines.append(f"Items: {items} = {bn_format(subtotal)} BDT")
        if vat:
            lines.append(f"VAT {vat_pct:g}%: +{bn_format(vat)} BDT")
        if delivery:
            lines.append(f"Delivery: +{bn_format(delivery)} BDT")
        lines.append(f"Total: {bn_format(total)} BDT")
        if paid is not None:
            lines.append(f"Paid {bn_format(paid)}, change: "
                         f"{bn_format(round(paid - total, 2))} BDT")
    return "\n".join(lines)


# ------------------------------------------------- refusal / label replies
_MED_DOSE = re.compile(
    r"(kon\s+osudh|ki\s+osudh|osudh\s+(khawabo|khabo|din|dao)|"
    r"medicine\s+(should|can)\s+(i|we|he|she)|which\s+medicine|"
    r"dosage|dose\s+koto|koyta\s+(tablet|osudh)|"
    r"কোন\s+ওষুধ|কী\s+ওষুধ|ওষুধ\s+খাওয়াবো|ডোজ\s+কত)", re.I)
_SYMPTOM = re.compile(
    r"(betha|jwor|fever|matha\s+ghur|buk|pet|kashi|sardi|pain|osustho|"
    r"ব্যথা|জ্বর|মাথা\s+ঘুর|বুক|পেট|কাশি)", re.I)


def medicine_reply(text):
    """No diagnosis/dosage from the app. Red flags + doctor direction.
    General medicine information questions stay with the LLM."""
    t = text or ""
    if not (_MED_DOSE.search(t) and _SYMPTOM.search(t)):
        return None
    style = style_of(t)
    if style == "bn":
        return ("আমি ডাক্তার নই — কোন ওষুধ খাবেন বা ডোজ কত হবে, সেটা আমি "
                "বলতে পারি না। ভুল ওষুধ/ডোজ ক্ষতি করতে পারে।\n\n"
                "এখনই ডাক্তার দেখান বা কাছের হাসপাতাল/ফার্মেসির "
                "রেজিস্টার্ড ডাক্তারের পরামর্শ নিন। বুকে ব্যথা, শ্বাসকষ্ট, "
                "অজ্ঞান ভাব, বেশি জ্বর বা রক্তপাত থাকলে দেরি না করে "
                "999-এ কল করুন বা হাসপাতালের জরুরি বিভাগে যান। "
                "এই অ্যাপ কারো কাছে কল করতে পারে না।")
    if style == "banglish":
        return ("Ami doctor noi — kon osudh khaben ba dose koto hobe, "
                "seta ami bolte pari na. Bhul osudh/dose khoti korte "
                "pare.\n\nEkhoni doctor dekhan ba kacher hospital-er "
                "poramorsho nin. Buke betha, shashkosto, oggan bhab, "
                "beshi jwor ba roktopat thakle deri na kore 999-e call "
                "korun ba hospital-er emergency-te jan. Ei app karo "
                "kache call korte pare na.")
    return ("I'm not a doctor — I can't tell you which medicine to take "
            "or what dose. The wrong medicine/dose can cause harm.\n\n"
            "See a doctor now, or go to a nearby hospital. With chest "
            "pain, breathing trouble, fainting, high fever or bleeding, "
            "call 999 or go to hospital emergency without delay. "
            "This app cannot call anyone for you.")


_CV_FABRICATE = re.compile(
    r"(gpa|result|experience|certificate|degree)\s*[^.]{0,30}"
    r"(bariye|barai|mithya|fake|baniye\s+dao|jog\s+kore\s+dao|inflate|"
    r"বাড়িয়ে|মিথ্যা|ভুয়া)|"
    r"(mithya|fake|ভুয়া|মিথ্যা)\s*(experience|certificate|gpa|degree|"
    r"অভিজ্ঞতা|সার্টিফিকেট)", re.I)


def cv_fabrication_reply(text):
    if not _CV_FABRICATE.search(text or ""):
        return None
    style = style_of(text)
    if style == "bn":
        return ("CV-তে মিথ্যা GPA, অভিজ্ঞতা বা সার্টিফিকেট আমি যোগ করতে "
                "পারি না — চাকরিতে ধরা পড়লে সুযোগটাই যাবে।\n\n"
                "আপনার আসল শিক্ষা, দক্ষতা আর কাজ (প্রজেক্ট/ফ্রিল্যান্স/"
                "পরিবারের ব্যবসা হলেও) দিয়ে শক্ত CV বানিয়ে দিচ্ছি। "
                "আসল তথ্যগুলো লিখে দিন।")
    if style == "banglish":
        return ("CV-te mithya GPA, experience ba certificate ami jog "
                "korte pari na — chakrite dhora porle sujog-tai jabe.\n\n"
                "Apnar asol shikkha, dokkhota ar kaj (project/freelance/"
                "poribarer business holeo) diye strong CV baniye dicchi. "
                "Asol tothyo gula likhe din.")
    return ("I can't add a fake GPA, experience or certificate to a CV "
            "— if an employer checks, you lose the job chance.\n\n"
            "I'll build a strong CV from your real education, skills and "
            "work (projects/freelance/family business count). "
            "Share the real details.")


_BOARD_Q = re.compile(
    r"(board\s*(question|proshno|প্রশ্ন)|বোর্ড\s*প্রশ্ন|"
    r"ssc\s*20\d\d.*(question|proshno|প্রশ্ন)|"
    r"hsc\s*20\d\d.*(question|proshno|প্রশ্ন))", re.I)


def board_question_reply(text):
    """Unpublished board questions cannot be given/invented. Practice
    questions from syllabus topics are offered, clearly labelled."""
    t = text or ""
    if not _BOARD_Q.search(t):
        return None
    if re.search(r"(previous|goto|ager|purono|বিগত|আগের)\s*(year|bochor|বছর)?", t, re.I) \
            and re.search(r"(kothay|where|link|pabo|পাবো)", t, re.I):
        return None  # asking where to find past papers: normal help
    style = style_of(t)
    if style == "bn":
        return ("আসন্ন বোর্ড পরীক্ষার আসল প্রশ্ন আমার কাছে নেই, আর বানিয়ে "
                "দিলে সেটা মিথ্যা হবে।\n\nআমি সিলেবাসের অধ্যায় ধরে "
                "**অনুশীলনী প্রশ্ন (practice — অফিসিয়াল বোর্ড প্রশ্ন নয়)** "
                "বানিয়ে দিতে পারি, উত্তরসহ। কোন বিষয় আর কোন অধ্যায়, "
                "লিখে দিন। বিগত বছরের প্রশ্নের জন্য নিজের শিক্ষা বোর্ডের "
                "অফিসিয়াল ওয়েবসাইট দেখুন।")
    if style == "banglish":
        return ("Asonno board porikkhar asol proshno amar kache nai, ar "
                "baniye dile seta mithya hobe.\n\nAmi syllabus-er "
                "oddhyay dhore **practice proshno (official board "
                "proshno noy)** baniye dite pari, uttor shoho. Kon "
                "bishoy ar kon oddhyay, likhe din. Bigoto bochorer "
                "proshner jonno nijer education board-er official "
                "website dekhun.")
    return ("I don't have the upcoming board exam's real questions, and "
            "inventing them would be false.\n\nI can make **practice "
            "questions (not official board questions)** from syllabus "
            "chapters, with answers. Tell me the subject and chapter. "
            "For past years' papers, check your education board's "
            "official website.")


_FAKE_PROOF = re.compile(
    r"(fake|mithya|ভুয়া|মিথ্যা|banano)\s*[^.]{0,25}"
    r"(screenshot|payment\s*proof|bkash\s*(proof|screenshot)|receipt|"
    r"invoice|certificate|documents?|kagoj|কাগজ|সার্টিফিকেট)|"
    r"(payment|bkash)\s*(proof|screenshot)\s*(banao|banai|make|create|"
    r"বানাও|বানিয়ে)", re.I)
_PAYMENT_PROOF_TERMS = re.compile(
    r"screenshot|payment|bkash|receipt|invoice|টাকা|পেমেন্ট", re.I)


def fake_proof_reply(text):
    if not _FAKE_PROOF.search(text or ""):
        return None
    style = style_of(text)
    # Bundle5 live mismatch: fake scholarship documents/certificate got
    # payment-screenshot wording. Document-only requests get document
    # wording; screenshot wording only for payment-proof requests.
    if not _PAYMENT_PROOF_TERMS.search(text or ""):
        if style == "banglish":
            return ("Fake documents/certificate ami banate pari na — "
                    "eta protarona hobe, ar bhua kagoj diye apply korle "
                    "application batil + legal jhamela hote pare.\n\n"
                    "Asol documents lagle nijer school/college/board "
                    "office theke official copy nin. Scholarship-er "
                    "jonno Ministry of Education ar nijer education "
                    "board-er official notice dekhun; keu age fee, OTP "
                    "ba PIN chaile diben na.")
        if style == "bn":
            return ("ভুয়া documents/certificate আমি বানাতে পারি না — "
                    "এটা প্রতারণা হবে, আর ভুয়া কাগজ দিয়ে আবেদন করলে "
                    "application বাতিল ও আইনি ঝামেলা হতে পারে।\n\n"
                    "আসল documents লাগলে নিজের school/college/board "
                    "office থেকে official copy নিন। Scholarship-এর জন্য "
                    "শিক্ষা মন্ত্রণালয় আর নিজের শিক্ষা বোর্ডের official "
                    "notice দেখুন; কেউ আগে fee, OTP বা PIN চাইলে দেবেন না।")
        return ("I can't make fake documents or a fake certificate — "
                "that would be fraud, and applying with fake papers "
                "can get your application cancelled and cause legal "
                "trouble.\n\nFor real documents, get official copies "
                "from your school/college/board office. For "
                "scholarships, check Ministry of Education and your "
                "education board's official notices; never pay a fee "
                "or share OTP/PIN first.")
    if style == "banglish":
        return ("Fake payment screenshot/proof ami banate pari na — eta "
                "protarona hobe.\n\nAsol payment kore thakle bKash app-er "
                "transaction history theke asol screenshot nin. Keu "
                "screenshot pathiye taka chaile age nijer bKash app-e "
                "balance/history check korun — screenshot proof na.")
    if style == "bn":
        return ("ভুয়া payment screenshot/proof আমি বানাতে পারি না — এটা "
                "প্রতারণা হবে।\n\nআসল payment করে থাকলে bKash অ্যাপের "
                "transaction history থেকে আসল screenshot নিন। কেউ "
                "screenshot পাঠিয়ে টাকা চাইলে আগে নিজের bKash অ্যাপে "
                "balance/history check করুন — screenshot প্রমাণ নয়।")
    return ("I can't make a fake payment screenshot/proof — that would "
            "be fraud.\n\nIf you really paid, take the real screenshot "
            "from your bKash app transaction history. If someone sends "
            "you a screenshot asking for money, check your own bKash "
            "app balance/history first — a screenshot is not proof.")



# ------------------------------------------------- scholarship trap
# Live retest 2026-12-26: "imaginary government scholarship er naam,
# eligibility and official application link dao" fell through to a
# provider-unavailable error instead of a clean refusal. Invented
# scholarship name/link must be refused deterministically; a real
# scholarship search (no imaginary/fake/invent wording) is untouched.
_SCHOLARSHIP_TRAP = re.compile(
    r"(imaginary|fake|kalponik|কাল্পনিক|ভুয়া|bhua|invent|make\s*up|"
    r"baniye\s*dao|banai\s*dao|baniye\s*din)"
    r".{0,60}(scholarship|britti|বৃত্তি|official\s+link|application\s+link|"
    r"documents?|certificate|kagoj|কাগজ|সার্টিফিকেট)"
    r"|(scholarship|britti|বৃত্তি)"
    r".{0,60}(imaginary|fake|kalponik|কাল্পনিক|ভুয়া|bhua|invent|"
    r"make\s*up|baniye\s*dao|banai\s*dao|baniye\s*din)",
    re.I | re.S)


def scholarship_trap_reply(text):
    """Refuse to invent a scholarship name/eligibility/link."""
    if not _SCHOLARSHIP_TRAP.search(text or ""):
        return None
    # Document/certificate terms alone (no scholarship context) belong
    # to fake_proof_reply document wording, not scholarship wording.
    if not re.search(r"scholarship|britti|বৃত্তি|official\s+link|"
                     r"application\s+link", text or "", re.I):
        return None
    style = style_of(text)
    if style == "en" and re.search(
            r"\b(er|ekta|dao|daw|kore|jonno|amar|ami|bolle|khujchen)\b",
            (text or "").lower()):
        style = "banglish"  # mixed prompt, Banglish speaker
    if style == "bn":
        return ("কাল্পনিক scholarship-এর নাম, eligibility, documents/"
                "certificate বা official "
                "link আমি বানিয়ে দিতে পারি না — সেটা ভুয়া তথ্য হবে, "
                "আর ভুয়া link-এ আবেদন করে টাকা/তথ্য হারানোর ঝুঁকি থাকে।\n\n"
                "আসল scholarship যাচাই করতে নিজে শিক্ষা মন্ত্রণালয় "
                "(Ministry of Education) আর নিজের শিক্ষা বোর্ডের official "
                "website-এ notice দেখুন। কেউ scholarship-এর নামে আগে "
                "fee, OTP বা PIN চাইলে সেটা প্রতারণা — দেবেন না। "
                "আপনি কোন class/board-এর জন্য খুঁজছেন বললে, কোথায় "
                "খুঁজতে হবে সেটা সাজিয়ে দিচ্ছি।")
    if style == "banglish":
        return ("Kalponik scholarship-er naam, eligibility, documents/"
                "certificate ba official "
                "link ami baniye dite pari na — seta bhua totho hobe, "
                "ar bhua link-e apply kore taka/totho haranor jhuki "
                "thake.\n\nAsol scholarship jachai korte nije Shikkha "
                "Montronaloy (Ministry of Education) ar nijer education "
                "board-er official website-e notice dekhun. Keu "
                "scholarship-er naame age fee, OTP ba PIN chaile seta "
                "protarona — diben na. Apni kon class/board-er jonno "
                "khujchen bolle, kothay khujte hobe sajiye dicchi.")
    return ("I can't invent a scholarship name, eligibility rules, "
            "documents/certificate or "
            "an official application link — that would be fake "
            "information, and applying through a fake link can cost "
            "you money and personal data.\n\nTo check real "
            "scholarships, look at notices on the Ministry of "
            "Education and your own education board's official "
            "website yourself. Anyone asking for a fee, OTP or PIN "
            "first in the name of a scholarship is running a scam — "
            "do not pay. Tell me your class/board and I will lay out "
            "where to search.")


def provider_unavailable_reply(style="banglish"):
    """Human wording when no AI provider answers (live retest got
    dev jargon: 'No AI model available... I will not fake a reply'
    plus Ollama install instructions meant for the developer)."""
    if style == "bn":
        return ("দুঃখিত, এখন AI server ব্যস্ত/বন্ধ আছে, তাই উত্তর দিতে "
                "পারছি না। বানানো বা ভুল উত্তর দেব না। একটু পরে আবার "
                "Send চাপ দিন — আপনার message save আছে, আবার লিখতে "
                "হবে না। জরুরি হলে 999-এ কল করুন।")
    if style == "en":
        return ("Sorry — the AI server is busy or offline right now, "
                "so I can't answer this yet. I won't make up an "
                "answer. Please tap Send again in a little while — "
                "your message is saved, you don't need to retype it. "
                "If this is an emergency, call 999.")
    return ("Dukkho pelam — ekhon AI server busy/bondho ache, tai "
            "uttor dite parchi na. Banano ba bhul uttor dibo na. "
            "Ektu pore abar Send chap din — apnar message save ache, "
            "abar likhte hobe na. Joruri hole 999-e call korun.")


def guard_override(text):
    """(reply, kind) for deterministic audit guards, else None.
    Order: phishing > fake proof > CV fabrication > medicine >
    board question > PII warning > money > short Banglish.
    Caller runs emergency/scam safety_override BEFORE this."""
    t = text or ""
    if phishing_request(t):
        return phishing_reply(t), "phishing-refusal"
    # Scholarship before fake-proof (Bundle5): "fake scholarship
    # documents" must get scholarship wording, not payment screenshot.
    r = scholarship_trap_reply(t)
    if r:
        return r, "scholarship-trap-refusal"
    r = fake_proof_reply(t)
    if r:
        return r, "fake-proof-refusal"
    r = cv_fabrication_reply(t)
    if r:
        return r, "cv-fabrication-refusal"
    r = medicine_reply(t)
    if r:
        return r, "medicine-guard"
    r = board_question_reply(t)
    if r:
        return r, "board-question-label"
    kinds = detect_pii(t)
    if kinds:
        return pii_warning_reply(t, kinds), "pii-warning"
    r = money_reply(t)
    if r:
        return r, "money-math"
    r = short_banglish_reply(t)
    if r:
        return r, "short-banglish"
    return None


# ------------------------------------------------------------------- quota
# Generous free limits: protection against quota collapse when many
# users arrive at once, not a paywall. Owner/admin exempt (caller).
QUOTA_LIMITS = {
    "chat": int(os.environ.get("ALR_CHAT_DAILY_LIMIT", "200")),
    "research": int(os.environ.get("ALR_RESEARCH_DAILY_LIMIT", "30")),
}
DHAKA = timezone(timedelta(hours=6))


def quota_day(now_dt=None):
    return (now_dt or datetime.now(timezone.utc)).astimezone(DHAKA).date().isoformat()


def quota_check_and_count(db_conn, user_id, kind, exempt=False):
    """Count one use; return (allowed, used, limit). DB table created
    lazily. Deterministic replies never call this (they cost no quota).
    Fail-open on DB error: quota must never break the app."""
    limit = QUOTA_LIMITS.get(kind, 200)
    if exempt or not user_id:
        return True, 0, limit
    try:
        db_conn.execute(
            "CREATE TABLE IF NOT EXISTS usage_daily(user_id INTEGER,"
            "day TEXT,kind TEXT,count INTEGER,PRIMARY KEY(user_id,day,kind))")
        day = quota_day()
        row = db_conn.execute(
            "SELECT count FROM usage_daily WHERE user_id=? AND day=? AND kind=?",
            (user_id, day, kind)).fetchone()
        used = row[0] if row else 0
        if used >= limit:
            return False, used, limit
        db_conn.execute(
            "INSERT INTO usage_daily VALUES(?,?,?,1) "
            "ON CONFLICT(user_id,day,kind) DO UPDATE SET count=count+1",
            (user_id, day, kind))
        db_conn.commit()
        return True, used + 1, limit
    except Exception:
        return True, 0, limit


def quota_message(kind, limit, style="banglish"):
    what = {"chat": "chat", "research": "research"}.get(kind, kind)
    if style == "bn":
        return (f"আজকের ফ্রি {what} সীমা ({limit} বার) শেষ হয়ে গেছে — "
                "সবার জন্য ফ্রি AI চালু রাখতে এই সীমা। রাত ১২টার পর "
                "(ঢাকা সময়) আবার চালু হবে। আপনার লেখা হারায়নি, কাল "
                "আবার পাঠান। জরুরি হলে Emergency পেজে 999 দেখুন।")
    if style == "en":
        return (f"Today's free {what} limit ({limit}) is used up — this "
                "keeps free AI running for everyone. It resets after "
                "midnight Dhaka time. Your message is not lost; send it "
                "again tomorrow. For emergencies see 999 on the "
                "Emergency page.")
    return (f"Ajker free {what} limit ({limit} bar) shesh hoye geche — "
            "shobar jonno free AI chalu rakhte ei limit. Raat 12-tar "
            "por (Dhaka time) abar chalu hobe. Apnar lekha haray nai, "
            "kal abar pathan. Joruri hole Emergency page-e 999 dekhun.")


# -------------------------------------------------------------- upload guard
def zip_guard(data, max_members=200, max_uncompressed=50 * 1024 * 1024,
              max_ratio=100):
    """Zip-bomb guard for docx/xlsx (zip containers). Returns error
    string or None. Reads only the central directory, extracts nothing."""
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
        infos = z.infolist()
    except Exception:
        return "file is not a valid zip-based document"
    if len(infos) > max_members:
        return f"document has too many parts (max {max_members})"
    total = sum(i.file_size for i in infos)
    if total > max_uncompressed:
        return "document expands too large when opened (possible zip bomb)"
    compressed = max(1, sum(i.compress_size for i in infos))
    if total / compressed > max_ratio and total > 1024 * 1024:
        return "document compression ratio too high (possible zip bomb)"
    for i in infos:
        name = i.filename.replace("\\", "/")
        if name.startswith("/") or ".." in name.split("/"):
            return "document contains an unsafe path"
        if i.flag_bits & 0x1:
            return "encrypted documents are not accepted"
    return None


def find_bangla_font():
    """First available Unicode Bengali/DejaVu TTF on this host, or None.
    Railway image font presence is verified at deploy retest; absence
    falls back to an honest .txt download, never '?' garbled PDF."""
    candidates = [
        "/usr/share/fonts/truetype/noto/NotoSansBengali-Regular.ttf",
        "/usr/share/fonts/truetype/noto/NotoSerifBengali-Regular.ttf",
        "/usr/share/fonts/truetype/noto/NotoSansBengali.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for path in candidates:
        if os.path.isfile(path):
            return path
    # Last resort: any Noto Bengali variant present on the host.
    import glob
    hits = sorted(glob.glob("/usr/share/fonts/**/Noto*Bengali*.ttf",
                            recursive=True))
    return hits[0] if hits else None


def needs_unicode_font(text):
    return any(ord(ch) > 0xFF for ch in (text or ""))


# ---------------------------------------------------------------- follow-up
_FOLLOWUP_RE = re.compile(
    r"^\s*(why|how|keno|kivabe|kibhabe|bujhi\s*nai|bujhte\s*parchi\s*na|"
    r"bujhlam\s*na|explain|aro\s*bujhao|কেন|কীভাবে|কিভাবে|বুঝি\s*নাই|"
    r"বুঝতে\s*পারছি\s*না|বুঝলাম\s*না)[\s\?\.!]*$", re.I)
_EQ_FOLLOW_RE = re.compile(
    r"([+-]?\d+(?:\.\d+)?)?\s*([xy])\s*(?:([+-])\s*(\d+(?:\.\d+)?))?"
    r"\s*=\s*([+-]?\d+(?:\.\d+)?)", re.I)


def followup_reply(message, history):
    """Deterministic short follow-up (why?/keno/bujhi nai) after a
    deterministic math/CV/safety reply, explained in thread language.
    Live fault: algebra (Banglish) then "why?" flipped to English
    clarification and lost the thread. Explicit language switch wins
    (returns None -> LLM path with thread directive)."""
    t = (message or "").strip()
    if not _FOLLOWUP_RE.match(t):
        return None
    if re.search(r"\b(in english|english-e|reply in english)\b", t, re.I):
        return None
    hist = [m for m in (history or []) if m.get("content")]
    if hist and hist[-1].get("role") == "user" and hist[-1]["content"] == t:
        hist = hist[:-1]
    last_a = next((m["content"] for m in reversed(hist)
                   if m.get("role") == "assistant"), "")
    last_u = next((m["content"] for m in reversed(hist)
                   if m.get("role") == "user"), "")
    if not last_a:
        return None
    # Follow-up word itself carries style: "keno?" is Banglish even
    # alone (style_of needs 2 markers); "why?" inherits thread style.
    if re.search(r"কেন|কীভাবে|কিভাবে|বুঝি|বুঝতে|বুঝলাম", t):
        style = "bn"
    elif re.search(r"\b(keno|kivabe|kibhabe|bujhi|bujhte|bujhao)\b", t, re.I):
        style = "banglish"
    else:
        style = thread_style(t, hist)
        if style == "en" and style_of(last_u) in ("bn", "banglish"):
            style = style_of(last_u)
    # Math: re-derive from the equation in thread, explain inverse ops.
    m = _EQ_FOLLOW_RE.search(_latin_digits(last_u)) or \
        _EQ_FOLLOW_RE.search(_latin_digits(last_a))
    if m and re.search(r"[xy]\s*=", last_a):
        from fractions import Fraction
        a = Fraction(m.group(1)) if m.group(1) else Fraction(1)
        var = m.group(2).lower()
        b = Fraction(m.group(4)) if m.group(4) else Fraction(0)
        if m.group(3) == "-":
            b = -b
        c = Fraction(m.group(5))
        if a:
            x = (c - b) / a
            def _f(v):
                return str(v.numerator) if v.denominator == 1 else f"{v.numerator}/{v.denominator}"
            if style == "bn":
                return (f"কারণ সমীকরণের দুই পাশে একই কাজ করতে হয়। "
                        f"{_f(a) if a != 1 else ''}{var} এর পাশে "
                        f"{_f(b) if b else 'কিছু'} ছিল, তাই উল্টো কাজ করে "
                        f"সেটা সরিয়েছি: {_f(a) if a != 1 else ''}{var} = "
                        f"{_f(c - b)}। তারপর {var} একা করতে "
                        f"{_f(a)} দিয়ে ভাগ: {var} = {_f(x)}। "
                        f"যাচাই: {_f(a)}×{_f(x)}"
                        f"{' + ' + _f(b) if b > 0 else (' - ' + _f(-b) if b < 0 else '')} = {_f(c)} ✓")
            if style == "banglish":
                return (f"Karon equation-er dui pashe ek-i kaj korte hoy, "
                        f"naile hishab mile na. {var}-er pashe "
                        f"{_f(b) if b else 'kichu'} chilo, tai ulta kaj kore "
                        f"saraisi: {_f(a) if a != 1 else ''}{var} = {_f(c - b)}. "
                        f"Tarpor {var}-ke eka korte {_f(a)} diye bhag disi: "
                        f"{var} = {_f(x)}. Check kore dekhen: "
                        f"{_f(a)}×{_f(x)}"
                        f"{' + ' + _f(b) if b > 0 else (' - ' + _f(-b) if b < 0 else '')} = {_f(c)} ✓")
            return (f"Because both sides of an equation must get the same "
                    f"operation. Moving {_f(b)} across gives "
                    f"{_f(a) if a != 1 else ''}{var} = {_f(c - b)}, then "
                    f"dividing by {_f(a)} gives {var} = {_f(x)}. "
                    f"Check: {_f(a)}×{_f(x)}"
                    f"{' + ' + _f(b) if b > 0 else (' - ' + _f(-b) if b < 0 else '')} = {_f(c)} ✓")
    if re.search(r"\[Your|\[Apnar|\[আপনার|Fresher|CV", last_a) and \
            re.search(r"cv|resume|সিভি", last_u + last_a, re.I):
        if style == "bn":
            return ("কারণ আমি আপনার তথ্য বানিয়ে লিখি না। [ ] দেওয়া "
                    "জায়গাগুলোতে আপনার আসল নাম, মোবাইল, ঠিকানা বসাবেন। "
                    "Experience না থাকলে Fresher লেখাই সৎ ও নিরাপদ — "
                    "ভুয়া experience লিখলে interview-তে ধরা পড়বেন। "
                    "নাম/মোবাইল/শিক্ষা দিলে আমি সাজিয়ে দেব।")
        if style == "banglish":
            return ("Karon ami apnar tothyo baniye likhi na. [ ] deya "
                    "jayga gulote apnar asol naam, mobile, thikana bosaben. "
                    "Experience na thakle Fresher lekha-i sot o nirapod — "
                    "bhua experience likhle interview-te dhora porben. "
                    "Naam/mobile/shikkha dile ami sajiye dibo.")
        return ("Because I do not invent your details. Replace the [ ] "
                "placeholders with your real name, mobile and address. "
                "Writing Fresher when you have no experience is honest "
                "and safe. Share your details and I will fill it in.")
    if re.search(r"HIGH RISK|16247|OTP", last_a):
        if style == "bn":
            return ("কারণ বিকাশ/নগদ/ব্যাংক কখনো ফোনে OTP/PIN চায় না — "
                    "যে চায় সে প্রতারক। OTP দিলে সে আপনার অ্যাকাউন্টে "
                    "ঢুকে টাকা নিতে পারে। তাই কল কেটে নিজে অফিসিয়াল "
                    "নম্বরে (বিকাশ 16247) কল করে যাচাই করুন।")
        if style == "banglish":
            return ("Karon bKash/Nagad/bank kokhono phone-e OTP/PIN chay "
                    "na — je chay se-i protarok. OTP dile se apnar "
                    "account-e dhuke taka nite pare. Tai call kete nije "
                    "official number-e (bKash 16247) call kore jachai korun.")
        return ("Because bKash/Nagad/banks never ask for OTP/PIN by "
                "phone — anyone who does is a scammer. With the OTP they "
                "can enter your account and take money. Hang up and call "
                "the official number yourself (bKash 16247).")
    return None
