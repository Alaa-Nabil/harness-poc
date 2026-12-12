"""Input validation: returns lists of {path, message}. No side effects."""
import re
from datetime import date, datetime

from engine import ADDONS, MAX_ADDON_PER_CYCLE, PLANS

MSISDN_RE = re.compile(r"^[0-9]{4} [0-9]{3} [0-9]{4}$")
DATE_RE = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")
TS_RE = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}$")
CYCLE_RE = re.compile(r"^[0-9]{4}-[0-9]{2}$")
TYPES = ("data", "voice", "sms")
ZONES = ("home", "zone1", "zone2")
MAX_QUANTITY = 1_000_000_000
MAX_LINES = 5


def real_date(s):
    if not isinstance(s, str) or not DATE_RE.match(s):
        return False
    try:
        date.fromisoformat(s)
        return True
    except ValueError:
        return False


def real_cycle(s):
    return isinstance(s, str) and bool(CYCLE_RE.match(s)) and 1 <= int(s[5:7]) <= 12 and int(s[:4]) >= 1


def real_timestamp(s):
    if not isinstance(s, str) or not TS_RE.match(s):
        return False
    try:
        datetime.fromisoformat(s)
        return True
    except ValueError:
        return False


def record_problems(ts, line, typ, zone, qty, known_lines):
    """Messages for one usage record. qty is an int or None when it was not a whole number."""
    out = []
    if not real_timestamp(ts):
        out.append(f"{ts} is not a real date and time")
    if line not in known_lines:
        out.append(f"line {line} is not on this account")
    if typ not in TYPES:
        out.append("type must be data, voice or sms")
    if zone not in ZONES:
        out.append("zone must be home, zone1 or zone2")
    if qty is None or qty < 1:
        out.append("quantity must be a whole number greater than 0")
    elif qty > MAX_QUANTITY:
        out.append("quantity must be at most 1,000,000,000")
    return out


def check_account(account):
    errs = []

    def add(path, message):
        errs.append({"path": path, "message": message})

    if not isinstance(account.get("lines"), list) or not 1 <= len(account["lines"]) <= MAX_LINES:
        add("account.lines", "An account has 1 to 5 lines")
        return errs
    vat = account.get("vat_rate", 20)
    if isinstance(vat, bool) or not isinstance(vat, (int, float)) or not 0 <= vat <= 100:
        add("account.vat_rate", "vat_rate must be a number from 0 to 100")
    seen = {}
    for i, ln in enumerate(account["lines"]):
        p = f"account.lines[{i}]"
        if not isinstance(ln, dict):
            add(p, "line must be an object")
            continue
        m = ln.get("msisdn")
        if not isinstance(m, str) or not MSISDN_RE.match(m):
            add(f"{p}.msisdn", "MSISDN must look like 0700 555 0101")
        elif m in seen:
            add(f"{p}.msisdn", f"MSISDN {m} is used by more than one line")
        else:
            seen[m] = i
        n = ln.get("name")
        if not isinstance(n, str) or not 1 <= len(n) <= 30:
            add(f"{p}.name", "name must have 1 to 30 characters")
        if not real_date(ln.get("start_date")):
            add(f"{p}.start_date", "start_date must be a real date YYYY-MM-DD")
        hist = ln.get("plan_history")
        if not isinstance(hist, list) or not hist:
            add(f"{p}.plan_history", "plan_history needs at least one entry")
        else:
            prev = ""
            for j, h in enumerate(hist):
                hp = f"{p}.plan_history[{j}]"
                if not isinstance(h, dict):
                    add(hp, "entry must be an object")
                    continue
                if h.get("plan") not in PLANS:
                    add(f"{hp}.plan", "plan must be one of start5, plus20, max")
                if not real_date(h.get("from")):
                    add(f"{hp}.from", "from must be a real date YYYY-MM-DD")
                elif h["from"] <= prev:
                    add(f"{hp}.from", "plan_history dates must be in ascending order")
                else:
                    prev = h["from"]
        addons = ln.get("addons", [])
        if not isinstance(addons, list):
            add(f"{p}.addons", "addons must be a list")
            addons = []
        counts = {}
        for j, a in enumerate(addons):
            ap = f"{p}.addons[{j}]"
            if not isinstance(a, dict) or a.get("addon") not in ADDONS:
                add(f"{ap}.addon", "addon must be one of data_boost, talk_500, world_pass")
            elif not real_cycle(a.get("cycle")):
                add(f"{ap}.cycle", "cycle must look like YYYY-MM")
            else:
                k = (a["addon"], a["cycle"])
                counts[k] = counts.get(k, 0) + 1
                if counts[k] == MAX_ADDON_PER_CYCLE + 1:
                    add(f"{ap}.addon", f"{ADDONS[a['addon']]['name']} can be bought at most "
                                       f"{MAX_ADDON_PER_CYCLE} times per cycle and line")
    usage = account.get("usage")
    if not isinstance(usage, list):
        add("account.usage", "usage must be a list")
        return errs
    for i, r in enumerate(usage):
        if not isinstance(r, dict):
            add(f"account.usage[{i}]", "record must be an object")
            continue
        q = r.get("quantity")
        q = q if isinstance(q, int) and not isinstance(q, bool) else None
        for msg in record_problems(r.get("timestamp"), r.get("line"), r.get("type"), r.get("zone"), q, seen):
            field = msg.split(" ")[0] if msg.split(" ")[0] in ("type", "zone", "quantity", "line") else "timestamp"
            add(f"account.usage[{i}].{field}", msg)
        if len(errs) > 50:
            break
    return errs
