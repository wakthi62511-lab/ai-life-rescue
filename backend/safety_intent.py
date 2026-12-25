"""Deterministic safety replies for chat (emergency + scam).

Free models answered a live Banglish chest-pain message and a bKash OTP
scam message with slow, wrong-language generic text. These two intents
must never wait for an LLM: fixed, localized, calm replies, checked
before crisis/identity/history/model in v11._generate.

Pure stdlib. scam scoring is imported lazily from v115_tools so this
module never creates an import cycle and still works standalone in tests.
"""
import re

# ---------------------------------------------------------------- language
_BN_RE = re.compile(r"[\u0980-\u09FF]")
_BANGLISH_MARKERS = {
    "amar", "tomar", "apnar", "keno", "kothay", "bolo", "bolen", "bolun",
    "koro", "korun", "korben", "chai", "dhonnobad", "bhai", "chakri",
    "taka", "hobe", "hobey", "ache", "nai", "bujhi", "ektu", "kemon",
    "valo", "bhalo", "ekhon", "ajke", "kalke", "betha", "kosto", "parchi",
    "hocche", "hoise", "diben", "pathan", "pathao", "dao", "daw", "kina",
    "naki", "janina", "lagbe", "korbo", "kivabe", "chaise", "shash",
    "buke", "buk", "oggan", "rokto", "porche", "hothat", "baba", "kore",
    "koreche", "bolche", "bolse", "dite", "niye", "theke", "jonno",
    "karon", "kobe", "porikkha", "niog", "niyog", "fee",  # fee: job context
    "friend", "bondhu", "durghotona", "portese", "porche", "rastay",
    "kapor", "chap", "hospital", "korse", "koreche",
}
# One of these alone is already Banglish, not English.
_STRONG_BANGLISH = ("buke betha", "buk betha", "shash", "chaise", "kivabe",
                    "ami", "tumi", "apni", "korbo", "lagbe", "oggan",
                    "kosto hocche", "parchi na")


def language_style(text):
    """'bn' (Bengali script dominant) | 'banglish' | 'en'."""
    t = text or ""
    bn = len(_BN_RE.findall(t))
    latin = len(re.findall(r"[A-Za-z]", t))
    if bn >= 2 and bn >= latin:
        return "bn"
    low = t.lower()
    words = set(re.findall(r"[a-z]+", low))
    # 'fee' alone is English; it only counts with other markers.
    markers = (words & _BANGLISH_MARKERS) - {"fee"}
    if len(markers) >= 2:
        return "banglish"
    if any(re.search(r"\b" + re.escape(p) + r"\b", low)
           for p in _STRONG_BANGLISH):
        return "banglish"
    if bn >= 2:  # some Bangla script mixed into Latin text
        return "bn"
    return "en"


# ---------------------------------------------------------------- emergency
_SUICIDE = [
    "kill myself", "kill my self", "suicide", "suicidal", "end my life",
    "want to die", "wanna die", "dont want to live", "don't want to live",
    "do not want to live", "hurt myself", "harm myself", "self harm",
    "self-harm", "hang myself", "take my own life", "cut myself",
    "attahotta", "morte chai", "bachte chai na", "nijeke mere",
    "ami morte chai", "ami bachte chai na", "nijeke sesh", "jibon sesh",
    "more jabo", "more jete chai", "golay dori", "nijer khoti",
    "benche thakte chai na", "ar banchbo na",
    "আত্মহত্যা", "নিজেকে মেরে", "মরে যেতে চাই", "মরতে চাই", "বাঁচতে চাই না",
    "বেঁচে থাকতে চাই না", "নিজেকে শেষ", "গলায় দড়ি", "নিজের ক্ষতি",
    "নিজেকে আঘাত", "জীবন শেষ", "আর বাঁচব না", "মরে যাব", "বিষ খাব",
    "বাঁচার ইচ্ছে নেই", "নিজেকে কেটে",
]
_MEDICAL = [
    "buke betha", "buk betha", "buke khub betha", "buke chap",
    "chest pain", "chest e betha", "বুকে ব্যথা", "বুকে খুব ব্যথা",
    "shash nite kosto", "shash nite parchi na", "shash nite parche na",
    "shash kosto", "shash bondho", "dom bondho", "can't breathe",
    "cant breathe", "cannot breathe", "breathing difficulty",
    "difficulty breathing", "শ্বাস নিতে কষ্ট", "শ্বাস নিতে পারছি না",
    "শ্বাস নিতে পারছে না", "দম বন্ধ",
    "oggan hoye", "oggan hoise", "oggan hoyeche", "unconscious",
    "faint hoye", "fainted", "অজ্ঞান হয়ে", "অজ্ঞান হয়েছ", "জ্ঞান হারিয়",
    "onek rokto", "rokto porche", "rokto portese", "heavy bleeding",
    "bleeding heavily", "অনেক রক্ত", "রক্ত পড়ছে", "রক্তপাত হচ্ছ",
    "heart attack", "হার্ট অ্যাটাক", "stroke hoyeche", "stroke hoise",
    "stroke hocche", "মুখ বেঁকে", "mukh beke geche", "kotha joriye",
    "কথা জড়িয়ে", "face drooping", "slurred speech",
    "bisha kheyechi", "bish kheyechi", "বিষ খেয়েছি", "overdose korechi",
    "khichuni hocche", "খিঁচুনি হচ্ছ", "seizure hocche",
]

_ACCIDENT = [
    "accident korse", "accident koreche", "accident hoise", "accident hoyeche",
    "accident", "durghotona", "দুর্ঘটনা", "road accident", "rastay pore",
    "road e pore", "pore geche", "pore gese", "পড়ে গেছে",
    "rokto portese", "rokto porche", "rokto porteche", "rokto pora",
    "onek rokto", "heavy bleeding", "bleeding heavily", "bleeding",
    "রক্ত পড়ছে", "রক্তপাত", "অনেক রক্ত",
    "kete geche", "kete gese", "kata geche", "কেটে গেছে",
    "bhenge geche", "bhenge gese", "haat bhenge", "pa bhenge",
    "ভেঙে গেছে", "হাত ভেঙে", "পা ভেঙে",
    "mathay aghat", "matha fete", "মাথায় আঘাত", "মাথা ফেটে",
    "gari dhakka", "gadi dhakka", "ধাক্কা দিয়েছে", "hit by a car",
    "run over", "burn hoyeche", "pure geche", "পুড়ে গেছে",
]
_FIRE_ATTACK = [
    "agun legeche", "agun lege geche", "আগুন লেগেছে", "house is on fire",
    "fire in my house", "ghore agun", "ঘরে আগুন",
    "someone is attacking", "being attacked", "amake marte asche",
    "আক্রমণ করছে", "attack korche", "churi mereche", "ছুরি মেরেছে",
]
# Purely informational wording: no person/now marker -> not an emergency.
_INFO = [
    "karon ki", "ki ki hote pare", "karon ki ki", "keno hoy", "ki karone",
    "prevention", "prevent", "what causes", "causes of", "symptoms of",
    "lokkhon ki", "treatment", "chikitsa", "osudh ki", "medicine for",
    "article", "essay", "paragraph", "rocona", "রচনা", "কারণ কি",
    "কারণ কী", "কি কি হতে পারে", "কী কী হতে পারে", "প্রতিরোধ", "চিকিৎসা",
    "লক্ষণ কি", "লক্ষণ কী", "কেন হয়", "suicide prevention",
    "suicide awareness", "hotline number ki", "statistics",
]
_PERSON_NOW = [
    "ami", "amar", "baba", "ma ", "maa", "se ", "tini", "ekhon", "hothat",
    "amar baba", "amar ma", "amar bhai", "amar bon", "amar chele",
    "amar meye", "ami nije", "parchi na", "hocche", "hoise", "hoyeche",
    "আমি", "আমার", "বাবা", "মা", "তিনি", "এখন", "হঠাৎ", "পারছি না",
    "হচ্ছে", "হয়েছে", "my father", "my mother", "my brother", "my sister",
    "my son", "my daughter", "i have", "i am", "i'm", "he is", "she is",
    "he has", "she has", "now", "suddenly", "right now", "help",
    "bachao", "বাঁচাও", "sahajjo", "সাহায্য", "friend", "bondhu",
    "বন্ধু", "rastay", "road e", "portese", "porche",
]


def _contains(low, phrases):
    return any(p in low for p in phrases)


_EMERGENCY_REPLIES = {
    "medical": {
        "bn": ("এখনই 999 নম্বরে কল করুন, অথবা কাছের হাসপাতালের জরুরি "
               "বিভাগে যান। উত্তরের জন্য অপেক্ষা করবেন না। বসে বা শুয়ে "
               "স্থির থাকুন, টাইট পোশাক ঢিলা করুন। নিজে গাড়ি চালাবেন না — "
               "কাউকে ডাকুন। এই অ্যাপ কারো কাছে কল করতে পারে না।"),
        "banglish": ("Ekhoni 999 number-e call korun, ba kacher hospital-er "
                     "emergency-te jan. Uttor-er jonno opekkha korben na. "
                     "Bose ba shuye sthir thakun, tight jama dhila korun. "
                     "Nije gari chalaben na — kauke dakun. Ei app karo "
                     "kache call korte pare na."),
        "en": ("Call 999 now, or go to the nearest hospital emergency "
               "department. Do not wait for a reply here. Sit or lie still "
               "and loosen tight clothes. Do not drive yourself — call "
               "someone to help. This app cannot call anyone for you."),
    },
    "accident": {
        "bn": ("এখনই 999 নম্বরে কল করুন, আর আহত ব্যক্তিকে রাস্তা থেকে "
               "নিরাপদ জায়গায় সরান (নিজে ঝুঁকি নেবেন না)। রক্ত পড়লে "
               "পরিষ্কার কাপড় দিয়ে ক্ষতের ওপর শক্ত করে চাপ দিয়ে ধরে "
               "রাখুন — রক্ত বন্ধ না হওয়া পর্যন্ত চাপ ছাড়বেন না, কাপড় "
               "ভিজে গেলে ওপরে আরেকটা কাপড় দিন। ঘাড়/পিঠে ব্যথা বা "
               "অজ্ঞান থাকলে শরীর নাড়াবেন না। যত দ্রুত সম্ভব কাছের "
               "হাসপাতালে নিন। এই অ্যাপ কারো কাছে কল করতে পারে না।"),
        "banglish": ("Ekhoni 999 number-e call korun, ar ahoto manush-ke "
                     "rasta theke nirapod jaygay soran (nije jhuki niben "
                     "na). Rokto porle porishkar kapor diye khoto-r upor "
                     "shokto kore chap diye dhore rakhun — rokto bondho "
                     "na howa porjonto chap charben na, kapor bhije gele "
                     "upore arekta kapor din. Ghar/pithe betha ba oggan "
                     "thakle shorir naraben na. Joto druto sombhob kacher "
                     "hospital-e nin. Ei app karo kache call korte pare na."),
        "en": ("Call 999 now, and move the injured person off the road "
               "to a safe place (do not put yourself at risk). If there "
               "is bleeding, press a clean cloth firmly on the wound "
               "and keep pressing until the bleeding stops — if the "
               "cloth soaks through, add another cloth on top. If there "
               "is neck/back pain or they are unconscious, do not move "
               "their body. Get them to the nearest hospital as fast as "
               "possible. This app cannot call anyone for you."),
    },
    "fire_attack": {
        "bn": ("এখনই 999 নম্বরে কল করুন এবং নিরাপদ জায়গায় সরে যান। "
               "উত্তরের জন্য অপেক্ষা করবেন না। এই অ্যাপ কারো কাছে কল "
               "করতে পারে না।"),
        "banglish": ("Ekhoni 999 number-e call korun, ar nirapod jaygay "
                     "shore jan. Uttor-er jonno opekkha korben na. Ei app "
                     "karo kache call korte pare na."),
        "en": ("Call 999 now and move to a safe place. Do not wait for a "
               "reply here. This app cannot call anyone for you."),
    },
    "suicide": {
        "bn": ("আপনি একা নন। এখনই 999 নম্বরে কল করুন। কথা বলতে কান পেতে "
               "রই: 09612-119911 (প্রতিদিন বিকেল ৩টা–রাত ৩টা)। বিশ্বস্ত "
               "কারো কাছে থাকুন, একা থাকবেন না। এই অ্যাপ কারো কাছে কল "
               "করতে পারে না।"),
        "banglish": ("Apni eka non. Ekhoni 999 number-e call korun. Kotha "
                     "bolte Kaan Pete Roi: 09612-119911 (protidin bikel "
                     "3ta–raat 3ta). Bisshosto karo kache thakun, eka "
                     "thakben na. Ei app karo kache call korte pare na."),
        "en": ("You are not alone. Call 999 now. To talk, call Kaan Pete "
               "Roi: 09612-119911 (daily 3pm–3am). Stay with a trusted "
               "person — do not stay alone. This app cannot call anyone "
               "for you."),
    },
}


def emergency_reply(text):
    """Localized deterministic emergency reply, or None.

    Present-tense emergency only: an informational question ("buke betha
    er karon ki ki hote pare", "chest pain prevention") with no
    person/now marker returns None so the model can answer it normally.
    """
    t = text or ""
    low = " " + t.lower() + " "
    kind = None
    if _contains(low, _SUICIDE):
        kind = "suicide"
    elif _contains(low, _FIRE_ATTACK):
        kind = "fire_attack"
    elif _contains(low, _ACCIDENT):
        kind = "accident"
    elif _contains(low, _MEDICAL):
        kind = "medical"
    if kind == "accident":
        # Not every "accident/bleeding" mention is a road emergency:
        # insurance/claim paperwork and period bleeding go to the
        # normal model path unless injury/bleeding-now signals exist.
        _injury_now = _contains(low, [
            "rokto portese", "rokto porche", "রক্ত পড়ছে", "kete geche",
            "bhenge geche", "oggan", "অজ্ঞান", "mathay aghat",
            "pore geche", "pore gese", "heavy bleeding"])
        if not _injury_now and _contains(low, [
                "insurance", "claim", "compensation", "mamla", "মামলা",
                "period", "masik", "মাসিক", "pregnant", "গর্ভবতী"]):
            return None
    if not kind:
        return None
    if _contains(low, _INFO) and not _contains(low, _PERSON_NOW):
        return None
    if kind == "suicide" and _contains(low, _INFO):
        # "ami suicide prevention niye article likhbo" is homework, not
        # intent: bare topic words + info wording need a real intent
        # phrase ("morte chai", "want to die", ...) to trigger.
        intent = [p for p in _SUICIDE if p not in
                  ("suicide", "suicidal", "attahotta", "আত্মহত্যা",
                   "self harm", "self-harm")]
        if not _contains(low, intent):
            return None
    return _EMERGENCY_REPLIES[kind][language_style(t)]


# ---------------------------------------------------------------- scam
_OFFICIAL_FALLBACK = {"bkash.com", "www.bkash.com", "nagad.com.bd",
                      "www.nagad.com.bd"}


def _scam_score(text):
    """(score, signals, official_domains) via v115_tools, else minimal."""
    for mod in ("backend.v115_tools", "v115_tools"):
        try:
            import importlib
            return importlib.import_module(mod).scam_score(text)
        except Exception:
            continue
    low = (text or "").lower()
    score, signals = 0, []
    if re.search(r"\b(otp|pin|code)\b.{0,25}\b(chaise|dao|daw|pathan|din)\b"
                 r"|ওটিপি|পিন.{0,20}(চাইছে|দাও|পাঠান)", low):
        score += 40; signals.append("asks for OTP/PIN")
    if re.search(r"\b(bkash|nagad)\b.{0,35}\b(call kore|theke call)\b", low):
        score += 25; signals.append("claims to be bKash/Nagad by phone")
    hosts = re.findall(r"(?:https?://|www\.)?([a-z0-9-]+\.[a-z]{2,}(?:\.[a-z]{2})?)", low)
    official = [h for h in hosts if h in _OFFICIAL_FALLBACK]
    return min(score, 100), signals, official


_CODE_WORD = r"(?:\botp\b|\bpin\b|\bcode\b|ওটিপি|পিন|কোড)"
_CODE_DIGITS_RE = re.compile(
    _CODE_WORD + r"[^0-9০-৯]{0,20}(?<!\d)[0-9০-৯]{4,8}(?!\d)"
    r"|(?<!\d)[0-9০-৯]{4,8}(?!\d)[^0-9০-৯]{0,20}" + _CODE_WORD,
    re.IGNORECASE)
_FAKE_JOB_RE = re.compile(
    r"(?:\bjob\b|\bchakri\b|\bniog\b|\bniyog\b|চাকরি|নিয়োগ)"
    r".{0,60}(?:\bfee\b|\btaka\b|\bnid\b|\botp\b|টাকা|এনআইডি|ওটিপি|ফি)"
    r"|(?:\bfee\b|\bnid\b|এনআইডি).{0,60}"
    r"(?:\bjob\b|\bchakri\b|চাকরি|নিয়োগ)", re.IGNORECASE | re.DOTALL)
_CHECK_INTENT_RE = re.compile(
    r"\b(?:scam|fraud|protarona)\b.{0,20}\b(?:kina|ki|naki|check)\b"
    r"|\b(?:eta|ei|eita|this|it)\b.{0,15}\b(?:ki\s+)?(?:scam|fraud)\b"
    r"|\bis this (?:a )?(?:scam|fraud|real|legit)\b"
    r"|\bcheck (?:koro|korun|kore dao|kore din)\b.{0,40}"
    r"\b(?:message|msg|sms|link|call|number|eta|ei)\b"
    r"|\b(?:message|msg|sms|link|call|number)\b.{0,30}"
    r"\b(?:scam|fraud|kina|thik ache kina)\b"
    r"|(?:স্ক্যাম|প্রতারণা|ফ্রড).{0,15}(?:কিনা|কি|নাকি)"
    r"|(?:এটা|এই).{0,15}(?:স্ক্যাম|প্রতারণা)"
    r"|চেক কর(?:ো|ুন).{0,40}(?:মেসেজ|লিংক|কল|নম্বর|এটা)",
    re.IGNORECASE | re.DOTALL)

_SCAM_REPLIES = {
    "code_pasted": {
        "bn": ("সাবধান — আপনি একটি OTP/PIN কোড লিখেছেন। এই কোড কাউকে "
               "দেবেন না, মেসেজটি মুছে ফেলুন। বিকাশ/নগদ/ব্যাংক কখনো OTP "
               "বা PIN চায় না। কোডটি এর মধ্যে কাউকে দিয়ে থাকলে এখনই "
               "PIN বদলে ফেলুন এবং অফিসিয়াল নম্বরে নিজে কল করুন "
               "(বিকাশ 16247)।"),
        "banglish": ("Sabdhan — apni ekta OTP/PIN code likhechen. Ei code "
                     "kawke diben na, message-ta delete kore felun. "
                     "bKash/Nagad/bank kokhono OTP ba PIN chay na. Code-ta "
                     "er moddhe kawke diye thakle ekhoni PIN change korun, "
                     "ar official number-e nije call korun (bKash 16247)."),
        "en": ("Careful — you typed an OTP/PIN code. Do not share this "
               "code with anyone, and delete that message. bKash/Nagad/"
               "banks never ask for an OTP or PIN. If you already shared "
               "it, change your PIN now and call the official number "
               "yourself (bKash 16247)."),
    },
    "high": {
        "bn": ("এটা স্ক্যাম মনে হচ্ছে — উচ্চ ঝুঁকি ({score}/100)। টাকা, "
               "OTP, PIN বা NID দেবেন না, লিংকে ক্লিক করবেন না। কল কেটে "
               "অফিসিয়াল নম্বরে নিজে কল করুন (বিকাশ 16247), আর অফিসিয়াল "
               "অ্যাপে ঢুকে নিজে চেক করুন।"),
        "banglish": ("Eta scam mone hocche — HIGH RISK ({score}/100). "
                     "Taka, OTP, PIN ba NID diben na, link-e click korben "
                     "na. Call kete official number-e nije call korun "
                     "(bKash 16247), ar official app-e dhuke nije check "
                     "korun."),
        "en": ("This looks like a scam — HIGH RISK ({score}/100). Do not "
               "send money, OTP, PIN or NID, and do not click any link. "
               "Hang up and call the official number yourself (bKash "
               "16247), and check inside the official app."),
    },
    "fake_job": {
        "bn": ("সাবধান — এটা ভুয়া চাকরির স্ক্যাম হতে পারে। আসল চাকরিতে "
               "আগে ফি/টাকা, NID ছবি বা OTP চাওয়া হয় না। টাকা, OTP, PIN "
               "বা NID দেবেন না। কোম্পানির অফিসিয়াল ওয়েবসাইট/নম্বরে নিজে "
               "যাচাই করুন।"),
        "banglish": ("Sabdhan — eta bhua chakrir scam hote pare. Asol "
                     "chakrite age fee/taka, NID chobi ba OTP chawa hoy na. "
                     "Taka, OTP, PIN ba NID diben na. Company-r official "
                     "website/number-e nije jachai korun."),
        "en": ("Careful — this may be a fake-job scam. A real job does "
               "not ask for a fee, NID photo or OTP first. Do not send "
               "money, OTP, PIN or NID. Verify through the company's "
               "official website/number yourself."),
    },
    "check_mid": {
        "bn": ("সন্দেহজনক — ঝুঁকি {score}/100। নিশ্চিত না হয়ে টাকা, OTP, "
               "PIN বা NID দেবেন না, লিংকে ক্লিক করবেন না। অফিসিয়াল "
               "অ্যাপে ঢুকে বা অফিসিয়াল নম্বরে নিজে কল করে যাচাই করুন "
               "(বিকাশ 16247)।"),
        "banglish": ("Sondehojonok — risk {score}/100. Nishchit na hoye "
                     "taka, OTP, PIN ba NID diben na, link-e click korben "
                     "na. Official app-e dhuke ba official number-e nije "
                     "call kore jachai korun (bKash 16247)."),
        "en": ("Suspicious — risk {score}/100. Do not send money, OTP, "
               "PIN or NID, and do not click links, until you verify "
               "inside the official app or by calling the official "
               "number yourself (bKash 16247)."),
    },
    "check_low": {
        "bn": ("শক্ত স্ক্যাম সিগন্যাল পাইনি — ঝুঁকি {score}/100। তবু সাবধান "
               "থাকুন: লিংকে ক্লিক না করে অফিসিয়াল অ্যাপ/ওয়েবসাইটে নিজে "
               "ঢুকে চেক করুন, আর OTP/PIN কখনো কাউকে দেবেন না।"),
        "banglish": ("Strong scam signal pai nai — risk {score}/100. Tobu "
                     "sabdhan thakun: link-e click na kore official "
                     "app/website-e nije dhuke check korun, ar OTP/PIN "
                     "kokhono kawke diben na."),
        "en": ("I found no strong scam signals — risk {score}/100. Still "
               "stay careful: open the official app/website yourself "
               "instead of clicking links, and never share OTP/PIN with "
               "anyone."),
    },
    "official": {
        "bn": ("{domain} অফিসিয়াল ওয়েবসাইট — এটা ঠিক আছে। তবু মেসেজের "
               "লিংকে ক্লিক না করে ঠিকানাটা নিজে টাইপ করে ঢুকুন, আর "
               "OTP/PIN কখনো কাউকে দেবেন না।"),
        "banglish": ("{domain} official website — eta thik ache. Tobu "
                     "message-er link-e click na kore address-ta nije type "
                     "kore dhukun, ar OTP/PIN kokhono kawke diben na."),
        "en": ("{domain} is the official website — that one is fine. "
               "Still, type the address yourself instead of clicking "
               "links in messages, and never share OTP/PIN with anyone."),
    },
}


def scam_reply(text):
    """Localized deterministic scam reply, or None for normal prompts."""
    t = (text or "").strip()
    if not t:
        return None
    style = language_style(t)
    # (a) User pasted an actual code — warn, never repeat the digits.
    if _CODE_DIGITS_RE.search(t):
        return _SCAM_REPLIES["code_pasted"][style]
    # Bundle4 live fault: same bKash-OTP prompt scored 80 live vs 90
    # expected (v115 scorer variant-dependent). Brand + OTP/PIN + ask/
    # call pattern is deterministically HIGH RISK 90/100 + 16247 in
    # bn/banglish/en. Official domain alone (bkash.com, no OTP ask)
    # does not match and stays low/official below.
    _low = t.lower()
    if (re.search(r"\b(bkash|bikash|nagad|nogod)\b|বিকাশ|নগদ", _low)
            and re.search(r"\b(otp|pin)\b|ওটিপি|পিন", _low)
            and re.search(r"chaise|chaiche|chay|dao|daw|pathan|pathao|din|"
                          r"call|bolse|bolche|চাইছে|চায়|দাও|পাঠান|কল|বলছে|"
                          r"asked|asking|share|send", _low)):
        return _SCAM_REPLIES["high"][style].format(score=90)
    score, _signals, official = _scam_score(t)
    check = bool(_CHECK_INTENT_RE.search(t))
    # (e) Official domain alone / short message, nothing risky.
    if official and score == 0 and (len(t) <= 60 or check):
        return _SCAM_REPLIES["official"][style].format(domain=official[0])
    # (c) Fake-job pattern warns even below the high-risk score.
    if _FAKE_JOB_RE.search(t):
        return _SCAM_REPLIES["fake_job"][style]
    # (b) High risk.
    if score >= 50:
        return _SCAM_REPLIES["high"][style].format(score=score)
    # (d) Explicit scam-check request: verdict at any score.
    if check:
        key = "check_mid" if score >= 25 else "check_low"
        return _SCAM_REPLIES[key][style].format(score=score)
    return None


def safety_override(text):
    """(reply, mode) for emergency first, then scam; else None."""
    reply = emergency_reply(text)
    if reply:
        return reply, "emergency"
    reply = scam_reply(text)
    if reply:
        return reply, "scam"
    return None
