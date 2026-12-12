"""Transaction list of one month: search, filters, sort, paging, totals (section 4.3, BR-9)."""
from .errors import ValidationError
from .money import fmt_cents, parse_cents
from .report import month_transactions
from .validate import normalize_dataset, tx_out

PAGE_SIZE = 20
SORT_KEYS = {
    "date": lambda t: t["date"],
    "description": lambda t: t["description"].lower(),
    "category": lambda t: t["category"].lower(),
    "amount": lambda t: t["cents"],
    "type": lambda t: t["type"],
}


def _money_filter(query, key, errors):
    raw = query.get(key)
    if raw in (None, ""):
        return None
    try:
        return parse_cents(raw)
    except ValueError:
        errors.append({"path": f"query.{key}", "message": f"{key} must be a number with at most 2 decimals"})
        return None


def list_transactions(data: dict, query: dict) -> dict:
    d = normalize_dataset(data)
    query = query if isinstance(query, dict) else {}
    errors = []
    lo, hi = _money_filter(query, "min", errors), _money_filter(query, "max", errors)
    sort = query.get("sort") or "date"
    if sort not in SORT_KEYS:
        errors.append({"path": "query.sort", "message": "sort must be one of " + ", ".join(SORT_KEYS)})
    direction = query.get("dir") or ("desc" if sort == "date" else "asc")
    if direction not in ("asc", "desc"):
        errors.append({"path": "query.dir", "message": "dir must be asc or desc"})
    typ = query.get("type") or ""
    if typ not in ("", "income", "expense"):
        errors.append({"path": "query.type", "message": "type must be income or expense"})
    try:
        page = int(query.get("page") or 1)
    except (TypeError, ValueError):
        errors.append({"path": "query.page", "message": "page must be a whole number"})
        page = 1
    if errors:
        raise ValidationError(errors)

    search = str(query.get("search") or "").strip().lower()
    category = query.get("category") or ""
    rows = []
    for t in month_transactions(d, d["month"]):
        if typ and t["type"] != typ:
            continue
        if category and t["category"] != category:
            continue
        if lo is not None and t["cents"] < lo:
            continue
        if hi is not None and t["cents"] > hi:
            continue
        if search and search not in t["description"].lower() and search not in t["note"].lower():
            continue
        rows.append(t)

    income = sum(t["cents"] for t in rows if t["type"] == "income")
    expenses = sum(t["cents"] for t in rows if t["type"] == "expense")

    # BR-9: equal values keep a fixed order: date newest first, description, amount, id.
    rows.sort(key=lambda t: t["id"])
    rows.sort(key=lambda t: t["cents"])
    rows.sort(key=lambda t: t["description"].lower())
    rows.sort(key=lambda t: t["date"], reverse=True)
    rows.sort(key=SORT_KEYS[sort], reverse=(direction == "desc"))

    total = len(rows)
    pages = max(1, -(-total // PAGE_SIZE))
    page = min(max(page, 1), pages)
    start = (page - 1) * PAGE_SIZE
    shown = rows[start:start + PAGE_SIZE]
    first, last = (start + 1, start + len(shown)) if shown else (0, 0)
    label = f"Showing {first}–{last} of {total}" if shown else "Showing 0 of 0"
    return {"rows": [tx_out(t) for t in shown], "total": total, "page": page, "pages": pages,
            "from": first, "to": last, "label": label,
            "totals": {"income": fmt_cents(income), "expenses": fmt_cents(expenses),
                       "net": fmt_cents(income - expenses)}}
