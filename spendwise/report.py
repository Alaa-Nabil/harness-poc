"""The dashboard report for one month (REQ-3, REQ-4, REQ-5, REQ-6, REQ-9). All sums are integer cents."""
from collections import defaultdict
from fractions import Fraction

from .money import fmt_cents, pct, round_div
from .months import add_months, month_range
from .recurring import generate_month
from .validate import normalize_dataset, tx_out

GOAL_ALERT_MONTHS = 120


def month_transactions(data: dict, month: str, by_month=None) -> list:
    """Actual transactions of the month plus the generated recurring ones (BR-2)."""
    if by_month is None:
        by_month = group_by_month(data["transactions"])
    return by_month.get(month, []) + generate_month(data["rules"], month)


def group_by_month(transactions: list) -> dict:
    out = defaultdict(list)
    for t in transactions:
        out[t["date"][:7]].append(t)
    return out


def totals(txs: list):
    income = sum(t["cents"] for t in txs if t["type"] == "income")
    expenses = sum(t["cents"] for t in txs if t["type"] == "expense")
    return income, expenses


def change(cur: int, prev: int) -> str:
    """BR-7 (A4, A5)."""
    if prev == 0:
        return "0.0" if cur == 0 else "new"
    return pct(cur - prev, abs(prev), 1)


def savings_rate(net: int, income: int, decimals: int):
    return None if income == 0 else pct(net, income, decimals)


def effective_budgets(budgets: dict, month: str):
    """AC-3.1: the month's own budgets, else the latest earlier month's."""
    if month in budgets:
        return month, budgets[month]
    earlier = [m for m in budgets if m < month]
    if earlier:
        src = max(earlier)
        return src, budgets[src]
    return None, {}


def budget_line(category: str, limit: int, spent: int) -> dict:
    """BR-5, BR-6 (A6, A7)."""
    percent = None if limit == 0 else pct(spent, limit, 1)
    if spent > limit:
        status = "over"
    elif limit and round_div(spent * 1000, limit) >= 800:
        status = "near"
    else:
        status = "under"
    return {"category": category, "limit": fmt_cents(limit), "spent": fmt_cents(spent),
            "remaining": fmt_cents(limit - spent), "percent": percent, "status": status}


def goal_view(goal: dict, month: str) -> dict:
    """BR-8."""
    target, saved, monthly = goal["target"], goal["saved"], goal["monthly"]
    out = {"id": goal["id"], "name": goal["name"], "target": fmt_cents(target), "saved": fmt_cents(saved),
           "monthly": fmt_cents(monthly), "progress": pct(min(saved, target), target, 1),
           "months_remaining": None, "projected_month": None, "status": "in progress"}
    if saved >= target:
        out["status"], out["months_remaining"] = "Reached", 0
    elif monthly == 0:
        out["status"] = "no projection"
    else:
        months = -(-(target - saved) // monthly)
        out["months_remaining"], out["projected_month"] = months, add_months(month, months)
    return out


def build_alerts(lines: list, spent_cents: dict, limits: dict, goals: list) -> list:
    over, near = [], []
    for ln in lines:
        c = ln["category"]
        if ln["status"] == "over":
            ratio = Fraction(spent_cents[c], limits[c]) if limits[c] else Fraction(10 ** 12)
            over.append((-ratio, c, f"{c} is over budget by {fmt_cents(spent_cents[c] - limits[c])}"))
        elif ln["status"] == "near":
            near.append((-Fraction(spent_cents[c], limits[c]), c, f"{c} is at {ln['percent']}% of its budget"))
    alerts = [m for _, _, m in sorted(over)] + [m for _, _, m in sorted(near)]
    alerts += [f"Goal {g['name']} will not be reached at the current contribution" for g in goals
               if g["months_remaining"] and g["months_remaining"] > GOAL_ALERT_MONTHS]
    return alerts


def build_report(data: dict) -> dict:
    d = normalize_dataset(data)
    month = d["month"]
    by_month = group_by_month(d["transactions"])
    txs = month_transactions(d, month, by_month)
    income, expenses = totals(txs)
    net = income - expenses
    prev_month = add_months(month, -1)
    p_income, p_expenses = totals(month_transactions(d, prev_month, by_month))
    p_net = p_income - p_expenses

    spent = defaultdict(int)
    for t in txs:
        if t["type"] == "expense":
            spent[t["category"]] += t["cents"]
    spending = [{"category": c, "amount": fmt_cents(v), "percent": pct(v, expenses, 1)}
                for c, v in sorted(spent.items(), key=lambda kv: (-kv[1], kv[0]))]

    series = []
    for m in month_range(month, 6):
        i, e = totals(month_transactions(d, m, by_month))
        series.append({"month": m, "income": fmt_cents(i), "expenses": fmt_cents(e)})

    source, limits = effective_budgets(d["budgets"], month)
    lines = [budget_line(c, limit, spent.get(c, 0)) for c, limit in limits.items()]
    goals = [goal_view(g, month) for g in d["goals"]]
    spent_cents = {c: spent.get(c, 0) for c in limits}

    return {
        "month": month,
        "kpis": {
            "income": fmt_cents(income), "expenses": fmt_cents(expenses), "net": fmt_cents(net),
            "savings_rate": savings_rate(net, income, 1), "savings_rate_2dp": savings_rate(net, income, 2),
            "changes": {"income": change(income, p_income), "expenses": change(expenses, p_expenses),
                        "net": change(net, p_net)},
            "previous": {"month": prev_month, "income": fmt_cents(p_income), "expenses": fmt_cents(p_expenses),
                         "net": fmt_cents(p_net), "savings_rate": savings_rate(p_net, p_income, 1)},
        },
        "spending": spending,
        "series": series,
        "budgets": {"source_month": source, "lines": lines,
                    "limits": {c: fmt_cents(v) for c, v in limits.items()},
                    "total_budget": fmt_cents(sum(limits.values())),
                    "total_spent": fmt_cents(sum(spent_cents.values()))},
        "alerts": build_alerts(lines, spent_cents, limits, goals),
        "goals": goals,
        "recurring_transactions": [tx_out(t) for t in generate_month(d["rules"], month)],
    }
