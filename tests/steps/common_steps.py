"""Domain-level steps: world set-up, validation, report assertions."""
import copy
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from gherkin_lite import step  # noqa: E402
from spendwise import validate as V  # noqa: E402
from spendwise.recurring import edit_rule, generate  # noqa: E402
from spendwise.report import build_report  # noqa: E402
from spendwise.sample import sample_dataset  # noqa: E402


def new_data():
    return {"month": "2026-11", "transactions": [], "recurring": [], "budgets": {}, "goals": []}


def data(ctx):
    if not hasattr(ctx, "data"):
        ctx.data = new_data()
    return ctx.data


def cats(ctx):
    return getattr(ctx, "categories", None) or V.default_categories()


def add_tx(ctx, date, description, category, amount, typ, note=""):
    d = data(ctx)
    d["transactions"].append({"id": f"x{len(d['transactions']) + 1}", "date": date, "description": description,
                              "category": category, "amount": amount, "type": typ, "note": note})


def dash(value):
    return "—" if value is None else str(value)


# ---------------------------------------------------------------- set-up
@step("an empty app")
def _(ctx):
    ctx.data = new_data()


@step("the sample data")
def _(ctx):
    ctx.data = sample_dataset()


@step('an expense of {amount:q} on {date:q} in {category:q}')
def _(ctx, amount, date, category):
    add_tx(ctx, date, "Item", category, amount, "expense")


@step('an income of {amount:q} on {date:q} in {category:q}')
def _(ctx, amount, date, category):
    add_tx(ctx, date, "Item", category, amount, "income")


@step('{n:d} expenses of {amount:q} in {category:q} in {month:q}')
def _(ctx, n, amount, category, month):
    for i in range(n):
        add_tx(ctx, f"{month}-{1 + i % 28:02d}", f"Item {i}", category, amount, "expense")


@step('{n:d} expenses in {category:q} in {month:q}')
def _(ctx, n, category, month):
    for i in range(n):
        add_tx(ctx, f"{month}-{1 + i % 28:02d}", f"Item {i:02d}", category, f"{1 + i}.00", "expense")


@step("the transactions:")
def _(ctx):
    for r in ctx.table:
        add_tx(ctx, r["date"], r["description"], r["category"], r["amount"], r["type"], r.get("note", ""))


@step('the October expenses are {previous:q} and the November expenses are {current:q}')
def _(ctx, previous, current):
    if previous != "0.00":
        add_tx(ctx, "2026-10-10", "Item", "Food", previous, "expense")
    if current != "0.00":
        add_tx(ctx, "2026-11-10", "Item", "Food", current, "expense")


@step('a budget of {limit:q} for {category:q} in {month:q}')
def _(ctx, limit, category, month):
    data(ctx)["budgets"].setdefault(month, {})[category] = limit


@step('a goal {name:q} with target {target:q} saved {saved:q} and monthly {monthly:q}')
def _(ctx, name, target, saved, monthly):
    d = data(ctx)
    d["goals"].append({"id": f"g{len(d['goals']) + 1}", "name": name, "target": target, "saved": saved,
                       "monthly": monthly})


@step('the custom expense category {name:q}')
def _(ctx, name):
    ctx.categories = V.default_categories()
    ctx.categories["expense"].append(name)


# ---------------------------------------------------------------- validation
def _validate_tx(ctx, **kw):
    tx = {"date": "2026-11-03", "description": "Test", "category": "Food", "amount": "10.00", "type": "expense"}
    tx.update(kw)
    ctx.errors = V.validate_transaction(tx, cats(ctx))


@step('I validate a transaction dated {date:q} described {desc:q} in {cat:q} for {amount:q} as {typ:q}')
def _(ctx, date, desc, cat, amount, typ):
    _validate_tx(ctx, date=date, description=desc, category=cat, amount=amount, type=typ)


@step('I validate a transaction with a description of {n:d} characters')
def _(ctx, n):
    _validate_tx(ctx, description="x" * n)


@step('I validate a transaction with a note of {n:d} characters')
def _(ctx, n):
    _validate_tx(ctx, note="n" * n)


@step('I validate a recurring rule with category {cat:q} amount {amount:q} type {typ:q} day {day:d} start {start:q} end {end:q}')
def _(ctx, cat, amount, typ, day, start, end):
    rule = {"id": "r", "description": "Rule", "category": cat, "amount": amount, "type": typ, "day": day,
            "start": start, "end": end or None}
    ctx.errors = V.check_rule(rule, V.cat_map(cats(ctx)))[1]


@step('I validate a budget limit {limit:q} for {cat:q}')
def _(ctx, limit, cat):
    ctx.errors = V.check_budget_entry(cat, limit, V.cat_map(cats(ctx)), f"budgets.2026-11.{cat}")[1]


@step('I validate a goal named {name:q} with target {target:q} saved {saved:q} and monthly {monthly:q}')
def _(ctx, name, target, saved, monthly):
    ctx.errors = V.check_goal({"name": name, "target": target, "saved": saved, "monthly": monthly})[1]


@step('I validate a goal with a name of {n:d} characters')
def _(ctx, n):
    ctx.errors = V.check_goal({"name": "g" * n, "target": "10.00", "saved": "0", "monthly": "0"})[1]


@step("the transaction is valid")
def _(ctx):
    assert ctx.errors == [], ctx.errors


@step('the validation message is {message:q}')
def _(ctx, message):
    if message == "OK":
        assert ctx.errors == [], f"expected no error, got {ctx.errors}"
    else:
        assert ctx.errors, f"expected error {message!r}, got none"
        assert ctx.errors[0]["message"] == message, f"{ctx.errors[0]['message']!r} != {message!r}"


# ---------------------------------------------------------------- report
@step('I open the report for {month:q}')
def _(ctx, month):
    ctx.report = build_report({**data(ctx), "month": month})


@step('I open the report for {month:q} twice')
def _(ctx, month):
    ctx.reports = [json.dumps(build_report({**data(ctx), "month": month}), sort_keys=True) for _ in range(2)]


@step("both reports are identical")
def _(ctx):
    assert ctx.reports[0] == ctx.reports[1]


@step('the income is {v:q}')
def _(ctx, v):
    assert ctx.report["kpis"]["income"] == v, ctx.report["kpis"]["income"]


@step('the expenses are {v:q}')
def _(ctx, v):
    assert ctx.report["kpis"]["expenses"] == v, ctx.report["kpis"]["expenses"]


@step('the net is {v:q}')
def _(ctx, v):
    assert ctx.report["kpis"]["net"] == v, ctx.report["kpis"]["net"]


@step('the savings rate is {api:q} in the API and {ui:q} on the dashboard')
def _(ctx, api, ui):
    k = ctx.report["kpis"]
    assert dash(k["savings_rate"]) == api, k["savings_rate"]
    assert dash(k["savings_rate_2dp"]) == ui, k["savings_rate_2dp"]


@step('the {kpi:w} change is {v:q}')
def _(ctx, kpi, v):
    assert ctx.report["kpis"]["changes"][kpi] == v, ctx.report["kpis"]["changes"][kpi]


def _same(actual, expected, label):
    assert actual == expected, f"{label}:\n  actual   {actual}\n  expected {expected}"


@step("the spending by category is:")
def _(ctx):
    actual = [(r["category"], r["amount"], r["percent"]) for r in ctx.report["spending"]]
    _same(actual, [(r["category"], r["amount"], r["percent"]) for r in ctx.table], "spending")


@step('the spending by category lists {names:q} in that order')
def _(ctx, names):
    _same([r["category"] for r in ctx.report["spending"]], names.split(", "), "spending order")


@step("the series is:")
def _(ctx):
    _same([(r["month"], r["income"], r["expenses"]) for r in ctx.report["series"]],
          [(r["month"], r["income"], r["expenses"]) for r in ctx.table], "series")


@step('the series months are {months:q}')
def _(ctx, months):
    _same([r["month"] for r in ctx.report["series"]], months.split(", "), "series months")


@step('the budget line of {cat:q} is spent {spent:q} remaining {rem:q} percentage {p:q} status {st:q}')
def _(ctx, cat, spent, rem, p, st):
    line = next(ln for ln in ctx.report["budgets"]["lines"] if ln["category"] == cat)
    _same((line["spent"], line["remaining"], dash(line["percent"]), line["status"]), (spent, rem, p, st), "budget line")


@step("the budget lines are:")
def _(ctx):
    actual = [(r["category"], r["limit"], r["spent"], r["remaining"], dash(r["percent"]), r["status"])
              for r in ctx.report["budgets"]["lines"]]
    _same(actual, [(r["category"], r["limit"], r["spent"], r["remaining"], r["percent"], r["status"])
                   for r in ctx.table], "budget lines")


@step("there are no budget lines")
def _(ctx):
    assert ctx.report["budgets"]["lines"] == []


@step('the total budget is {tb:q} and the total spent is {ts:q}')
def _(ctx, tb, ts):
    _same((ctx.report["budgets"]["total_budget"], ctx.report["budgets"]["total_spent"]), (tb, ts), "totals")


@step("the alerts are:")
def _(ctx):
    _same(ctx.report["alerts"], [r["message"] for r in ctx.table], "alerts")


@step('the alerts are {text:q}')
def _(ctx, text):
    _same(ctx.report["alerts"], [] if text == "none" else text.split("; "), "alerts")


@step("there are no alerts")
def _(ctx):
    assert ctx.report["alerts"] == [], ctx.report["alerts"]


@step("the goals are:")
def _(ctx):
    actual = [(g["name"], g["progress"], dash(g["months_remaining"]), dash(g["projected_month"]), g["status"])
              for g in ctx.report["goals"]]
    _same(actual, [(r["name"], r["progress"], r["months remaining"], r["projected"], r["status"])
                   for r in ctx.table], "goals")


# ---------------------------------------------------------------- recurring
def _add_rule(ctx, desc, cat, amount, typ, day, start, end=None):
    d = data(ctx)
    ctx.rule = {"id": f"r{len(d['recurring']) + 1}", "description": desc, "category": cat, "amount": amount,
                "type": typ, "day": day, "start": start, "end": end}
    d["recurring"].append(ctx.rule)


@step('a recurring rule {desc:q} in {cat:q} for {amount:q} as {typ:q} on day {day:d} from {start:q}')
def _(ctx, desc, cat, amount, typ, day, start):
    _add_rule(ctx, desc, cat, amount, typ, day, start)


@step('a recurring rule {desc:q} in {cat:q} for {amount:q} as {typ:q} on day {day:d} from {start:q} until {end:q}')
def _(ctx, desc, cat, amount, typ, day, start, end):
    _add_rule(ctx, desc, cat, amount, typ, day, start, end)


@step('I generate the rule for {month:q}')
def _(ctx, month):
    norm, errors = V.check_rule(ctx.rule, V.cat_map(cats(ctx)))
    assert not errors, errors
    ctx.generated = generate(norm, month)


@step('the generated date is {date:q}')
def _(ctx, date):
    assert ctx.generated and ctx.generated["date"] == date, ctx.generated
    assert ctx.generated["recurring"] is True


@step("nothing is generated")
def _(ctx):
    assert ctx.generated is None, ctx.generated


@step("the generated transactions are:")
def _(ctx):
    actual = [(t["date"], t["description"], t["category"], t["amount"]) for t in ctx.report["recurring_transactions"]]
    _same(actual, [(r["date"], r["description"], r["category"], r["amount"]) for r in ctx.table], "generated")


@step("every generated transaction is marked as recurring")
def _(ctx):
    assert ctx.report["recurring_transactions"]
    assert all(t.get("recurring") is True for t in ctx.report["recurring_transactions"])


@step('I edit the rule {name:q} from {month:q} setting the amount to {amount:q}')
def _(ctx, name, month, amount):
    d = data(ctx)
    rule = next(r for r in d["recurring"] if r["description"] == name)
    d["recurring"] = edit_rule(d["recurring"], rule["id"], {"amount": amount}, month, d.get("categories"))


@step('I edit that rule from {month:q} setting the amount to {amount:q}')
def _(ctx, month, amount):
    d = data(ctx)
    d["recurring"] = edit_rule(d["recurring"], ctx.rule["id"], {"amount": amount}, month, d.get("categories"))


@step('there is exactly {n:d} rule and its amount is {amount:q}')
def _(ctx, n, amount):
    rules = data(ctx)["recurring"]
    assert len(rules) == n and rules[0]["amount"] == amount, rules


# ---------------------------------------------------------------- sample data
@step("the sample has these counts:")
def _(ctx):
    d = ctx.data
    counts = {"transactions": len(d["transactions"]),
              "transactions in 2026-11": sum(1 for t in d["transactions"] if t["date"].startswith("2026-11")),
              "recurring rules": len(d["recurring"]), "budget limits in 2026-11": len(d["budgets"]["2026-11"]),
              "goals": len(d["goals"])}
    for r in ctx.table:
        assert counts[r["what"]] == int(r["count"]), (r["what"], counts[r["what"]])


@step('the selected month of the sample is {month:q}')
def _(ctx, month):
    assert ctx.data["month"] == month


@step('the supermarket expenses of June to October are {amounts:q}')
def _(ctx, amounts):
    got = [t["amount"] for t in ctx.data["transactions"] if t["description"] == "Supermarket" and t["date"] < "2026-11"]
    _same(got, amounts.split(", "), "supermarket")


@step('every earlier month has a salary of {salary:q} on the 1st and rent of {rent:q} on the 1st')
def _(ctx, salary, rent):
    for m in ("2026-06", "2026-07", "2026-08", "2026-09", "2026-10"):
        rows = {(t["description"], t["date"], t["amount"]) for t in ctx.data["transactions"] if t["date"].startswith(m)}
        assert ("Salary", f"{m}-01", salary) in rows and ("Rent", f"{m}-01", rent) in rows, (m, rows)


@step("every sample transaction is valid")
def _(ctx):
    d = V.normalize_dataset(ctx.data)
    assert len(d["transactions"]) == 25 and len(d["rules"]) == 2


@step("I save the data to JSON and read it back")
def _(ctx):
    ctx.original = copy.deepcopy(ctx.data)
    ctx.restored = json.loads(json.dumps(ctx.data, ensure_ascii=False))


@step("the data is identical")
def _(ctx):
    assert ctx.restored == ctx.original
