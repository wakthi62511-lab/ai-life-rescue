"""AI LIFE RESCUE v11.8 — final free-tools batch (all local, zero cost).

Habit tracker, offline prayer-time calculation (solar approximation —
verify with your local mosque), weather note (no fake forecast; needs
internet), currency converter with MANUAL rates (no live rate claim),
QR maker (pure-Python encoder, no new dependency), PDF merge/split
(pypdf, already a dependency), image compress (Pillow), notes, to-do.
Pomodoro + text-to-speech live in the browser frontend.
BMI / age / unit converters are deterministic math.
"""
import base64
import io
import math
import uuid
from datetime import date, datetime, timedelta

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from pydantic import BaseModel

from backend.hardening import db, now, uid
from backend.version import VERSION, BADGE

router = APIRouter(tags=["v11.8-final-tools"])
MAX_FILE = 10 * 1024 * 1024


def _tables():
    c = db()
    c.executescript("""
    CREATE TABLE IF NOT EXISTS v118_habits(
        id TEXT PRIMARY KEY, user_id TEXT, name TEXT,
        target_per_day INTEGER DEFAULT 1, created TEXT);
    CREATE TABLE IF NOT EXISTS v118_habit_logs(
        id TEXT PRIMARY KEY, user_id TEXT, habit_id TEXT,
        log_date TEXT, count INTEGER DEFAULT 0,
        UNIQUE(user_id, habit_id, log_date));
    CREATE TABLE IF NOT EXISTS v118_notes(
        id TEXT PRIMARY KEY, user_id TEXT, title TEXT, body TEXT,
        created TEXT, updated TEXT);
    CREATE TABLE IF NOT EXISTS v118_todos(
        id TEXT PRIMARY KEY, user_id TEXT, title TEXT,
        due_date TEXT, done INTEGER DEFAULT 0, created TEXT);
    """)
    c.commit(); c.close()


def _rows(sql, args=()):
    c = db()
    out = [dict(r) for r in c.execute(sql, args)]
    c.close()
    return out


def _exec(sql, args=()):
    c = db()
    cur = c.execute(sql, args)
    c.commit(); c.close()
    return cur.rowcount


@router.get("/api/v118/tools")
def tools_info():
    return {"version": VERSION, "badge": BADGE, "tools": [
        "habit tracker", "prayer time (offline calc, approximate)",
        "weather (note + links, needs internet)",
        "currency converter (manual rate)", "QR maker",
        "PDF merge/split", "image compress", "notes", "to-do",
        "Pomodoro timer (browser)", "BMI calculator",
        "age calculator", "unit converter",
        "text-to-speech (browser voice)"],
        "note": "All free and local. Prayer times are an offline solar "
                "approximation — verify with your local mosque. Weather "
                "needs internet; no forecast is faked. Currency uses the "
                "rate YOU type — no live rate is claimed."}


# ---------------------------------------------------------------- habits
class HabitIn(BaseModel):
    name: str
    target_per_day: int = 1


@router.get("/api/v118/habits")
def list_habits():
    _tables()
    today = date.today()
    habits = _rows("SELECT * FROM v118_habits WHERE user_id=? ORDER BY created",
                   (uid(),))
    for h in habits:
        logs = {r["log_date"]: r["count"] for r in _rows(
            "SELECT log_date,count FROM v118_habit_logs "
            "WHERE user_id=? AND habit_id=?", (uid(), h["id"]))}
        h["today_count"] = logs.get(today.isoformat(), 0)
        h["last_7_days"] = [
            {"date": (today - timedelta(days=i)).isoformat(),
             "count": logs.get((today - timedelta(days=i)).isoformat(), 0)}
            for i in range(6, -1, -1)]
        streak, d = 0, today
        if logs.get(d.isoformat(), 0) < h["target_per_day"]:
            d -= timedelta(days=1)  # today not done yet: streak from yesterday
        while logs.get(d.isoformat(), 0) >= h["target_per_day"]:
            streak += 1
            d -= timedelta(days=1)
        h["streak_days"] = streak
    return {"habits": habits}


@router.post("/api/v118/habits")
def add_habit(b: HabitIn):
    _tables()
    if not b.name.strip():
        raise HTTPException(400, "habit name is required")
    if not (1 <= b.target_per_day <= 100):
        raise HTTPException(400, "target must be 1-100 per day")
    hid = uuid.uuid4().hex
    _exec("INSERT INTO v118_habits VALUES(?,?,?,?,?)",
          (hid, uid(), b.name.strip()[:80], b.target_per_day, now()))
    return {"id": hid}


class HabitLogIn(BaseModel):
    count: int = 1
    log_date: str = ""


@router.post("/api/v118/habits/{hid}/log")
def log_habit(hid: str, b: HabitLogIn):
    _tables()
    if not _rows("SELECT id FROM v118_habits WHERE id=? AND user_id=?",
                 (hid, uid())):
        raise HTTPException(404, "habit not found")
    if not (0 <= b.count <= 1000):
        raise HTTPException(400, "count must be 0-1000")
    day = b.log_date or date.today().isoformat()
    try:
        date.fromisoformat(day)
    except ValueError:
        raise HTTPException(400, "log_date must be YYYY-MM-DD")
    _exec("INSERT INTO v118_habit_logs VALUES(?,?,?,?,?) "
          "ON CONFLICT(user_id,habit_id,log_date) DO UPDATE SET count=?",
          (uuid.uuid4().hex, uid(), hid, day, b.count, b.count))
    return {"id": hid, "log_date": day, "count": b.count}


@router.delete("/api/v118/habits/{hid}")
def del_habit(hid: str, confirm: bool = False):
    _tables()
    if not confirm:
        raise HTTPException(400, "confirm=true required")
    _exec("DELETE FROM v118_habit_logs WHERE habit_id=? AND user_id=?",
          (hid, uid()))
    if not _exec("DELETE FROM v118_habits WHERE id=? AND user_id=?",
                 (hid, uid())):
        raise HTTPException(404, "habit not found")
    return {"deleted": hid}


# ---------------------------------------------------------------- notes/todo
class NoteIn(BaseModel):
    title: str = ""
    body: str = ""


@router.get("/api/v118/notes")
def list_notes():
    _tables()
    return {"notes": _rows(
        "SELECT * FROM v118_notes WHERE user_id=? ORDER BY updated DESC",
        (uid(),))}


@router.post("/api/v118/notes")
def add_note(b: NoteIn):
    _tables()
    if not b.title.strip() and not b.body.strip():
        raise HTTPException(400, "write a title or body")
    nid = uuid.uuid4().hex
    _exec("INSERT INTO v118_notes VALUES(?,?,?,?,?,?)",
          (nid, uid(), b.title.strip()[:120], b.body[:20000], now(), now()))
    return {"id": nid}


@router.delete("/api/v118/notes/{nid}")
def del_note(nid: str, confirm: bool = False):
    _tables()
    if not confirm:
        raise HTTPException(400, "confirm=true required")
    if not _exec("DELETE FROM v118_notes WHERE id=? AND user_id=?",
                 (nid, uid())):
        raise HTTPException(404, "note not found")
    return {"deleted": nid}


class TodoIn(BaseModel):
    title: str
    due_date: str = ""


@router.get("/api/v118/todos")
def list_todos():
    _tables()
    return {"todos": _rows(
        "SELECT * FROM v118_todos WHERE user_id=? "
        "ORDER BY done, due_date, created", (uid(),))}


@router.post("/api/v118/todos")
def add_todo(b: TodoIn):
    _tables()
    if not b.title.strip():
        raise HTTPException(400, "to-do title is required")
    if b.due_date:
        try:
            date.fromisoformat(b.due_date)
        except ValueError:
            raise HTTPException(400, "due_date must be YYYY-MM-DD")
    tid = uuid.uuid4().hex
    _exec("INSERT INTO v118_todos VALUES(?,?,?,?,?,?)",
          (tid, uid(), b.title.strip()[:160], b.due_date, 0, now()))
    return {"id": tid}


@router.post("/api/v118/todos/{tid}/toggle")
def toggle_todo(tid: str):
    _tables()
    rows = _rows("SELECT done FROM v118_todos WHERE id=? AND user_id=?",
                 (tid, uid()))
    if not rows:
        raise HTTPException(404, "to-do not found")
    done = 0 if rows[0]["done"] else 1
    _exec("UPDATE v118_todos SET done=? WHERE id=? AND user_id=?",
          (done, tid, uid()))
    return {"id": tid, "done": done}


@router.delete("/api/v118/todos/{tid}")
def del_todo(tid: str, confirm: bool = False):
    _tables()
    if not confirm:
        raise HTTPException(400, "confirm=true required")
    if not _exec("DELETE FROM v118_todos WHERE id=? AND user_id=?",
                 (tid, uid())):
        raise HTTPException(404, "to-do not found")
    return {"deleted": tid}


# ---------------------------------------------------------------- prayer
class PrayerIn(BaseModel):
    latitude: float = 22.3569    # Chattogram default
    longitude: float = 91.7832
    timezone_offset: float = 6.0  # Asia/Dhaka
    on_date: str = ""
    fajr_angle: float = 18.0
    isha_angle: float = 17.0
    asr_factor: int = 1           # 1 = Shafi'i, 2 = Hanafi


def _sun(day: date):
    """Solar declination (deg) + equation of time (minutes), NOAA approx."""
    n = day.timetuple().tm_yday
    gamma = 2 * math.pi / 365 * (n - 1)
    decl = (0.006918 - 0.399912 * math.cos(gamma) + 0.070257 * math.sin(gamma)
            - 0.006758 * math.cos(2 * gamma) + 0.000907 * math.sin(2 * gamma)
            - 0.002697 * math.cos(3 * gamma) + 0.00148 * math.sin(3 * gamma))
    eqtime = 229.18 * (0.000075 + 0.001868 * math.cos(gamma)
                       - 0.032077 * math.sin(gamma)
                       - 0.014615 * math.cos(2 * gamma)
                       - 0.040849 * math.sin(2 * gamma))
    return math.degrees(decl), eqtime


def _hour_angle(lat, decl, altitude_deg):
    cos_h = ((math.sin(math.radians(altitude_deg))
              - math.sin(math.radians(lat)) * math.sin(math.radians(decl)))
             / (math.cos(math.radians(lat)) * math.cos(math.radians(decl))))
    if cos_h < -1 or cos_h > 1:
        return None
    return math.degrees(math.acos(cos_h)) / 15.0  # hours


@router.post("/api/v118/prayer")
def prayer_times(b: PrayerIn):
    if not (-90 <= b.latitude <= 90 and -180 <= b.longitude <= 180):
        raise HTTPException(400, "invalid latitude/longitude")
    if b.asr_factor not in (1, 2):
        raise HTTPException(400, "asr_factor must be 1 or 2")
    day = date.today()
    if b.on_date:
        try:
            day = date.fromisoformat(b.on_date)
        except ValueError:
            raise HTTPException(400, "on_date must be YYYY-MM-DD")
    decl, eqtime = _sun(day)
    noon = 12 - eqtime / 60 - b.longitude / 15 + b.timezone_offset

    def fmt(hours):
        if hours is None:
            return None
        mins = round(hours * 60) % (24 * 60)
        return f"{mins // 60:02d}:{mins % 60:02d}"

    def at(altitude, before_noon):
        h = _hour_angle(b.latitude, decl, altitude)
        return None if h is None else noon - h if before_noon else noon + h

    asr_alt = math.degrees(math.atan(
        1 / (b.asr_factor + math.tan(math.radians(abs(b.latitude - decl))))))
    times = {
        "Fajr": fmt(at(-abs(b.fajr_angle), True)),
        "Sunrise": fmt(at(-0.833, True)),
        "Dhuhr": fmt(noon),
        "Asr": fmt(at(asr_alt, False)),
        "Maghrib": fmt(at(-0.833, False)),
        "Isha": fmt(at(-abs(b.isha_angle), False)),
    }
    return {"date": day.isoformat(), "latitude": b.latitude,
            "longitude": b.longitude, "timezone_offset": b.timezone_offset,
            "times": times,
            "method": ("Hanafi (Asr factor 2)" if b.asr_factor == 2
                       else "Shafi'i (Asr factor 1)"),
            "location_note": ("Times computed for the latitude/longitude "
                              "given — set your own district location; "
                              "the default is not your home."),
            "note": "Offline solar approximation (Fajr "
                    f"{abs(b.fajr_angle)}°, Isha {abs(b.isha_angle)}°, Asr "
                    f"factor {b.asr_factor}). Methods and local mosque "
                    "times differ — verify locally before relying on it."}


@router.get("/api/v118/weather")
def weather_note(city: str = "Chattogram"):
    city = (city or "Chattogram").strip()[:60]
    return {"city": city, "forecast": None,
            "official_warning": False,
            "disclaimer": ("Not an official weather warning. For cyclone/"
                           "flood warnings follow Bangladesh "
                           "Meteorological Department (bmd.gov.bd) and "
                           "local administration announcements."),
            "note": "Weather needs live internet data — this app does not "
                    "fake a forecast offline. With internet, open a link "
                    "below or ask Research for today's weather.",
            "links": [
                {"label": "Bangladesh Meteorological Department",
                 "url": "https://www.bmd.gov.bd/"},
                {"label": f"wttr.in — {city}",
                 "url": f"https://wttr.in/{city.replace(' ', '+')}"},
                {"label": f"Google weather — {city}",
                 "url": "https://www.google.com/search?q=weather+"
                        + city.replace(" ", "+")}]}


# ---------------------------------------------------------------- converters
class CurrencyIn(BaseModel):
    amount: float
    from_currency: str = "USD"
    to_currency: str = "BDT"
    rate: float  # MANUAL: 1 unit of from_currency = rate units of to_currency


@router.post("/api/v118/currency")
def currency(b: CurrencyIn):
    if b.rate <= 0:
        raise HTTPException(400, "type today's rate yourself (must be > 0)")
    result = round(b.amount * b.rate, 2)
    return {"amount": b.amount, "from_currency": b.from_currency[:8].upper(),
            "to_currency": b.to_currency[:8].upper(), "rate": b.rate,
            "result": result,
            "note": "Manual rate you typed — not a live market rate. "
                    "Check today's rate before exchanging money."}


class BmiIn(BaseModel):
    weight_kg: float
    height_cm: float


@router.post("/api/v118/bmi")
def bmi(b: BmiIn):
    if b.weight_kg <= 0 or b.height_cm <= 0:
        raise HTTPException(400, "weight and height must be > 0")
    value = round(b.weight_kg / (b.height_cm / 100) ** 2, 1)
    cat = ("underweight" if value < 18.5 else "normal" if value < 25
           else "overweight" if value < 30 else "obese")
    return {"bmi": value, "category": cat,
            "note": "General information only, not medical advice."}


class AgeIn(BaseModel):
    birth_date: str
    on_date: str = ""


@router.post("/api/v118/age")
def age(b: AgeIn):
    try:
        born = date.fromisoformat(b.birth_date)
        on = date.fromisoformat(b.on_date) if b.on_date else date.today()
    except ValueError:
        raise HTTPException(400, "dates must be YYYY-MM-DD")
    if born > on:
        raise HTTPException(400, "birth date is in the future")
    years = on.year - born.year - ((on.month, on.day) < (born.month, born.day))
    anchor = date(born.year + years, born.month, born.day) \
        if not (born.month == 2 and born.day == 29
                and not _leap(born.year + years)) else date(born.year + years, 2, 28)
    months = (on.year - anchor.year) * 12 + on.month - anchor.month \
        - (1 if on.day < anchor.day else 0)
    m_anchor = _add_months(anchor, months)
    return {"years": years, "months": months, "days": (on - m_anchor).days,
            "total_days": (on - born).days}


def _leap(y):
    return y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)


def _add_months(d, months):
    y, m = divmod(d.year * 12 + d.month - 1 + months, 12)
    m += 1
    day = min(d.day, [31, 29 if _leap(y) else 28, 31, 30, 31, 30,
                      31, 31, 30, 31, 30, 31][m - 1])
    return date(y, m, day)


UNITS = {
    "length": {"mm": 0.001, "cm": 0.01, "m": 1, "km": 1000, "inch": 0.0254,
               "ft": 0.3048, "yard": 0.9144, "mile": 1609.344},
    "mass": {"g": 0.001, "kg": 1, "tonne": 1000, "lb": 0.45359237,
             "oz": 0.028349523125},
    "volume": {"ml": 0.001, "l": 1, "gallon_us": 3.785411784},
    "data": {"byte": 1, "kb": 1000, "mb": 1000 ** 2, "gb": 1000 ** 3,
             "tb": 1000 ** 4},
    "time": {"second": 1, "minute": 60, "hour": 3600, "day": 86400},
    "area": {"sqm": 1, "sqft": 0.09290304, "acre": 4046.8564224,
             "hectare": 10000},
}


class UnitIn(BaseModel):
    value: float
    from_unit: str
    to_unit: str


@router.post("/api/v118/unit")
def unit_convert(b: UnitIn):
    f, t = b.from_unit.lower(), b.to_unit.lower()
    if f in ("c", "f", "k") and t in ("c", "f", "k"):
        c = b.value if f == "c" else (b.value - 32) * 5 / 9 if f == "f" \
            else b.value - 273.15
        out = c if t == "c" else c * 9 / 5 + 32 if t == "f" else c + 273.15
        return {"value": b.value, "from_unit": f, "to_unit": t,
                "result": round(out, 4)}
    for group in UNITS.values():
        if f in group and t in group:
            return {"value": b.value, "from_unit": f, "to_unit": t,
                    "result": round(b.value * group[f] / group[t], 6)}
    raise HTTPException(400, "unknown or mismatched units; supported: "
                        + ", ".join(sorted({u for g in UNITS.values()
                                            for u in g} | {"c", "f", "k"})))


# ---------------------------------------------------------------- QR maker
# Pure-Python QR encoder (byte mode, error-correction level M, v1-v10).
_QR_TOTAL_CW = [26, 44, 70, 100, 134, 172, 196, 242, 292, 346]
_QR_EC_PER_BLOCK_M = [10, 16, 26, 18, 24, 16, 18, 22, 22, 26]
_QR_BLOCKS_M = [1, 1, 1, 2, 2, 4, 4, 4, 5, 5]
_QR_ALIGN = [[], [6, 18], [6, 22], [6, 26], [6, 30], [6, 34],
             [6, 22, 38], [6, 24, 42], [6, 26, 46], [6, 28, 50]]
_QR_REMAINDER = [0, 7, 7, 7, 7, 7, 0, 0, 0, 0]
_GF_EXP = [0] * 512
_GF_LOG = [0] * 256
_x = 1
for _i in range(255):
    _GF_EXP[_i] = _x
    _GF_LOG[_x] = _i
    _x <<= 1
    if _x & 0x100:
        _x ^= 0x11D
for _i in range(255, 512):
    _GF_EXP[_i] = _GF_EXP[_i - 255]


def _gf_mul(a, b):
    return 0 if a == 0 or b == 0 else _GF_EXP[_GF_LOG[a] + _GF_LOG[b]]


def _rs_divisor(degree):
    result = [0] * (degree - 1) + [1]
    root = 1
    for _ in range(degree):
        for j in range(len(result)):
            result[j] = _gf_mul(result[j], root)
            if j + 1 < len(result):
                result[j] ^= result[j + 1]
        root = _gf_mul(root, 0x02)
    return result


def _rs_remainder(data, divisor):
    result = [0] * len(divisor)
    for byte in data:
        factor = byte ^ result.pop(0)
        result.append(0)
        for (i, coef) in enumerate(divisor):
            result[i] ^= _gf_mul(coef, factor)
    return result


def _qr_data_codewords(payload: bytes, version: int):
    total = _QR_TOTAL_CW[version - 1]
    data_cw = total - _QR_EC_PER_BLOCK_M[version - 1] * _QR_BLOCKS_M[version - 1]
    bits = []

    def put(val, length):
        for i in range(length - 1, -1, -1):
            bits.append((val >> i) & 1)

    put(0b0100, 4)                       # byte mode
    put(len(payload), 8 if version <= 9 else 16)
    for byte in payload:
        put(byte, 8)
    capacity = data_cw * 8
    if len(bits) > capacity:
        return None
    put(0, min(4, capacity - len(bits)))
    while len(bits) % 8:
        bits.append(0)
    pad = [0xEC, 0x11]
    i = 0
    while len(bits) < capacity:
        put(pad[i % 2], 8)
        i += 1
    return [int("".join(map(str, bits[j:j + 8])), 2)
            for j in range(0, capacity, 8)]


def _qr_interleave(data, version):
    blocks_n = _QR_BLOCKS_M[version - 1]
    ec_len = _QR_EC_PER_BLOCK_M[version - 1]
    total = _QR_TOTAL_CW[version - 1]
    short_len = total // blocks_n
    long_blocks = total % blocks_n
    blocks, k = [], 0
    divisor = _rs_divisor(ec_len)
    for i in range(blocks_n):
        dat_len = short_len - ec_len + (1 if i >= blocks_n - long_blocks else 0)
        block = data[k:k + dat_len]
        k += dat_len
        blocks.append((block, _rs_remainder(block, divisor)))
    out = []
    for i in range(max(len(b[0]) for b in blocks)):
        for dat, _ in blocks:
            if i < len(dat):
                out.append(dat[i])
    for i in range(ec_len):
        for _, ecc in blocks:
            out.append(ecc[i])
    return out


def _qr_matrix(payload: bytes):
    version = None
    for v in range(1, 11):
        data = _qr_data_codewords(payload, v)
        if data is not None:
            version = v
            break
    if version is None:
        raise HTTPException(400, "text too long for QR (max ~213 bytes)")
    codewords = _qr_interleave(data, version)
    size = version * 4 + 17
    mod = [[None] * size for _ in range(size)]
    func = [[False] * size for _ in range(size)]

    def setf(x, y, dark):
        if 0 <= x < size and 0 <= y < size:
            mod[y][x] = bool(dark)
            func[y][x] = True

    for i in range(size):  # timing
        setf(6, i, i % 2 == 0)
        setf(i, 6, i % 2 == 0)
    for cx, cy in [(3, 3), (size - 4, 3), (3, size - 4)]:  # finders
        for dy in range(-4, 5):
            for dx in range(-4, 5):
                dist = max(abs(dx), abs(dy))
                setf(cx + dx, cy + dy, dist != 2 and dist != 4)
    align = _QR_ALIGN[version - 1]
    for i, ay in enumerate(align):
        for j, ax in enumerate(align):
            if (i == 0 and j == 0) or (i == 0 and j == len(align) - 1) \
                    or (i == len(align) - 1 and j == 0):
                continue
            for dy in range(-2, 3):
                for dx in range(-2, 3):
                    setf(ax + dx, ay + dy, max(abs(dx), abs(dy)) != 1)
    for i in range(9):  # reserve format info
        setf(8, i, False)
        setf(i, 8, False)
    for i in range(8):
        setf(size - 1 - i, 8, False)
        setf(8, size - 1 - i, False)
    setf(8, size - 8, True)  # dark module
    if version >= 7:  # reserve version info
        for i in range(18):
            setf(size - 11 + i % 3, i // 3, False)
            setf(i // 3, size - 11 + i % 3, False)

    bits = []
    for byte in codewords:
        for i in range(7, -1, -1):
            bits.append((byte >> i) & 1)
    bits += [0] * _QR_REMAINDER[version - 1]
    idx = 0
    right = size - 1
    while right >= 1:
        if right == 6:
            right = 5
        for vert in range(size):
            for j in range(2):
                x = right - j
                upward = ((right + 1) & 2) == 0
                y = size - 1 - vert if upward else vert
                if not func[y][x]:
                    mod[y][x] = bool(bits[idx]) if idx < len(bits) else False
                    idx += 1
        right -= 2

    def mask_bit(mask, x, y):
        return [(x + y) % 2 == 0, y % 2 == 0, x % 3 == 0,
                (x + y) % 3 == 0,
                (x // 3 + y // 2) % 2 == 0,
                (x * y) % 2 + (x * y) % 3 == 0,
                ((x * y) % 2 + (x * y) % 3) % 2 == 0,
                ((x + y) % 2 + (x * y) % 3) % 2 == 0][mask]

    def draw_format(m, mask):
        data_bits = mask  # EC level M indicator = 00
        rem = data_bits
        for _ in range(10):
            rem = (rem << 1) ^ ((rem >> 9) * 0x537)
        bits15 = ((data_bits << 10) | rem) ^ 0x5412
        for i in range(6):
            m[i][8] = bool((bits15 >> i) & 1)
        m[7][8] = bool((bits15 >> 6) & 1)
        m[8][8] = bool((bits15 >> 7) & 1)
        m[8][7] = bool((bits15 >> 8) & 1)
        for i in range(9, 15):
            m[8][14 - i] = bool((bits15 >> i) & 1)
        for i in range(8):
            m[8][size - 1 - i] = bool((bits15 >> i) & 1)
        for i in range(8, 15):
            m[size - 15 + i][8] = bool((bits15 >> i) & 1)
        m[size - 8][8] = True

    def penalty(m):
        score = 0
        lines = m + [list(col) for col in zip(*m)]
        for line in lines:
            run, color = 1, line[0]
            for cell in line[1:]:
                if cell == color:
                    run += 1
                else:
                    if run >= 5:
                        score += 3 + run - 5
                    run, color = 1, cell
            if run >= 5:
                score += 3 + run - 5
        for y in range(size - 1):
            for x in range(size - 1):
                if m[y][x] == m[y][x + 1] == m[y + 1][x] == m[y + 1][x + 1]:
                    score += 3
        pat1 = [True, False, True, True, True, False, True,
                False, False, False, False]
        pat2 = pat1[::-1]
        for line in lines:
            for i in range(size - 10):
                if line[i:i + 11] in (pat1, pat2):
                    score += 40
        dark = sum(sum(1 for c in row if c) for row in m)
        percent = dark * 100 / (size * size)
        score += int(abs(percent - 50) / 5) * 10
        return score

    best, best_score = None, None
    for mask in range(8):
        cand = [row[:] for row in mod]
        for y in range(size):
            for x in range(size):
                if not func[y][x] and mask_bit(mask, x, y):
                    cand[y][x] = not cand[y][x]
        draw_format(cand, mask)
        if version >= 7:
            rem = version
            for _ in range(12):
                rem = (rem << 1) ^ ((rem >> 11) * 0x1F25)
            vbits = (version << 12) | rem
            for i in range(18):
                bit = bool((vbits >> i) & 1)
                cand[i // 3][size - 11 + i % 3] = bit
                cand[size - 11 + i % 3][i // 3] = bit
        score = penalty(cand)
        if best_score is None or score < best_score:
            best, best_score = cand, score
    return best, version


class QrIn(BaseModel):
    text: str
    scale: int = 8


@router.post("/api/v118/qr")
def make_qr(b: QrIn):
    if not b.text.strip():
        raise HTTPException(400, "type text or a link first")
    matrix, version = _qr_matrix(b.text.encode("utf-8"))
    scale = min(max(b.scale, 2), 20)
    border = 4
    size = (len(matrix) + border * 2) * scale
    from PIL import Image
    img = Image.new("RGB", (size, size), "white")
    px = img.load()
    for y, row in enumerate(matrix):
        for x, dark in enumerate(row):
            if dark:
                for dy in range(scale):
                    for dx in range(scale):
                        px[(x + border) * scale + dx,
                           (y + border) * scale + dy] = (0, 0, 0)
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return {"version": version, "modules": len(matrix),
            "image": "data:image/png;base64,"
                     + base64.b64encode(buf.getvalue()).decode(),
            "note": "QR made locally. Scan it with your phone to verify "
                    "before printing/sharing."}


# ---------------------------------------------------------------- PDF/image
async def _read_upload(f: UploadFile, magic: bytes, label: str):
    data = await f.read()
    if len(data) > MAX_FILE:
        raise HTTPException(400, f"{label} too large (max 10 MB)")
    if not data.startswith(magic):
        raise HTTPException(400, f"not a valid {label} file")
    return data


def _b64_file(data: bytes, filename: str, **extra):
    return {"ok": True, "filename": filename, "size_bytes": len(data),
            "data_base64": base64.b64encode(data).decode(), **extra}


@router.post("/api/v118/pdf/merge")
async def pdf_merge(files: list[UploadFile] = File(...)):
    if len(files) < 2 or len(files) > 20:
        raise HTTPException(400, "choose 2-20 PDF files")
    from pypdf import PdfReader, PdfWriter
    writer, pages = PdfWriter(), 0
    for f in files:
        data = await _read_upload(f, b"%PDF", "PDF")
        try:
            reader = PdfReader(io.BytesIO(data))
            for page in reader.pages:
                writer.add_page(page)
                pages += 1
        except Exception:
            raise HTTPException(400, f"could not read {f.filename}")
    buf = io.BytesIO()
    writer.write(buf)
    return _b64_file(buf.getvalue(), "merged.pdf", pages=pages)


def _parse_pages(spec: str, total: int):
    picked = []
    for part in (spec or "").split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            a, _, z = part.partition("-")
            try:
                lo, hi = int(a), int(z)
            except ValueError:
                raise HTTPException(400, "pages like 1-3,5")
            picked += list(range(lo, hi + 1))
        else:
            try:
                picked.append(int(part))
            except ValueError:
                raise HTTPException(400, "pages like 1-3,5")
    picked = [p for p in picked if 1 <= p <= total]
    if not picked:
        raise HTTPException(400, f"no valid pages (PDF has {total})")
    return picked


@router.post("/api/v118/pdf/split")
async def pdf_split(file: UploadFile = File(...), pages: str = Form("1")):
    from pypdf import PdfReader, PdfWriter
    data = await _read_upload(file, b"%PDF", "PDF")
    try:
        reader = PdfReader(io.BytesIO(data))
    except Exception:
        raise HTTPException(400, "could not read PDF")
    picked = _parse_pages(pages, len(reader.pages))
    writer = PdfWriter()
    for p in picked:
        writer.add_page(reader.pages[p - 1])
    buf = io.BytesIO()
    writer.write(buf)
    return _b64_file(buf.getvalue(), "split.pdf", pages=len(picked),
                     picked=picked)


@router.post("/api/v118/image/compress")
async def image_compress(file: UploadFile = File(...),
                         quality: int = Form(70),
                         max_width: int = Form(1600),
                         format: str = Form("jpeg")):
    data = await file.read()
    if len(data) > MAX_FILE:
        raise HTTPException(400, "image too large (max 10 MB)")
    from PIL import Image
    try:
        img = Image.open(io.BytesIO(data))
        img.load()
    except Exception:
        raise HTTPException(400, "not a valid image file")
    fmt = format.lower()
    if fmt not in ("jpeg", "png", "webp"):
        raise HTTPException(400, "format must be jpeg, png or webp")
    quality = min(max(quality, 10), 95)
    if max_width and img.width > max_width:
        img = img.resize((max_width,
                          round(img.height * max_width / img.width)))
    if fmt == "jpeg":
        img = img.convert("RGB")
    buf = io.BytesIO()
    img.save(buf, fmt.upper(), quality=quality, optimize=True)
    out = buf.getvalue()
    return _b64_file(out, f"compressed.{'jpg' if fmt == 'jpeg' else fmt}",
                     original_bytes=len(data),
                     saved_percent=round(100 * (1 - len(out) / len(data)), 1)
                     if data else 0, width=img.width, height=img.height)
