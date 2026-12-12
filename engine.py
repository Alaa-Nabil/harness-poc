"""MyTelco rules engine: plans, cycles, usage, bills, forecast, advisor. Pure functions, money in whole cents."""
import calendar
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP

# ------------------------------------------------------------------ constants
PLANS = {
    "start5": {"name": "Start 5", "fee": 1000, "data": 5120, "minutes": 200, "sms": 100},
    "plus20": {"name": "Plus 20", "fee": 2000, "data": 20480, "minutes": 1000, "sms": None},
    "max": {"name": "Max Unlimited", "fee": 3500, "data": None, "minutes": None, "sms": None},
}
ADDONS = {
    "data_boost": {"name": "Data Boost 10 GB", "price": 800, "data": 10240, "noun": "data", "gives": "+10 GB data (10,240 MB)"},
    "talk_500": {"name": "Talk 500", "price": 500, "minutes": 500, "noun": "minute", "gives": "+500 minutes"},
    "world_pass": {"name": "World Pass", "price": 1500, "z2_data": 1024, "z2_minutes": 30, "noun": "roaming",
                   "gives": "Zone 2: 1,024 MB data and 30 minutes, used before zone 2 charges apply"},
}
FAIR_USE_MB = 204800
MAX_ADDON_PER_CYCLE = 3
RATE_DATA_BLOCK, RATE_VOICE, RATE_SMS = 20, 10, 5            # cents, before VAT
RATE_Z2_BLOCK, RATE_Z2_VOICE, RATE_Z2_SMS = 100, 150, 30
RECORD_CAP = 200
LABELS = {"data": "Data", "minutes": "Minutes", "sms": "SMS"}


class ApiError(Exception):
    """Carries a list of {path, message} for an HTTP 400."""

    def __init__(self, errors):
        super().__init__(errors[0]["message"] if errors else "error")
        self.errors = errors


def err(path, message):
    return ApiError([{"path": path, "message": message}])


# ------------------------------------------------------------------ small helpers
def money(cents):
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return f"{sign}{cents // 100}.{cents % 100:02d}"


def half_up_div(n, d):
    """n / d rounded half up (n >= 0, d > 0)."""
    return (2 * n + d) // (2 * d)


def ceil_div(a, b):
    return -(-a // b)


def to_date(s):
    return date(int(s[:4]), int(s[5:7]), int(s[8:10]))


def cycle_of(day):
    return day[:7]


def cycle_bounds(cycle):
    days = calendar.monthrange(int(cycle[:4]), int(cycle[5:7]))[1]
    return f"{cycle}-01", f"{cycle}-{days:02d}", days


def add_months(cycle, n):
    idx = int(cycle[:4]) * 12 + int(cycle[5:7]) - 1 + n
    return f"{idx // 12:04d}-{idx % 12 + 1:02d}"


def vat_of(subtotal, rate):
    return int((Decimal(subtotal) * rate / 100).quantize(Decimal(1), rounding=ROUND_HALF_UP))


def tenths(used, allowance):
    """used / allowance in percent, rounded half up to one decimal, as a string."""
    t = half_up_div(used * 1000, allowance)
    return f"{t // 10}.{t % 10}"


def gb(mb):
    h = half_up_div(mb * 100, 1024)
    return f"{h // 100}.{h % 100:02d}"


def months_between(start, cycle_start):
    y1, m1, d1 = int(start[:4]), int(start[5:7]), int(start[8:10])
    y2, m2, d2 = int(cycle_start[:4]), int(cycle_start[5:7]), int(cycle_start[8:10])
    return (y2 - y1) * 12 + (m2 - m1) - (1 if d2 < d1 else 0)


class Book:
    """An account with its usage grouped by (line, cycle)."""

    def __init__(self, account):
        self.account = account
        self.vat = Decimal(str(account.get("vat_rate", 20)))
        self.lines = {ln["msisdn"]: ln for ln in account["lines"]}
        self.by = {}
        for r in account["usage"]:
            self.by.setdefault((r["line"], r["timestamp"][:7]), []).append(r)

    def records(self, msisdn, cycle):
        return self.by.get((msisdn, cycle), [])

    def cycles_of(self, msisdn):
        return sorted({c for (m, c) in self.by if m == msisdn})


# ------------------------------------------------------------------ usage, allowances
def summarize(records):
    s = {"data": 0, "minutes": 0, "sms": 0, "z2_data": 0, "z2_minutes": 0, "z2_sms": 0}
    for r in records:
        z2 = r["zone"] == "zone2"
        t, q = r["type"], r["quantity"]
        if t == "voice":
            s["z2_minutes" if z2 else "minutes"] += ceil_div(q, 60)
        elif t == "data":
            s["z2_data" if z2 else "data"] += q
        else:
            s["z2_sms" if z2 else "sms"] += q
    return s


def plan_on(line, day):
    hist = line["plan_history"]
    plan = hist[0]["plan"]
    for h in hist:
        if h["from"] <= day:
            plan = h["plan"]
    return plan


def addon_counts(line, cycle):
    counts = {}
    for a in line.get("addons", []):
        if a["cycle"] == cycle:
            counts[a["addon"]] = counts.get(a["addon"], 0) + 1
    return counts


def allowance_for(line, cycle, as_of=None):
    """Allowances of a cycle; None means unlimited."""
    ref = as_of if as_of and cycle_of(as_of) == cycle else cycle_bounds(cycle)[1]
    plan = PLANS[plan_on(line, ref)]
    counts = addon_counts(line, cycle)
    out = {}
    for key in ("data", "minutes", "sms"):
        v = plan[key]
        if v is not None:
            v += sum(ADDONS[a].get(key, 0) * n for a, n in counts.items())
        out[key] = v
    for key in ("z2_data", "z2_minutes"):
        out[key] = sum(ADDONS[a].get(key, 0) * n for a, n in counts.items())
    return out


def fee_lines(line, cycle):
    start, end, dim = cycle_bounds(cycle)
    hist = sorted(line["plan_history"], key=lambda h: h["from"])
    out = []
    for i, h in enumerate(hist):
        s = max(h["from"], start, line["start_date"])
        e = end
        if i + 1 < len(hist):
            e = min((to_date(hist[i + 1]["from"]) - timedelta(days=1)).isoformat(), end)
        if e < s:
            continue
        days = (to_date(e) - to_date(s)).days + 1
        out.append({"plan": h["plan"], "from": s, "to": e, "days": days, "days_in_cycle": dim,
                    "cents": half_up_div(PLANS[h["plan"]]["fee"] * days, dim)})
    return out


def loyalty_eligible(line, cycle):
    return months_between(line["start_date"], cycle_bounds(cycle)[0]) >= 24


def loyalty_cents(line, cycle, fees):
    if not fees or not loyalty_eligible(line, cycle):
        return 0
    return half_up_div(sum(f["cents"] for f in fees) * 10, 100)


def addon_cents(line, cycle):
    return sum(ADDONS[a]["price"] * n for a, n in addon_counts(line, cycle).items())


def overage_charges(used, alw):
    """Out-of-bundle charges (BR-6) for used {data, minutes, sms} against allowances (None = unlimited)."""
    def over(key):
        return max(0, used[key] - alw[key]) if alw[key] is not None else 0
    od, om, os_ = over("data"), over("minutes"), over("sms")
    blocks = ceil_div(od, 100)
    return {"data": {"over": od, "units": blocks, "cents": blocks * RATE_DATA_BLOCK},
            "minutes": {"over": om, "units": om, "cents": om * RATE_VOICE},
            "sms": {"over": os_, "units": os_, "cents": os_ * RATE_SMS}}


def zone2_charges(s, alw):
    data = max(0, s["z2_data"] - alw["z2_data"])
    minutes = max(0, s["z2_minutes"] - alw["z2_minutes"])
    blocks = ceil_div(data, 100)
    return {"data": {"over": data, "units": blocks, "cents": blocks * RATE_Z2_BLOCK},
            "voice": {"over": minutes, "units": minutes, "cents": minutes * RATE_Z2_VOICE},
            "sms": {"over": s["z2_sms"], "units": s["z2_sms"], "cents": s["z2_sms"] * RATE_Z2_SMS}}


def _total(over, z2):
    return sum(v["cents"] for v in over.values()) + sum(v["cents"] for v in z2.values())


def _rec(r):
    return {"timestamp": r["timestamp"], "type": r["type"], "zone": r["zone"], "quantity": r["quantity"]}


def _item(code, label, cents, detail="", quantity=None, unit=None, rate=None, records=()):
    return {"code": code, "label": label, "detail": detail, "quantity": quantity, "unit": unit, "rate": rate,
            "amount": money(cents), "records": [_rec(r) for r in records[:RECORD_CAP]],
            "records_total": len(records), "_cents": cents}


# ------------------------------------------------------------------ bill
def _bill(book, line, cycle, as_of=None):
    msisdn = line["msisdn"]
    recs = book.records(msisdn, cycle)
    s = summarize(recs)
    alw = allowance_for(line, cycle, as_of)
    items = []
    fees = fee_lines(line, cycle)
    for f in fees:
        p = PLANS[f["plan"]]
        items.append(_item("plan_fee", f"{p['name']}, {f['from']} to {f['to']}", f["cents"],
                           f"{f['days']} of {f['days_in_cycle']} days at {money(p['fee'])} a month",
                           f["days"], "days"))
    for key, n in addon_counts(line, cycle).items():
        a = ADDONS[key]
        items.append(_item("addon", a["name"], a["price"] * n, "Add-on for this cycle", n, "add-ons", money(a["price"])))
    oc = overage_charges(s, alw)
    counted = [r for r in recs if r["zone"] != "zone2"]
    z2recs = [r for r in recs if r["zone"] == "zone2"]
    if oc["data"]["cents"]:
        items.append(_item("data_over", "Extra data", oc["data"]["cents"],
                           f"{oc['data']['over']} MB over {alw['data']} MB", oc["data"]["units"], "100 MB blocks",
                           money(RATE_DATA_BLOCK), [r for r in counted if r["type"] == "data"]))
    if oc["minutes"]["cents"]:
        items.append(_item("voice_over", "Extra voice", oc["minutes"]["cents"],
                           f"{oc['minutes']['over']} minutes over {alw['minutes']} minutes", oc["minutes"]["units"],
                           "minutes", money(RATE_VOICE), [r for r in counted if r["type"] == "voice"]))
    if oc["sms"]["cents"]:
        items.append(_item("sms_over", "Extra SMS", oc["sms"]["cents"],
                           f"{oc['sms']['over']} messages over {alw['sms']} messages", oc["sms"]["units"],
                           "messages", money(RATE_SMS), [r for r in counted if r["type"] == "sms"]))
    z2 = zone2_charges(s, alw)
    if z2["data"]["cents"]:
        extra = f", {alw['z2_data']} MB covered by World Pass" if alw["z2_data"] else ""
        items.append(_item("z2_data", "Zone 2 data", z2["data"]["cents"], f"{s['z2_data']} MB{extra}",
                           z2["data"]["units"], "100 MB blocks", money(RATE_Z2_BLOCK),
                           [r for r in z2recs if r["type"] == "data"]))
    if z2["voice"]["cents"]:
        extra = f", {alw['z2_minutes']} minutes covered by World Pass" if alw["z2_minutes"] else ""
        items.append(_item("z2_voice", "Zone 2 voice", z2["voice"]["cents"], f"{s['z2_minutes']} minutes{extra}",
                           z2["voice"]["units"], "minutes", money(RATE_Z2_VOICE),
                           [r for r in z2recs if r["type"] == "voice"]))
    if z2["sms"]["cents"]:
        items.append(_item("z2_sms", "Zone 2 SMS", z2["sms"]["cents"], f"{s['z2_sms']} messages",
                           z2["sms"]["units"], "messages", money(RATE_Z2_SMS),
                           [r for r in z2recs if r["type"] == "sms"]))
    disc = loyalty_cents(line, cycle, fees)
    if disc:
        items.append(_item("loyalty", "Loyalty discount", -disc, "10% of the plan fees (active 24 months or more)"))
    subtotal = sum(i["_cents"] for i in items)
    vat = vat_of(subtotal, book.vat)
    for i in items:
        del i["_cents"]
    bill = {"line": msisdn, "name": line["name"], "cycle": cycle, "lines": items,
            "subtotal": money(subtotal), "vat_rate": f"{book.vat:f}", "vat": money(vat), "total": money(subtotal + vat),
            "allowances": {"data_mb": alw["data"], "minutes": alw["minutes"], "sms": alw["sms"]},
            "usage": {"data_mb": s["data"], "minutes": s["minutes"], "sms": s["sms"], "zone2_data_mb": s["z2_data"],
                      "zone2_minutes": s["z2_minutes"], "zone2_sms": s["z2_sms"]},
            "fair_use_exceeded": alw["data"] is None and s["data"] > FAIR_USE_MB}
    return bill, (subtotal, vat, subtotal + vat)


def line_bill(book, line, cycle, as_of=None):
    return _bill(book, line, cycle, as_of)[0]


def account_bill(book, cycle, as_of=None):
    bills, sub, vat = [], 0, 0
    for line in book.account["lines"]:
        b, (s, v, _) = _bill(book, line, cycle, as_of)
        bills.append(b)
        sub += s
        vat += v
    return {"cycle": cycle, "lines": bills, "subtotal": money(sub), "vat": money(vat), "total": money(sub + vat)}


# ------------------------------------------------------------------ overview
def _forecast(book, line, cycle, as_of, s, alw, elapsed, dim, extra_addon=None):
    """Projected charges and the cents of the estimate for given allowances."""
    proj = {k: ceil_div(s[k] * dim, elapsed) for k in ("data", "minutes", "sms")}
    po = overage_charges(proj, alw)
    z2 = zone2_charges(s, alw)
    return proj, po, z2


def overview(book, line, as_of):
    cycle = cycle_of(as_of)
    start, end, dim = cycle_bounds(cycle)
    elapsed = int(as_of[8:10])
    recs = book.records(line["msisdn"], cycle)
    s = summarize(recs)
    alw = allowance_for(line, cycle, as_of)
    plan_id = plan_on(line, as_of)
    used = {k: s[k] for k in ("data", "minutes", "sms")}
    proj, po, z2 = _forecast(book, line, cycle, as_of, s, alw, elapsed, dim)
    fees = fee_lines(line, cycle)
    fee_total = sum(f["cents"] for f in fees)
    addons = addon_cents(line, cycle)
    disc = loyalty_cents(line, cycle, fees)
    po_total = sum(v["cents"] for v in po.values())
    z2_total = sum(v["cents"] for v in z2.values())
    subtotal = fee_total + addons + po_total + z2_total - disc
    vat = vat_of(subtotal, book.vat)

    pct = {k: (tenths(used[k], alw[k]) if alw[k] else None) for k in used}

    # suggestions (AC-7.2)
    base = po_total + z2_total
    counts = addon_counts(line, cycle)
    suggestions = []
    for key, a in ADDONS.items():
        if counts.get(key, 0) >= MAX_ADDON_PER_CYCLE:
            continue
        line2 = {**line, "addons": list(line.get("addons", [])) + [{"addon": key, "cycle": cycle}]}
        _, po2, z22 = _forecast(book, line2, cycle, as_of, s, allowance_for(line2, cycle, as_of), elapsed, dim)
        avoids = base - _total(po2, z22)
        if a["price"] < avoids:
            suggestions.append({"addon": key, "name": a["name"], "price": money(a["price"]), "avoids": money(avoids),
                                "text": f"Add {a['name']} for {money(a['price'])} to avoid about {money(avoids)} "
                                        f"in extra {a['noun']} charges"})

    # alerts (REQ-6)
    alerts = []
    usage_alerts = []
    for k in ("data", "minutes", "sms"):
        if not alw[k]:
            continue
        ratio = used[k] * 1000000 // alw[k]
        if used[k] >= alw[k]:
            usage_alerts.append((ratio, {"kind": "limit", "severity": "danger", "text": f"{LABELS[k]}: limit reached"}))
        elif used[k] * 100 >= alw[k] * 80:
            usage_alerts.append((ratio, {"kind": "usage", "severity": "warning",
                                         "text": f"{LABELS[k]}: {pct[k]}% used"}))
    alerts += [a for _, a in sorted(usage_alerts, key=lambda x: -x[0])]
    proj_alerts = []
    for k in ("data", "minutes", "sms"):
        o = po[k]
        if alw[k] is None or o["over"] <= 0:
            continue
        what = {"data": f"data by {gb(o['over'])} GB", "minutes": f"minutes by {o['over']} minutes",
                "sms": f"SMS by {o['over']} messages"}[k]
        proj_alerts.append((o["cents"], {"kind": "projection", "severity": "warning",
                                         "text": f"At this rate you will go over your {what}"}))
    alerts += [a for _, a in sorted(proj_alerts, key=lambda x: -x[0])]
    if any(r["zone"] == "zone2" for r in recs):
        alerts.append({"kind": "roaming", "severity": "info",
                       "text": "Roaming outside partner countries is charged separately"})
    fair = alw["data"] is None and s["data"] > FAIR_USE_MB
    if fair:
        alerts.append({"kind": "fair_use", "severity": "warning", "text": "Fair-use limit reached: speed is reduced"})

    daily = {}
    for r in recs:
        if r["type"] == "data" and r["zone"] != "zone2":
            daily[r["timestamp"][:10]] = daily.get(r["timestamp"][:10], 0) + r["quantity"]
    daily_data = [{"date": f"{cycle}-{d:02d}", "mb": daily.get(f"{cycle}-{d:02d}", 0)} for d in range(1, dim + 1)]

    p = PLANS[plan_id]
    prog = half_up_div(elapsed * 1000, dim)
    return {
        "line": {"msisdn": line["msisdn"], "name": line["name"], "plan": plan_id, "plan_name": p["name"]},
        "as_of": as_of,
        "cycle": {"id": cycle, "start": start, "end": end, "days_in_cycle": dim, "days_elapsed": elapsed,
                  "days_left": dim - elapsed, "progress_percent": f"{prog // 10}.{prog % 10}"},
        "allowances": {"data_mb": alw["data"], "data_gb": gb(alw["data"]) if alw["data"] is not None else None,
                       "minutes": alw["minutes"], "sms": alw["sms"]},
        "used": {"data_mb": used["data"], "data_gb": gb(used["data"]), "minutes": used["minutes"], "sms": used["sms"]},
        "percent": pct,
        "zone2": {"data_mb": s["z2_data"], "minutes": s["z2_minutes"], "sms": s["z2_sms"],
                  "allowance_data_mb": alw["z2_data"], "allowance_minutes": alw["z2_minutes"],
                  "charge": money(z2_total)},
        "forecast": {
            "projected_use": {"data_mb": proj["data"], "minutes": proj["minutes"], "sms": proj["sms"]},
            "projected_over": {"data_mb": po["data"]["over"], "data_gb": gb(po["data"]["over"]),
                               "minutes": po["minutes"]["over"], "sms": po["sms"]["over"]},
            "projected_charges": {"data": money(po["data"]["cents"]), "minutes": money(po["minutes"]["cents"]),
                                  "sms": money(po["sms"]["cents"]), "total": money(po_total)}},
        "estimate": {"plan_fees": money(fee_total), "addons": money(addons), "projected_overage": money(po_total),
                     "zone2": money(z2_total), "discount": money(disc), "subtotal": money(subtotal),
                     "vat": money(vat), "total": money(subtotal + vat)},
        "suggestions": suggestions,
        "alerts": alerts,
        "addons": [{"addon": a["addon"], "name": ADDONS[a["addon"]]["name"], "cycle": a["cycle"],
                    "price": money(ADDONS[a["addon"]]["price"])}
                   for a in line.get("addons", []) if a["cycle"] == cycle],
        "daily_data": daily_data,
        "fair_use_exceeded": fair,
    }


# ------------------------------------------------------------------ advisor
def advisor(book, line, as_of):
    current_cycle = cycle_of(as_of)
    cycles = [c for c in (add_months(current_cycle, -n) for n in (3, 2, 1))
              if cycle_bounds(c)[1] >= line["start_date"]]
    current = plan_on(line, as_of)
    rows = {}
    for pid, p in PLANS.items():
        costs = []
        for c in cycles:
            s = summarize(book.records(line["msisdn"], c))
            oc = overage_charges(s, {"data": p["data"], "minutes": p["minutes"], "sms": p["sms"]})
            costs.append(p["fee"] + sum(v["cents"] for v in oc.values()))
        rows[pid] = (costs, half_up_div(sum(costs), len(costs)) if costs else None)
    out = {"line": line["msisdn"], "as_of": as_of, "cycles": cycles, "current_plan": current,
           "plans": [{"plan": pid, "name": p["name"], "monthly_fee": money(p["fee"]),
                      "costs": [money(c) for c in rows[pid][0]],
                      "average": money(rows[pid][1]) if rows[pid][1] is not None else None}
                     for pid, p in PLANS.items()]}
    if not cycles:
        out.update({"recommended": None, "recommended_name": None, "saving": "0.00",
                    "message": "Not enough history for advice yet"})
        return out
    best = min(PLANS, key=lambda pid: (rows[pid][1], PLANS[pid]["fee"]))
    saving = rows[current][1] - rows[best][1]
    name = PLANS[best]["name"]
    if best == current:
        message = "You are on the best plan for your usage"
    elif saving > 0:
        message = f"Switch to {name} and save {money(saving)} a month"
    else:
        message = f"{name} costs the same as your current plan"
    out.update({"recommended": best, "recommended_name": name, "saving": money(saving), "message": message})
    return out


# ------------------------------------------------------------------ usage list
def usage_list(book, line, cycle, as_of):
    msisdn = line["msisdn"]
    recs = sorted(book.records(msisdn, cycle), key=lambda r: r["timestamp"])
    alw = allowance_for(line, cycle, as_of)
    run = {"data": 0, "minutes": 0, "sms": 0, "z2_data": 0, "z2_minutes": 0, "z2_sms": 0}
    out = []
    for r in recs:
        z2 = r["zone"] == "zone2"
        t = r["type"]
        q = ceil_div(r["quantity"], 60) if t == "voice" else r["quantity"]
        key = ("z2_" if z2 else "") + {"data": "data", "voice": "minutes", "sms": "sms"}[t]
        limit = alw.get(key) if not z2 else alw.get(key, 0)
        before = run[key]
        run[key] += q
        part = 0 if limit is None else max(0, run[key] - max(before, limit))
        if part:
            if t == "data":
                cents = half_up_div(part * (RATE_Z2_BLOCK if z2 else RATE_DATA_BLOCK), 100)
            elif t == "voice":
                cents = part * (RATE_Z2_VOICE if z2 else RATE_VOICE)
            else:
                cents = part * (RATE_Z2_SMS if z2 else RATE_SMS)
        else:
            cents = 0
        out.append({**_rec(r), "counted": not z2, "charge": money(cents) if cents else None})
    cycles = sorted(set(book.cycles_of(msisdn)) | {cycle_of(as_of)})
    return {"cycle": cycle, "cycles": cycles, "records": out,
            "note": "Charges per record are indicative; the bill is authoritative."}


# ------------------------------------------------------------------ operations that return a changed account
def _replace_line(account, line, new_line):
    return {**account, "lines": [new_line if ln is line else ln for ln in account["lines"]]}


def add_addon(book, line, addon, cycle):
    count = addon_counts(line, cycle).get(addon, 0)
    if count >= MAX_ADDON_PER_CYCLE:
        raise err("addon", f"{ADDONS[addon]['name']} can be bought at most {MAX_ADDON_PER_CYCLE} times per cycle and line")
    new_line = {**line, "addons": list(line.get("addons", [])) + [{"addon": addon, "cycle": cycle}]}
    return _replace_line(book.account, line, new_line)


def remove_addon(book, line, addon, cycle, as_of):
    if cycle != cycle_of(as_of):
        raise err("cycle", "An add-on can only be removed in the current cycle")
    addons = list(line.get("addons", []))
    for i in range(len(addons) - 1, -1, -1):
        if addons[i]["addon"] == addon and addons[i]["cycle"] == cycle:
            del addons[i]
            return _replace_line(book.account, line, {**line, "addons": addons})
    raise err("addon", f"{ADDONS[addon]['name']} was not bought for this cycle")


def plan_change(book, line, plan, effective, as_of):
    today = as_of
    first_next = add_months(cycle_of(as_of), 1) + "-01"
    if effective not in (today, first_next):
        raise err("effective_date", f"Effective date must be today ({today}) or the first day of the next cycle ({first_next})")
    before = plan_on(line, effective)
    if before == plan:
        raise err("plan", f"The line is already on {PLANS[plan]['name']}")
    hist = [h for h in line["plan_history"] if h["from"] != effective] + [{"plan": plan, "from": effective}]
    new_line = {**line, "plan_history": sorted(hist, key=lambda h: h["from"])}
    cycle = cycle_of(effective)
    fl = fee_lines(new_line, cycle)
    old_lines = [f for f in fl if f["to"] < effective]
    new_lines = [f for f in fl if f["from"] >= effective]
    p = PLANS[plan]
    return {"line": line["msisdn"], "plan": plan, "effective_date": effective, "cycle": cycle,
            "old": {"plan": before, "name": PLANS[before]["name"], "days": sum(f["days"] for f in old_lines),
                    "fee_prorated": money(sum(f["cents"] for f in old_lines))},
            "new": {"plan": plan, "name": p["name"], "days": sum(f["days"] for f in new_lines),
                    "fee_prorated": money(sum(f["cents"] for f in new_lines)),
                    "allowances": {"data_mb": p["data"], "minutes": p["minutes"], "sms": p["sms"]}},
            "fee_lines": [{"plan": f["plan"], "name": PLANS[f["plan"]]["name"], "from": f["from"], "to": f["to"],
                           "days": f["days"], "days_in_cycle": f["days_in_cycle"], "amount": money(f["cents"])}
                          for f in fl],
            "account": _replace_line(book.account, line, new_line)}
