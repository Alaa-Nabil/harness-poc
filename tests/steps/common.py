"""Step definitions: data setup, API calls (direct or over HTTP) and result checks."""
import json
import re
import sys
import threading
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path

from gherkin_lite import before_scenario, given, then, when

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import api  # noqa: E402
import engine  # noqa: E402
import sample  # noqa: E402
import server  # noqa: E402

PLAN_IDS = {"Start 5": "start5", "Plus 20": "plus20", "Max Unlimited": "max"}
ADDON_IDS = {"Data Boost 10 GB": "data_boost", "Talk 500": "talk_500", "World Pass": "world_pass"}
_SERVER = {}


def base_url():
    if "httpd" not in _SERVER:
        httpd = server.make_server(0)
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        _SERVER["httpd"] = httpd
    return f"http://127.0.0.1:{_SERVER['httpd'].server_address[1]}"


@before_scenario
def reset(ctx):
    ctx.account, ctx.as_of, ctx.http = None, "2026-11-20", False
    ctx.result, ctx.status, ctx.elapsed, ctx.headers = None, None, 0.0, {}


# ------------------------------------------------------------------ transport
def _http(method, path, data=None):
    req = urllib.request.Request(base_url() + path, data=data, method=method,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8")), dict(resp.headers)
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode("utf-8")), dict(e.headers)


def call(ctx, method, path, body=None, raw=None):
    started = time.perf_counter()
    if ctx.http:
        data = raw if raw is not None else (json.dumps(body, separators=(",", ":")).encode("utf-8") if method == "POST" else None)
        status, payload, headers = _http(method, path, data)
    else:
        if raw is not None:
            try:
                body = json.loads(raw)
            except ValueError:
                body = None
        status, payload = api.dispatch(path, body, method)
        headers = {}
    ctx.elapsed = (time.perf_counter() - started) * 1000
    ctx.status, ctx.result, ctx.headers = status, payload, headers
    return status, payload


def cycle_now(ctx):
    return ctx.as_of[:7]


def find_line(ctx, name):
    for ln in ctx.account["lines"]:
        if ln["name"] == name:
            return ln
    for ln in ctx.account["lines"]:
        if ln["msisdn"] == name:
            return ln
    raise AssertionError(f"no line named {name!r}")


def _line(account, name, plan, since, n=None):
    n = n if n is not None else len(account["lines"]) + 1
    account["lines"].append({"msisdn": f"0700 555 {n:04d}", "name": name, "start_date": since, "addons": [],
                             "plan_history": [{"plan": PLAN_IDS[plan], "from": since}]})


def _account():
    return {"name": "Test household", "vat_rate": 20, "lines": [], "usage": []}


# ------------------------------------------------------------------ givens
@given("the sample account")
def _(ctx):
    ctx.account = sample.sample_account()


@given("requests go over HTTP")
def _(ctx):
    ctx.http = True


@given("the as-of date is {d:q}")
def _(ctx, d):
    ctx.as_of = d


@given("an account with a line {name:q} on plan {plan:q} active since {since:q}")
def _(ctx, name, plan, since):
    ctx.account = _account()
    _line(ctx.account, name, plan, since)


@given("an account with {n:d} lines")
def _(ctx, n):
    ctx.account = _account()
    for i in range(1, n + 1):
        _line(ctx.account, f"Line {i}", "Start 5", "2026-01-01", i)


@given("the line {name:q} moved to plan {plan:q} on {d:q}")
def _(ctx, name, plan, d):
    find_line(ctx, name)["plan_history"].append({"plan": PLAN_IDS[plan], "from": d})


@given("the VAT rate is {v:q}")
def _(ctx, v):
    ctx.account["vat_rate"] = float(v) if "." in v else int(v)


@given("{name:q} has {typ:q} usage {qty:d} in zone {zone:q} at {at:q}")
def _(ctx, name, typ, qty, zone, at):
    ts = at if "T" in at else at + "T12:00:00"
    ctx.account["usage"].append({"timestamp": ts, "line": find_line(ctx, name)["msisdn"], "type": typ, "zone": zone,
                                 "quantity": qty})


@given("{name:q} bought {addon:q} for cycle {cycle:q}")
def _(ctx, name, addon, cycle):
    find_line(ctx, name)["addons"].append({"addon": ADDON_IDS[addon], "cycle": cycle})


@given("the account has {n:d} generated usage records for {name:q}")
def _(ctx, n, name):
    msisdn = find_line(ctx, name)["msisdn"]
    types = ("data", "voice", "sms")
    ctx.account["usage"] = [
        {"timestamp": f"2026-{8 + i % 4:02d}-{1 + i % 28:02d}T12:{(i // 28) % 60:02d}:{i % 60:02d}", "line": msisdn,
         "type": types[i % 3], "zone": "home", "quantity": 1 + i % 999} for i in range(n)]
    size = len(json.dumps(ctx.account, separators=(",", ":")))
    assert size < 1024 * 1024, f"generated account is {size} bytes, over the 1 MB limit"


# ------------------------------------------------------------------ whens
@when("I edit line {name:q} and set {field:q} to {value:q}")
def _(ctx, name, field, value):
    find_line(ctx, name)[field] = json.loads(value) if field == "plan_history" else value


@when("I set the plan history of {name:q} to:")
def _(ctx, name):
    find_line(ctx, name)["plan_history"] = json.loads(ctx.text)


def _line_body(ctx, name, **extra):
    return {"account": ctx.account, "line": find_line(ctx, name)["msisdn"], **extra}


@when("I request the bill of {name:q} for cycle {cycle:q}")
def _(ctx, name, cycle):
    call(ctx, "POST", "/api/bill", _line_body(ctx, name, cycle=cycle, as_of=ctx.as_of))


@when("I request the account bill for cycle {cycle:q}")
def _(ctx, cycle):
    call(ctx, "POST", "/api/bill", {"account": ctx.account, "cycle": cycle, "as_of": ctx.as_of})


@when("I request the overview of {name:q}")
def _(ctx, name):
    call(ctx, "POST", "/api/overview", _line_body(ctx, name, as_of=ctx.as_of))


@when("I request the plan advice for {name:q}")
def _(ctx, name):
    call(ctx, "POST", "/api/advisor", _line_body(ctx, name, as_of=ctx.as_of))


def _keep(ctx):
    if ctx.status == 200 and isinstance(ctx.result, dict) and "account" in ctx.result:
        ctx.account = ctx.result["account"]


@when("I buy {addon:q} for {name:q}")
def _(ctx, addon, name):
    call(ctx, "POST", "/api/addon/add", _line_body(ctx, name, addon=ADDON_IDS[addon], cycle=cycle_now(ctx)))
    _keep(ctx)


@when("I remove {addon:q} from {name:q} for cycle {cycle:q}")
def _(ctx, addon, name, cycle):
    call(ctx, "POST", "/api/addon/remove", _line_body(ctx, name, addon=ADDON_IDS[addon], cycle=cycle, as_of=ctx.as_of))
    _keep(ctx)


def _plan_change(ctx, name, plan, d):
    call(ctx, "POST", "/api/plan/change",
         _line_body(ctx, name, plan=PLAN_IDS.get(plan, plan), effective_date=d, as_of=ctx.as_of))


@when("I preview a plan change of {name:q} to {plan:q} effective {d:q}")
def _(ctx, name, plan, d):
    _plan_change(ctx, name, plan, d)


@when("I change the plan of {name:q} to {plan:q} effective {d:q}")
def _(ctx, name, plan, d):
    _plan_change(ctx, name, plan, d)
    _keep(ctx)


@when("I preview the usage import of this file:")
def _(ctx):
    call(ctx, "POST", "/api/usage/import/preview", {"account": ctx.account, "csv": ctx.text or ""})


@when("I import this usage file:")
def _(ctx):
    call(ctx, "POST", "/api/usage/import", {"account": ctx.account, "csv": ctx.text or ""})
    _keep(ctx)


@when("I preview an import file with {n:d} valid rows")
def _(ctx, n):
    base = datetime(2026, 11, 1)
    rows = ["timestamp,line,type,zone,quantity"] + [
        f"{(base + timedelta(seconds=i)).isoformat()},0700 555 0101,data,home,1" for i in range(n)]
    call(ctx, "POST", "/api/usage/import/preview", {"account": ctx.account, "csv": "\n".join(rows)})


@when("I preview an import file of {size:d} bytes")
def _(ctx, size):
    csv = "timestamp,line,type,zone,quantity\n" + "x" * size
    call(ctx, "POST", "/api/usage/import/preview", {"account": ctx.account, "csv": csv})


def _fill(ctx, text):
    return json.loads(text, object_hook=lambda d: {k: (ctx.account if v == "$account" else v) for k, v in d.items()})


@when(r're:^I (?:post|POST) "(?P<path>[^"]*)" with body:$')
def _(ctx, path):
    call(ctx, "POST", path, _fill(ctx, ctx.text))


@when("I POST {path:q} with the raw body {raw:q}")
def _(ctx, path, raw):
    call(ctx, "POST", path, raw=raw.encode("utf-8"))


@when("I POST {path:q} with a body of {n:d} bytes")
def _(ctx, path, n):
    call(ctx, "POST", path, raw=json.dumps({"pad": "x" * n}).encode("utf-8"))


@when("I GET {path:q}")
def _(ctx, path):
    call(ctx, "GET", path)


# ------------------------------------------------------------------ thens
def _fail(ctx, message):
    raise AssertionError(f"{message}\n  status={ctx.status} result={json.dumps(ctx.result)[:600]}")


@then(r're:^the request (?P<outcome>succeeds|fails with status (?P<code>\d+))$')
def _(ctx, outcome, code=None):
    if outcome == "succeeds":
        if ctx.status != 200:
            _fail(ctx, "expected the request to succeed")
    elif ctx.status != int(code):
        _fail(ctx, f"expected status {code}")


@then("the error at {path:q} says {message:q}")
def _(ctx, path, message):
    errors = (ctx.result or {}).get("errors", [])
    if not any(e["path"] == path and e["message"] == message for e in errors):
        _fail(ctx, f"no error at {path!r} saying {message!r}; got {errors[:3]}")


def resolve(data, path):
    cur, star = [data], False
    for part in path.split("."):
        m = re.match(r"^(\w+)(?:\[(\d+|\*)\])?$", part)
        key, idx = m.groups()
        nxt = []
        for c in cur:
            v = c[key]
            if idx is None:
                nxt.append(v)
            elif idx == "*":
                nxt.extend(v)
                star = True
            else:
                nxt.append(v[int(idx)])
        cur = nxt
    return cur if star else cur[0]


def text(v):
    return "null" if v is None else "true" if v is True else "false" if v is False else str(v)


def get(ctx, path):
    try:
        return resolve(ctx.result, path)
    except (KeyError, IndexError, TypeError) as e:
        _fail(ctx, f"cannot read {path!r}: {e!r}")


@then("the result {path:q} is {value:q}")
def _(ctx, path, value):
    got = text(get(ctx, path))
    if got != value:
        _fail(ctx, f"{path}: expected {value!r}, got {got!r}")


@then("the result {path:q} is of type {kind:q}")
def _(ctx, path, kind):
    v = get(ctx, path)
    actual = "null" if v is None else "string" if isinstance(v, str) else "integer" if isinstance(v, int) and not isinstance(v, bool) else type(v).__name__
    assert actual == kind, f"{path}: expected {kind}, got {actual}"


@then("the result {path:q} has {n:d} items")
def _(ctx, path, n):
    v = get(ctx, path)
    assert len(v) == n, f"{path}: expected {n} items, got {len(v)}: {v}"


@then("the result {path:q} is the list:")
def _(ctx, path):
    expected = [r["value"] for r in ctx.table]
    got = [text(v) for v in get(ctx, path)]
    assert got == expected, f"{path}: expected {expected}, got {got}"


@then("the result {path:q} contains {value:q}")
def _(ctx, path, value):
    assert value in [text(v) for v in get(ctx, path)]


@then("the result {path:q} does not contain {value:q}")
def _(ctx, path, value):
    assert value not in [text(v) for v in get(ctx, path)]


def bill_line(ctx, label):
    for ln in ctx.result["lines"]:
        if ln["label"].startswith(label):
            return ln
    return None


@then("the bill lines are in this order:")
def _(ctx):
    got = [(ln["label"], ln["amount"]) for ln in ctx.result["lines"]]
    assert len(got) == len(ctx.table), f"expected {len(ctx.table)} lines, got {got}"
    for (label, amount), want in zip(got, ctx.table):
        assert label.startswith(want["label"]) and amount == want["amount"], f"expected {want}, got {(label, amount)}"


@then("the bill line {label:q} has amount {amount:q}")
def _(ctx, label, amount):
    ln = bill_line(ctx, label)
    assert ln is not None, f"no bill line {label!r} in {[x['label'] for x in ctx.result['lines']]}"
    assert ln["amount"] == amount, f"{label}: expected {amount}, got {ln['amount']}"


@then("the bill line {label:q} is not shown")
def _(ctx, label):
    assert bill_line(ctx, label) is None


@then("the bill has no line {label:q}")
def _(ctx, label):
    assert bill_line(ctx, label) is None, f"unexpected bill line {label!r}"


@then("the bill line {label:q} shows quantity {qty:q} unit {unit:q} at rate {rate:q} and amount {amount:q}")
def _(ctx, label, qty, unit, rate, amount):
    ln = bill_line(ctx, label)
    assert ln is not None, f"no bill line {label!r}"
    got = (text(ln["quantity"]), ln["unit"], ln["rate"], ln["amount"])
    assert got == (qty, unit, rate, amount), f"{label}: expected {(qty, unit, rate, amount)}, got {got}"


@then("the bill line {label:q} has {n:d} usage records")
def _(ctx, label, n):
    ln = bill_line(ctx, label)
    assert ln is not None and ln["records_total"] == n, f"{label}: {ln and ln['records_total']} records"


@then("the response took less than {ms:d} ms")
def _(ctx, ms):
    assert ctx.elapsed < ms, f"took {ctx.elapsed:.0f} ms"


@then("the response sets no cookies")
def _(ctx):
    assert not any(k.lower() == "set-cookie" for k in ctx.headers), ctx.headers


@then("with PORT {env:q} the server port is {port:d}")
def _(ctx, env, port):
    assert server.port_from_env({"PORT": env} if env else {}) == port
