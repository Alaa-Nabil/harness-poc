"""SplitFair core logic: pure functions, integer cents only (BR-1), no I/O."""
import re

MAX_CENTS = 100_000_000          # 1,000,000.00
MAX_EXPENSES = 500
MIN_PEOPLE, MAX_PEOPLE = 2, 20
MAX_NAME, MAX_DESC = 30, 60

_MONEY = re.compile(r"^(\d+)(?:\.(\d{1,2}))?$")


class ValidationFailed(Exception):
    def __init__(self, errors):
        super().__init__("invalid input")
        self.errors = errors


# ------------------------------------------------------------------ money
def parse_cents(text, label="Amount"):
    """'12.5' -> 1250. Raises ValueError with a plain-words message."""
    if not isinstance(text, str):
        raise ValueError(f"{label} must be given as text like 12.50")
    s = text.strip()
    m = _MONEY.match(s)
    if not m:
        if re.match(r"^\d+\.\d{3,}$", s):
            raise ValueError(f"{label} can have at most 2 decimal places")
        raise ValueError(f"{label} must be a number like 12.50")
    return int(m.group(1)) * 100 + int((m.group(2) or "").ljust(2, "0"))


def format_cents(cents):
    sign = "-" if cents < 0 else ""
    whole, frac = divmod(abs(cents), 100)
    return f"{sign}{whole}.{frac:02d}"


# ------------------------------------------------------------------ splits
def split_equal(cents, n):
    q, r = divmod(cents, n)
    return [q + (1 if i < r else 0) for i in range(n)]


def split_weighted(cents, weights):
    total = sum(weights)
    base = [cents * w // total for w in weights]
    rem = [cents * w % total for w in weights]
    left = cents - sum(base)
    order = sorted(range(len(weights)), key=lambda i: (-rem[i], i))
    for i in order[:left]:
        base[i] += 1
    return base


def compute_balances(n, paid, share):
    return [paid[i] - share[i] for i in range(n)]


def settle_payments(balances):
    """Greedy BR-5. balances: list of cents by group index. Returns [(debtor, creditor, cents)]."""
    debt = {i: -b for i, b in enumerate(balances) if b < 0}
    credit = {i: b for i, b in enumerate(balances) if b > 0}
    out = []
    while debt and credit:
        d = min(debt, key=lambda i: (-debt[i], i))
        c = min(credit, key=lambda i: (-credit[i], i))
        x = min(debt[d], credit[c])
        out.append((d, c, x))
        debt[d] -= x
        credit[c] -= x
        if debt[d] == 0:
            del debt[d]
        if credit[c] == 0:
            del credit[c]
    return out


# ------------------------------------------------------------------ validation
def _is_int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def validate(data):
    """Return (parsed, errors). parsed = {'group': [...], 'expenses': [...]} when errors is empty."""
    errors = []

    def err(path, message):
        errors.append({"path": path, "message": message})

    if not isinstance(data, dict):
        err("", "Request body must be a JSON object")
        return None, errors

    # group
    raw_group = data.get("group")
    group, index = [], {}
    if not isinstance(raw_group, list):
        err("group", "group must be a list of names")
    else:
        if not MIN_PEOPLE <= len(raw_group) <= MAX_PEOPLE:
            err("group", f"A group needs between {MIN_PEOPLE} and {MAX_PEOPLE} people")
        for i, raw in enumerate(raw_group):
            path = f"group[{i}]"
            if not isinstance(raw, str):
                err(path, "Name must be text")
                continue
            name = raw.strip()
            if not name:
                err(path, "Name must not be empty")
            elif len(name) > MAX_NAME:
                err(path, f"Name must be at most {MAX_NAME} characters")
            elif name.lower() in index:
                err(path, f'Name "{name}" is already used (names are not case sensitive)')
            else:
                index[name.lower()] = len(group)
                group.append(name)

    def person(value, path, what=None):
        """Index of a group member or None (error recorded)."""
        if isinstance(value, str) and value.strip().lower() in index:
            return index[value.strip().lower()]
        shown = value.strip() if isinstance(value, str) else str(value)
        err(path, what.format(shown) if what else f'"{shown}" is not in the group')
        return None

    # expenses
    raw_exp = data.get("expenses")
    expenses = []
    if not isinstance(raw_exp, list):
        err("expenses", "expenses must be a list")
        raw_exp = []
    elif len(raw_exp) > MAX_EXPENSES:
        err("expenses", f"At most {MAX_EXPENSES} expenses")
        raw_exp = []
    for i, e in enumerate(raw_exp):
        p = f"expenses[{i}]"
        if not isinstance(e, dict):
            err(p, "Expense must be an object")
            continue
        desc = e.get("description")
        desc = desc.strip() if isinstance(desc, str) else ""
        if not 1 <= len(desc) <= MAX_DESC:
            err(p + ".description", f"Description must be 1 to {MAX_DESC} characters")
        cents = None
        try:
            cents = parse_cents(e.get("amount"))
            if cents <= 0:
                err(p + ".amount", "Amount must be greater than 0")
                cents = None
            elif cents > MAX_CENTS:
                err(p + ".amount", "Amount must be at most 1,000,000.00")
                cents = None
        except ValueError as ex:
            err(p + ".amount", str(ex))
        payer = person(e.get("payer"), p + ".payer", 'Payer "{}" is not in the group')
        split = e.get("split")
        shares = None  # list of (group index, cents)
        sp = p + ".split"
        if not isinstance(split, dict) or split.get("type") not in ("equal", "weights", "exact"):
            err(sp + ".type", "Split type must be equal, weights or exact")
        elif split["type"] == "equal":
            parts = split.get("participants")
            if not isinstance(parts, list) or not parts:
                err(sp + ".participants", "Choose at least one participant")
            else:
                idx, ok = [], True
                for j, name in enumerate(parts):
                    k = person(name, f"{sp}.participants[{j}]")
                    if k is None:
                        ok = False
                    elif k in idx:
                        err(f"{sp}.participants[{j}]", f'"{group[k]}" is listed twice')
                        ok = False
                    else:
                        idx.append(k)
                if ok and cents is not None:
                    shares = list(zip(idx, split_equal(cents, len(idx))))
        elif split["type"] == "weights":
            w = split.get("weights")
            if not isinstance(w, dict) or not w:
                err(sp + ".weights", "Choose at least one participant")
            else:
                idx, wts, ok = [], [], True
                for name, weight in w.items():
                    k = person(name, f"{sp}.weights.{name}")
                    if k is not None and k in idx:
                        err(f"{sp}.weights.{name}", f'"{group[k]}" is listed twice')
                        ok = False
                    elif k is None:
                        ok = False
                    elif not _is_int(weight) or not 1 <= weight <= 100:
                        err(f"{sp}.weights.{name}", "Weight must be a whole number from 1 to 100")
                        ok = False
                    else:
                        idx.append(k)
                        wts.append(weight)
                if ok and cents is not None:
                    shares = list(zip(idx, split_weighted(cents, wts)))
        else:
            sh = split.get("shares")
            if not isinstance(sh, dict) or not sh:
                err(sp + ".shares", "Choose at least one participant")
            else:
                idx, vals, ok = [], [], True
                for name, text in sh.items():
                    k = person(name, f"{sp}.shares.{name}")
                    if k is not None and k in idx:
                        err(f"{sp}.shares.{name}", f'"{group[k]}" is listed twice')
                        ok = False
                        continue
                    try:
                        v = parse_cents(text, "Share")
                    except ValueError as ex:
                        err(f"{sp}.shares.{name}", str(ex))
                        ok = False
                        continue
                    if k is None:
                        ok = False
                    else:
                        idx.append(k)
                        vals.append(v)
                if ok and cents is not None:
                    diff = cents - sum(vals)
                    if diff != 0:
                        err(sp + ".shares", f"Shares add up to {format_cents(sum(vals))} but the amount is "
                            f"{format_cents(cents)} (difference {format_cents(diff)})")
                    else:
                        shares = list(zip(idx, vals))
        if payer is not None and shares is not None and desc and 1 <= len(desc) <= MAX_DESC:
            expenses.append({"description": desc, "cents": cents, "payer": payer, "shares": shares})

    if errors:
        return None, errors
    return {"group": group, "expenses": expenses}, []


# ------------------------------------------------------------------ main entry
def settle(data):
    parsed, errors = validate(data)
    if errors:
        raise ValidationFailed(errors)
    group, expenses = parsed["group"], parsed["expenses"]
    n = len(group)
    paid, share = [0] * n, [0] * n
    out_exp = []
    for k, e in enumerate(expenses):
        paid[e["payer"]] += e["cents"]
        for i, c in e["shares"]:
            share[i] += c
        out_exp.append({"index": k + 1, "description": e["description"],
                        "shares": {group[i]: format_cents(c) for i, c in e["shares"]}})
    bal = compute_balances(n, paid, share)
    assert sum(bal) == 0
    pays = settle_payments(bal)
    if pays:
        message = "1 payment settles the group" if len(pays) == 1 else f"{len(pays)} payments settle the group"
    else:
        message = "Everyone is settled"
    return {
        "message": message,
        "people": list(group),
        "expenses": out_exp,
        "balances": [{"name": group[i], "paid": format_cents(paid[i]), "share": format_cents(share[i]),
                      "balance": format_cents(bal[i])} for i in range(n)],
        "payments": [{"from": group[d], "to": group[c], "amount": format_cents(x)} for d, c, x in pays],
    }
