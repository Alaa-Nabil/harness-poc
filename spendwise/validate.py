"""Validation and normalisation of transactions, rules, budgets, goals and whole datasets (AC-1.1, AC-1.2, AC-2.1, AC-3.1, AC-5.1).

Every checker returns a list of {"path", "message"}; normalised objects carry money as integer cents.
"""
import copy

from .errors import ValidationError
from .money import fmt_cents, parse_cents
from .months import parse_date, valid_month

BUILTIN_CATEGORIES = {
    "expense": ["Housing", "Food", "Transport", "Utilities", "Health", "Entertainment", "Shopping", "Other"],
    "income": ["Salary", "Freelance", "Other income"],
}
TYPES = ("income", "expense")
MAX_AMOUNT = 100_000_000          # 1,000,000.00
MAX_BIG = 100_000_000_000         # 1,000,000,000.00 for limits and goals
MAX_ERRORS = 50


def default_categories() -> dict:
    return copy.deepcopy(BUILTIN_CATEGORIES)


def cat_map(categories) -> dict:
    """{'expense': [...], 'income': [...]} -> {name: type}. A ready {name: type} map is returned as it is."""
    if categories is None:
        categories = BUILTIN_CATEGORIES
    if "expense" in categories and isinstance(categories.get("expense"), list):
        out = {}
        for typ in TYPES:
            for name in categories.get(typ, []):
                out[name] = typ
        return out
    return categories


def _path(path, field):
    return f"{path}.{field}" if path else field


def _err(path, field, message):
    return {"path": _path(path, field), "message": message}


def _limit_text(maximum):
    return f"{maximum // 100:,}.{maximum % 100:02d}"


def check_money(value, field, errors, path, positive, maximum, label=None):
    """Parse money; append an error and return None when invalid."""
    label = label or field
    try:
        cents = parse_cents(value)
    except ValueError as e:
        msg = "must be a number" if str(e) == "number" else "must have at most 2 decimals"
        errors.append(_err(path, field, f"{label} {msg}"))
        return None
    if positive and cents <= 0:
        errors.append(_err(path, field, f"{label} must be greater than 0"))
    elif not positive and cents < 0:
        errors.append(_err(path, field, f"{label} must be 0.00 or more"))
    elif cents > maximum:
        errors.append(_err(path, field, f"{label} must be at most {_limit_text(maximum)}"))
    else:
        return cents
    return None


def _text(value, lo, hi):
    if not isinstance(value, str):
        return None
    value = value.strip()
    return value if lo <= len(value) <= hi else None


def _check_category(cat, ttype, cmap, errors, path):
    if not isinstance(cat, str) or not cat:
        errors.append(_err(path, "category", "category is required"))
    elif cat not in cmap:
        errors.append(_err(path, "category", f"category {cat} does not exist"))
    elif ttype in TYPES and cmap[cat] != ttype:
        if ttype == "income":
            errors.append(_err(path, "category", f"{cat} is an expense category and cannot be used for income"))
        else:
            errors.append(_err(path, "category", f"{cat} is an income category and cannot be used for an expense"))


def _check_common(obj, cmap, path, errors):
    """description, type, category, amount: shared by transactions and rules. Returns the normalised parts."""
    desc = _text(obj.get("description"), 1, 80)
    if desc is None:
        errors.append(_err(path, "description", "description must have 1 to 80 characters"))
    ttype = obj.get("type")
    if ttype not in TYPES:
        errors.append(_err(path, "type", "type must be income or expense"))
    _check_category(obj.get("category"), ttype, cmap, errors, path)
    cents = check_money(obj.get("amount"), "amount", errors, path, True, MAX_AMOUNT)
    return desc, ttype, cents


def check_transaction(tx, cmap, path=""):
    """-> (normalised dict | None, errors)."""
    if not isinstance(tx, dict):
        return None, [{"path": path or "transaction", "message": "must be an object"}]
    errors = []
    date = None
    try:
        date = parse_date(tx.get("date"))
    except ValueError as e:
        errors.append(_err(path, "date", str(e)))
    desc, ttype, cents = _check_common(tx, cmap, path, errors)
    note = tx.get("note")
    if note is None:
        note = ""
    if not isinstance(note, str) or len(note) > 200:
        errors.append(_err(path, "note", "note must have at most 200 characters"))
    if errors:
        return None, errors
    return {"id": str(tx["id"]) if tx.get("id") is not None else None, "date": date, "description": desc,
            "category": tx["category"], "cents": cents, "type": ttype, "note": note}, []


def validate_transaction(tx, categories=None, path=""):
    return check_transaction(tx, cat_map(categories), path)[1]


def check_rule(rule, cmap, path=""):
    if not isinstance(rule, dict):
        return None, [{"path": path or "rule", "message": "must be an object"}]
    errors = []
    desc, ttype, cents = _check_common(rule, cmap, path, errors)
    day = rule.get("day")
    if isinstance(day, str) and day.strip().isdigit():
        day = int(day)
    if isinstance(day, bool) or not isinstance(day, int) or not 1 <= day <= 31:
        errors.append(_err(path, "day", "day must be between 1 and 31"))
    start, end = rule.get("start"), rule.get("end")
    if not valid_month(start):
        errors.append(_err(path, "start", "start must be a month written YYYY-MM"))
    if end in (None, ""):
        end = None
    elif not valid_month(end):
        errors.append(_err(path, "end", "end must be a month written YYYY-MM"))
    elif valid_month(start) and end < start:
        errors.append(_err(path, "end", "end must not be before start"))
    if errors:
        return None, errors
    return {"id": str(rule["id"]) if rule.get("id") is not None else None, "description": desc,
            "category": rule["category"], "cents": cents, "type": ttype, "day": day, "start": start, "end": end}, []


def check_goal(goal, path=""):
    if not isinstance(goal, dict):
        return None, [{"path": path or "goal", "message": "must be an object"}]
    errors = []
    name = _text(goal.get("name"), 1, 40)
    if name is None:
        errors.append(_err(path, "name", "name must have 1 to 40 characters"))
    target = check_money(goal.get("target"), "target", errors, path, True, MAX_BIG)
    saved = check_money(goal.get("saved", "0"), "saved", errors, path, False, MAX_BIG)
    monthly = check_money(goal.get("monthly", "0"), "monthly", errors, path, False, MAX_BIG)
    if errors:
        return None, errors
    return {"id": str(goal["id"]) if goal.get("id") is not None else None, "name": name,
            "target": target, "saved": saved, "monthly": monthly}, []


def check_budget_entry(category, limit, cmap, path):
    """-> (cents | None, errors) for one budget line. `path` is the path of the line."""
    errors = []
    if not isinstance(category, str) or category not in cmap:
        errors.append({"path": path, "message": f"category {category} does not exist"})
    elif cmap[category] != "expense":
        errors.append({"path": path, "message": f"{category} is not an expense category"})
    money_errors = []
    cents = check_money(limit, "limit", money_errors, "", False, MAX_BIG)
    for e in money_errors:
        e["path"] = path
    errors += money_errors
    return (cents if not errors else None), errors


def check_budgets(raw, cmap, path="budgets"):
    if not isinstance(raw, dict):
        return {}, [{"path": path, "message": "budgets must be an object"}]
    out, errors = {}, []
    for month, lines in raw.items():
        mpath = f"{path}.{month}"
        if not valid_month(month):
            errors.append({"path": mpath, "message": "month must be written YYYY-MM"})
            continue
        if not isinstance(lines, dict):
            errors.append({"path": mpath, "message": "budgets of a month must be an object"})
            continue
        out[month] = {}
        for cat, limit in lines.items():
            cents, errs = check_budget_entry(cat, limit, cmap, f"{mpath}.{cat}")
            errors.extend(errs)
            if cents is not None:
                out[month][cat] = cents
    return out, errors


def _check_categories(raw):
    if raw is None:
        return default_categories(), []
    errors = []
    if not isinstance(raw, dict):
        return default_categories(), [{"path": "categories", "message": "categories must be an object"}]
    out = {}
    for typ in TYPES:
        names = raw.get(typ, [])
        if not isinstance(names, list) or not all(isinstance(n, str) and n for n in names):
            errors.append({"path": f"categories.{typ}", "message": f"categories.{typ} must be a list of names"})
            names = []
        out[typ] = names
    return out, errors


def _check_list(raw, key, checker, errors, *args):
    items = raw.get(key, [])
    if not isinstance(items, list):
        errors.append({"path": key, "message": f"{key} must be a list"})
        return []
    out = []
    for i, item in enumerate(items):
        norm, errs = checker(item, *args, f"{key}.{i}")
        errors.extend(errs)
        if norm is not None:
            if norm.get("id") is None:
                norm["id"] = f"{key[0]}{i}"
            out.append(norm)
        if len(errors) >= MAX_ERRORS:
            break
    return out


def normalize_dataset(data, need_month=True) -> dict:
    """Validate a whole {month, transactions, recurring, budgets, goals, categories} request body."""
    if not isinstance(data, dict):
        raise ValidationError.one("body", "body must be a JSON object")
    errors = []
    categories, errs = _check_categories(data.get("categories"))
    errors += errs
    cmap = cat_map(categories)
    month = data.get("month")
    if month is None:
        if need_month:
            errors.append({"path": "month", "message": "month is required"})
    elif not valid_month(month):
        errors.append({"path": "month", "message": "month must be written YYYY-MM"})
    txs = _check_list(data, "transactions", check_transaction, errors, cmap)
    rules = _check_list(data, "recurring", check_rule, errors, cmap)
    goals = _check_list(data, "goals", lambda g, path: check_goal(g, path), errors)
    budgets, errs = check_budgets(data.get("budgets", {}), cmap)
    errors += errs
    if errors:
        raise ValidationError(errors[:MAX_ERRORS])
    return {"month": month, "transactions": txs, "rules": rules, "budgets": budgets, "goals": goals,
            "categories": categories, "cmap": cmap}


def tx_out(t) -> dict:
    """Normalised transaction -> API form (money as text)."""
    out = {"id": t["id"], "date": t["date"], "description": t["description"], "category": t["category"],
           "amount": fmt_cents(t["cents"]), "type": t["type"], "note": t.get("note", "")}
    if t.get("recurring"):
        out["recurring"] = True
        out["rule_id"] = t["rule_id"]
    return out
