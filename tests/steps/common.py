"""Domain-level steps: they call splitfair.settle() directly."""
import copy

from gherkin_lite import given, then, when

import splitfair
from helpers import WORKED, big_request, parse_pairs


def _names(text):
    return [] if text.strip() == "" else text.split(",")


def _add(ctx, desc, amount, payer, split):
    if not hasattr(ctx, "expenses"):
        ctx.expenses = []
    ctx.expenses.append({"description": desc, "amount": amount, "payer": payer, "split": split})


def _weight(text):
    try:
        return int(text)
    except ValueError:
        return text


# ------------------------------------------------------------ givens
@given("a group of {count:d} people")
def _(ctx, count):
    ctx.group = [f"P{i}" for i in range(count)]


@given("a group {names:q}")
def _(ctx, names):
    ctx.group = names.split(",")


@given("a group with a name of {length:d} characters and the name {other:q}")
def _(ctx, length, other):
    ctx.group = ["x" * length, other]


@given("an expense {desc:q} of {amount:q} paid by {payer:q} split equally between {names:q}")
def _(ctx, desc, amount, payer, names):
    _add(ctx, desc, amount, payer, {"type": "equal", "participants": [n.strip() for n in _names(names)]})


@given("an expense with a description of {length:d} characters of {amount:q} paid by {payer:q} "
       "split equally between {names:q}")
def _(ctx, length, amount, payer, names):
    _add(ctx, "d" * length, amount, payer, {"type": "equal", "participants": [n.strip() for n in _names(names)]})


@given("an expense {desc:q} of {amount:q} paid by {payer:q} split by weights {spec:q}")
def _(ctx, desc, amount, payer, spec):
    _add(ctx, desc, amount, payer, {"type": "weights", "weights": {n: _weight(v) for n, v in parse_pairs(spec)}})


@given("an expense {desc:q} of {amount:q} paid by {payer:q} split exactly {spec:q}")
def _(ctx, desc, amount, payer, spec):
    _add(ctx, desc, amount, payer, {"type": "exact", "shares": {n: v for n, v in parse_pairs(spec)}})


@given("the worked example")
def _(ctx):
    w = copy.deepcopy(WORKED)
    ctx.group, ctx.expenses = w["group"], w["expenses"]


@given("a generated group of 20 people with 200 expenses")
def _(ctx):
    r = big_request()
    ctx.group, ctx.expenses = r["group"], r["expenses"]


# ------------------------------------------------------------ when
def _run(ctx):
    data = {"group": getattr(ctx, "group", []), "expenses": getattr(ctx, "expenses", [])}
    try:
        ctx.result, ctx.errors = splitfair.settle(data), None
    except splitfair.ValidationFailed as ex:
        ctx.result, ctx.errors = None, ex.errors
    return ctx.result, ctx.errors


@when("I settle up")
def _(ctx):
    _run(ctx)


@when("I settle up twice")
def _(ctx):
    first = _run(ctx)
    ctx.first = first
    ctx.second = _run(ctx)


# ------------------------------------------------------------ thens
@then("the request is {outcome:w}")
def _(ctx, outcome):
    assert outcome in ("accepted", "rejected"), outcome
    if outcome == "accepted":
        assert ctx.result is not None, f"expected accepted, got errors {ctx.errors}"
    else:
        assert ctx.errors, "expected rejected, but it was accepted"


@then("there is an error at {path:q} saying {text:q}")
def _(ctx, path, text):
    assert ctx.errors, "no errors were returned"
    found = [e for e in ctx.errors if e["path"] == path and text in e["message"]]
    assert found, f"no error at {path} containing {text!r}; errors: {ctx.errors}"


@then("no balances or payments are returned")
def _(ctx):
    assert ctx.result is None


@then("the people listed are {names:q}")
def _(ctx, names):
    assert ctx.result["people"] == [n.strip() for n in names.split(",")], ctx.result["people"]
    assert [b["name"] for b in ctx.result["balances"]] == ctx.result["people"]


@then("the shares of expense {n:d} are {spec:q}")
def _(ctx, n, spec):
    shares = ctx.result["expenses"][n - 1]["shares"]
    assert list(shares.items()) == parse_pairs(spec), f"{list(shares.items())} != {parse_pairs(spec)}"


def _row(ctx, name):
    return next(b for b in ctx.result["balances"] if b["name"] == name)


@then("the balance of {name:q} is {amt:q}")
def _(ctx, name, amt):
    assert _row(ctx, name)["balance"] == amt, _row(ctx, name)


@then("the share of {name:q} is {amt:q}")
def _(ctx, name, amt):
    assert _row(ctx, name)["share"] == amt, _row(ctx, name)


@then("{name:q} paid {paid:q} has a share of {share:q} and a balance of {bal:q}")
def _(ctx, name, paid, share, bal):
    r = _row(ctx, name)
    assert (r["paid"], r["share"], r["balance"]) == (paid, share, bal), r


@then("the balances add up to {amt:q}")
def _(ctx, amt):
    total = sum(splitfair.parse_cents(b["balance"].lstrip("-")) * (-1 if b["balance"].startswith("-") else 1)
                for b in ctx.result["balances"])
    assert splitfair.format_cents(total) == amt, total


@then("the payments are:")
def _(ctx):
    got = [(p["from"], p["to"], p["amount"]) for p in ctx.result["payments"]]
    want = [(r["from"], r["to"], r["amount"]) for r in ctx.table]
    assert got == want, f"{got} != {want}"


def _cents(text):
    return splitfair.parse_cents(text.lstrip("-")) * (-1 if text.startswith("-") else 1)


@then("applying the payments leaves every balance at 0.00")
def _(ctx):
    bal = {b["name"]: _cents(b["balance"]) for b in ctx.result["balances"]}
    for p in ctx.result["payments"]:
        bal[p["from"]] += _cents(p["amount"])
        bal[p["to"]] -= _cents(p["amount"])
    assert all(v == 0 for v in bal.values()), bal


@then("there are at most {n:d} payments")
def _(ctx, n):
    assert len(ctx.result["payments"]) <= n, ctx.result["payments"]


@then("there are no payments")
def _(ctx):
    assert ctx.result["payments"] == []


@then("the message is {text:q}")
def _(ctx, text):
    assert ctx.result["message"] == text, ctx.result["message"]


@then("both results are identical")
def _(ctx):
    assert ctx.first == ctx.second and ctx.first[0] is not None


@then("no payment is from a person to themselves or for 0.00")
def _(ctx):
    for p in ctx.result["payments"]:
        assert p["from"] != p["to"] and _cents(p["amount"]) > 0, p


@then("the number of payments is less than the number of people with a balance")
def _(ctx):
    k = sum(1 for b in ctx.result["balances"] if b["balance"] != "0.00")
    assert len(ctx.result["payments"]) <= max(k - 1, 0), (len(ctx.result["payments"]), k)
