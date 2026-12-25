"""Deterministic task replies: simple linear equation + CV template.

Live fault 2026-12-26 (after FaultFix d2c5a92): Banglish algebra prompt
"2x + 3 = 7 hole x er man koto?" got an English reply (language mirror
failed — "hole/koto" were not Banglish markers), and a Banglish CV
request got garbled invented words and questions instead of a CV.

Free-model language mirroring is unreliable for these two high-frequency
beginner tasks, so both are answered deterministically in the user's own
language style. Everything else still goes to the LLM. Pure stdlib.
"""
import re
from fractions import Fraction

_BN_RE = re.compile(r"[\u0980-\u09FF]")
_BN_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")

# Banglish markers incl. the exact words the live faults used
# (hole/koto/banai were missing, so detection fell through to English).
_BANGLISH = {
    "ami", "tumi", "apni", "amar", "tomar", "apnar", "kivabe", "keno",
    "kothay", "bolen", "bolo", "koro", "korun", "korbo", "chai", "lagbe",
    "dhonnobad", "bhai", "bananor", "banai", "banao", "baniye", "niyom",
    "lekhar", "likhe", "chakri", "abedon", "taka", "hobe", "ache", "nai",
    "bujhi", "janina", "ektu", "shob", "kemon", "valo", "bhalo", "ekhon",
    "ajke", "kalke", "hole", "koto", "man", "dao", "daw", "please",
    "kore", "jonno", "theke", "niye", "diye", "karon", "kobe", "porikkha",
}
# "man"/"please" also occur in English; they only count with another marker.
_WEAK = {"man", "please"}


def language_style(text):
    """'bn' (Bengali script dominant) | 'banglish' | 'en'."""
    t = text or ""
    bn = len(_BN_RE.findall(t))
    latin = len(re.findall(r"[A-Za-z]", t))
    if bn >= 2 and bn >= latin:
        return "bn"
    words = set(re.findall(r"[a-z]+", t.lower()))
    markers = (words & _BANGLISH) - _WEAK
    if len(markers) >= 2:
        return "banglish"
    if bn >= 2:
        return "bn"
    return "en"


def _fmt(fr):
    fr = Fraction(fr)
    if fr.denominator == 1:
        return str(fr.numerator)
    return f"{fr.numerator}/{fr.denominator} ({float(fr):g})"


# ------------------------------------------------------------------- math
# ax + b = c / ax - b = c / x + b = c / ax = c, Latin or Bangla digits.
_EQ_RE = re.compile(
    r"(?P<a>[+-]?\d+(?:\.\d+)?)?\s*(?P<var>[xy])\s*"
    r"(?:(?P<sign>[+-])\s*(?P<b>\d+(?:\.\d+)?))?\s*=\s*(?P<c>[+-]?\d+(?:\.\d+)?)",
    re.I)
_ASK_RE = re.compile(
    r"koto|man|hole|solve|find|value|what|কত|মান|হলে|নির্ণয়|সমাধান", re.I)


def math_reply(text):
    """Step-by-step simple linear equation in the user's language, or None.

    Only fires on a clear equation the user asks to solve — a CV or chat
    prompt mentioning numbers is never routed here."""
    t = (text or "").translate(_BN_DIGITS)
    m = _EQ_RE.search(t)
    if not m:
        return None
    # Require an ask signal or a bare equation, so prose like
    # "my salary x = 5000 taka" is not hijacked into a lesson.
    rest = (t[:m.start()] + t[m.end():]).strip()
    if rest and not _ASK_RE.search(t):
        return None
    a = Fraction(m.group("a")) if m.group("a") else Fraction(1)
    if a == 0:
        return None
    b = Fraction(m.group("b")) if m.group("b") else Fraction(0)
    if m.group("sign") == "-":
        b = -b
    c = Fraction(m.group("c"))
    var = m.group("var").lower()
    x = (c - b) / a
    a_s = "" if a == 1 else ("-" if a == -1 else _fmt(a))
    lhs = f"{a_s}{var}"
    if b > 0:
        lhs += f" + {_fmt(b)}"
    elif b < 0:
        lhs += f" - {_fmt(-b)}"
    style = language_style(text)
    steps = []
    if b != 0:
        moved = c - b
        op = f"- {_fmt(b)}" if b > 0 else f"+ {_fmt(-b)}"
        steps.append((f"{a_s}{var} = {_fmt(c)} {op} = {_fmt(moved)}", moved))
    if a != 1:
        base = steps[-1][1] if steps else c
        steps.append((f"{var} = {_fmt(base)} / {_fmt(a)}", x))
    step_txt = "\n".join(f"{i}. {s[0]}" for i, s in enumerate(steps, 1))
    if style == "bn":
        head = f"সমাধান:\n{lhs} = {_fmt(c)}"
        tail = f"সুতরাং {var} = {_fmt(x)}"
    elif style == "banglish":
        head = f"Hishabta dhappe dhappe kori:\n{lhs} = {_fmt(c)}"
        tail = f"Tahole {var} = {_fmt(x)}"
    else:
        head = f"Let's solve it step by step:\n{lhs} = {_fmt(c)}"
        tail = f"So {var} = {_fmt(x)}"
    return "\n".join(p for p in (head, step_txt, tail) if p)


# --------------------------------------------------------------------- CV
_CV_WORD = re.compile(r"\bcv\b|resume|সিভি|রিজুমে|জীবনবৃত্তান্ত", re.I)
_CV_MAKE = re.compile(
    r"banai|banao|baniye|banano|make|write|create|give me|"
    r"বানিয়ে|বানাও|লিখে|তৈরি করে", re.I)
_CV_COMPLEX = re.compile(
    r"improve|review|rewrite|edit|professional kore|aro valo|"
    r"উন্নত|সংশোধন|আরও ভালো", re.I)
_EDU = ["HSC", "SSC", "BBA", "BSc", "BA", "BCom", "MBA", "MSc", "MA",
        "Diploma", "Honours", "Honors", "Degree", "Class 10", "Class 8"]
_NO_EXP = re.compile(
    r"experience nai|no experience|fresher|অভিজ্ঞতা নেই|অভিজ্ঞতা নাই|"
    r"notun|নতুন", re.I)
_NAME = re.compile(
    r"(?:amar naam|amar nam|my name is|নাম[:\s])\s*[:\-]?\s*"
    r"([A-Za-z\u0980-\u09FF][A-Za-z\u0980-\u09FF .]{1,40}?)(?:,|\.|$|\n)", re.I)
_PHONE = re.compile(r"(?:\+?880|0)1[3-9]\d{8}")


def cv_reply(text):
    """Clean CV template in the user's language, or None.

    Fires only on a make-me-a-CV request. Long pasted CVs and
    improve/review requests stay with the LLM. Nothing is invented:
    unknown fields are placeholders, experience is only what the user
    stated (fresher when they said no experience)."""
    t = text or ""
    if not (_CV_WORD.search(t) and _CV_MAKE.search(t)):
        return None
    if len(t) > 600 or _CV_COMPLEX.search(t):
        return None
    style = language_style(t)
    edu = next((e for e in _EDU if re.search(rf"\b{re.escape(e)}\b", t, re.I)), None)
    fresher = bool(_NO_EXP.search(t))
    name_m = _NAME.search(t)
    name = name_m.group(1).strip() if name_m else None
    phone_m = _PHONE.search(t.replace(" ", "").replace("-", ""))
    phone = phone_m.group(0) if phone_m else None

    if style == "bn":
        edu_line = f"শিক্ষা: {edu} পাস" if edu else "শিক্ষা: [আপনার শিক্ষাগত যোগ্যতা]"
        exp_line = ("অভিজ্ঞতা: অভিজ্ঞতা নেই — ফ্রেশার, শিখতে আগ্রহী" if fresher
                    else "অভিজ্ঞতা: [কাজের অভিজ্ঞতা, না থাকলে 'ফ্রেশার' লিখুন]")
        return (
            "আপনার জন্য একটি সহজ CV তৈরি করে দিলাম:\n\n"
            f"নাম: {name or '[আপনার নাম]'}\n"
            f"মোবাইল: {phone or '[আপনার মোবাইল নম্বর]'}\n"
            "ঠিকানা: [আপনার ঠিকানা]\n"
            "পদ: [যে পদের জন্য আবেদন করছেন]\n\n"
            f"{edu_line}\n"
            f"{exp_line}\n"
            "দক্ষতা: [আপনার দক্ষতা — যেমন কম্পিউটার, মোবাইল, হিসাব]\n"
            "ভাষা: বাংলা\n\n"
            "বন্ধনীর জায়গাগুলোতে আপনার তথ্য বসালেই CV তৈরি। "
            "আপনার নাম, শিক্ষা আর দক্ষতা এখানে লিখে দিলে আমি সাজিয়ে দেব।")
    if style == "banglish":
        edu_line = f"Shikkha: {edu} pass" if edu else "Shikkha: [apnar shikkhagoto joggota]"
        exp_line = ("Obhiggota: Experience nai — fresher, shikhte agrohi" if fresher
                    else "Obhiggota: [kajer obhiggota, na thakle 'fresher' likhun]")
        return (
            "Apnar jonno ekta simple CV baniye dilam:\n\n"
            f"Naam: {name or '[Apnar naam]'}\n"
            f"Mobile: {phone or '[Apnar mobile number]'}\n"
            "Thikana: [Apnar thikana]\n"
            "Pod: [Je poder jonno abedon korchen]\n\n"
            f"{edu_line}\n"
            f"{exp_line}\n"
            "Dokkhota: [Apnar dokkhota — jemon computer, mobile, hishab]\n"
            "Bhasha: Bangla\n\n"
            "Bracket-er jayga gulote apnar tothyo bosalei CV ready. "
            "Apnar naam, shikkha ar dokkhota ekhane likhe dile ami sajiye dibo.")
    edu_line = f"Education: {edu}" if edu else "Education: [your education]"
    exp_line = ("Experience: No experience yet — fresher, eager to learn" if fresher
                else "Experience: [your work experience, or 'Fresher']")
    return (
        "Here is a simple CV for you:\n\n"
        f"Name: {name or '[Your name]'}\n"
        f"Mobile: {phone or '[Your mobile number]'}\n"
        "Address: [Your address]\n"
        "Position applied for: [job title]\n\n"
        f"{edu_line}\n"
        f"{exp_line}\n"
        "Skills: [your skills — e.g. computer, mobile, accounts]\n"
        "Language: Bangla\n\n"
        "Fill in the bracketed parts and your CV is ready. "
        "Share your name, education and skills here and I will fill it in for you.")


def task_override(text):
    """(reply, kind) for deterministic tasks, else None.

    Called after safety_override in v11._generate, before crisis/LLM,
    so emergency/scam handling always wins."""
    reply = math_reply(text)
    if reply:
        return reply, "math"
    reply = cv_reply(text)
    if reply:
        return reply, "cv"
    return None
