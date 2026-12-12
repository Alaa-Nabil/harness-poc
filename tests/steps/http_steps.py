"""HTTP-level steps: the real server runs in a background thread on a free local port."""
import json
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ["SPENDWISE_QUIET"] = "1"

from world import same as _same  # noqa: E402
from gherkin_lite import step  # noqa: E402
from spendwise.sample import sample_dataset  # noqa: E402

_server = {}


def base_url():
    if "url" not in _server:
        import server
        srv = server.make_server(0)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        _server["srv"], _server["url"] = srv, f"http://127.0.0.1:{srv.server_address[1]}"
    return _server["url"]


def call(ctx, method, path, body=None):
    req = urllib.request.Request(base_url() + path, data=body, method=method,
                                 headers={"Content-Type": "application/json"} if body is not None else {})
    start = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            status, headers, raw = r.status, r.headers, r.read()
    except urllib.error.HTTPError as e:
        status, headers, raw = e.code, e.headers, e.read()
    ctx.elapsed_ms = (time.perf_counter() - start) * 1000
    ctx.status, ctx.headers, ctx.raw = status, headers, raw
    ctx.text_body = raw.decode("utf-8", "replace")
    try:
        ctx.json = json.loads(ctx.text_body)
    except ValueError:
        ctx.json = None


def dig(obj, dotted):
    for part in dotted.split("."):
        obj = obj[int(part)] if isinstance(obj, list) else obj[part]
    return obj


@step("the server is running")
def _(ctx):
    base_url()


@step('I send GET {path:q}')
def _(ctx, path):
    call(ctx, "GET", path)


@step('I send POST {path:q} with JSON:')
def _(ctx, path):
    call(ctx, "POST", path, ctx.text.encode("utf-8"))


@step('I send POST {path:q} with the raw body {raw:q}')
def _(ctx, path, raw):
    call(ctx, "POST", path, raw.encode("utf-8"))


@step('I send POST {path:q} with a body of {n:d} bytes')
def _(ctx, path, n):
    call(ctx, "POST", path, b"x" * n)


@step('I post the sample data to {path:q} for month {month:q}')
def _(ctx, path, month):
    call(ctx, "POST", path, json.dumps({**sample_dataset(), "month": month}).encode())


@step('the status is {code:d}')
def _(ctx, code):
    assert ctx.status == code, f"status {ctx.status}: {ctx.text_body[:300]}"


@step('the JSON field {path:q} is {value:q}')
def _(ctx, path, value):
    got = dig(ctx.json, path)
    got = "null" if got is None else str(got)
    _same(got, value, path)


@step('the JSON list {path:q} has {n:d} items')
def _(ctx, path, n):
    assert len(dig(ctx.json, path)) == n, len(dig(ctx.json, path))


@step('the first error path is {path:q} with message {message:q}')
def _(ctx, path, message):
    e = ctx.json["errors"][0]
    _same((e["path"], e["message"]), (path, message), "first error")


@step("every money value in the report is a string with 2 decimals")
def _(ctx):
    r, money = ctx.json, re.compile(r"^-?\d+\.\d{2}$")
    values = [r["kpis"][k] for k in ("income", "expenses", "net")]
    values += [x["amount"] for x in r["spending"] + r["recurring_transactions"]]
    values += [x[k] for x in r["series"] for k in ("income", "expenses")]
    values += [x[k] for x in r["budgets"]["lines"] for k in ("limit", "spent", "remaining")]
    values += [x[k] for x in r["goals"] for k in ("target", "saved", "monthly")]
    assert values and all(isinstance(v, str) and money.match(v) for v in values), values
    pcts = [x["percent"] for x in r["spending"]] + [r["kpis"]["savings_rate"]]
    assert all(isinstance(p, str) and re.match(r"^-?\d+\.\d$", p) for p in pcts), pcts


@step("re:^the response is CSV and contains the line '(?P<line>.*)'$")
def _(ctx, line):
    assert ctx.headers["Content-Type"].startswith("text/csv")
    assert line in ctx.text_body.splitlines(), ctx.text_body


@step("re:^the response contains '(?P<text>.*)'$")
def _(ctx, text):
    assert text in ctx.text_body, f"{text!r} not found"


@step("the response has no external URLs and no cookies")
def _(ctx):
    urls = [u for u in re.findall(r"https?://[^\s\"'<>)]+", ctx.text_body) if u != "http://www.w3.org/2000/svg"]
    assert not urls, urls
    assert "Set-Cookie" not in ctx.headers and "document.cookie" not in ctx.text_body
    assert "//cdn" not in ctx.text_body


@step("a dataset with {n:d} transactions and {r:d} recurring rules")
def _(ctx, n, r):
    cats = ["Housing", "Food", "Transport", "Utilities", "Health", "Entertainment"]
    ctx.dataset = {
        "transactions": [{"id": f"t{i}", "date": f"2026-{1 + i % 12:02d}-{1 + i % 28:02d}", "description": f"Item {i}",
                          "category": cats[i % 6], "amount": f"{1 + i % 97}.{i % 100:02d}", "type": "expense"}
                         for i in range(n)],
        "recurring": [{"id": f"r{i}", "description": f"Rule {i}", "category": cats[i % 6], "amount": "9.99",
                       "type": "expense", "day": 1 + i % 31, "start": "2026-01"} for i in range(r)],
        "budgets": {"2026-01": {c: "500.00" for c in cats}}, "goals": []}


@step('I post that dataset to {path:q} for month {month:q}')
def _(ctx, path, month):
    call(ctx, "POST", path, json.dumps({**ctx.dataset, "month": month}).encode())


@step('the response arrived in under {ms:d} ms')
def _(ctx, ms):
    assert ctx.elapsed_ms < ms, f"{ctx.elapsed_ms:.0f} ms"


@step("the server reads the PORT environment variable")
def _(ctx):
    with open(os.path.join(ROOT, "server.py"), encoding="utf-8") as f:
        assert 'os.environ.get("PORT"' in f.read()
