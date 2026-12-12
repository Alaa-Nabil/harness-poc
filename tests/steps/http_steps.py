"""HTTP-level steps: the real server runs in a background thread on a free local port."""
import http.client
import json
import re
import threading
import time
from html.parser import HTMLParser

from gherkin_lite import after_scenario, given, then, when

import server
from helpers import WORKED, big_request


@given("the server is running")
def _(ctx):
    ctx.srv = server.make_server(0)
    ctx.port = ctx.srv.server_address[1]
    threading.Thread(target=ctx.srv.serve_forever, daemon=True).start()


@after_scenario
def _stop(ctx):
    srv = getattr(ctx, "srv", None)
    if srv:
        srv.shutdown()
        srv.server_close()


def _request(ctx, method, path, body=None):
    conn = http.client.HTTPConnection("127.0.0.1", ctx.port, timeout=10)
    headers = {"Content-Type": "application/json"} if body is not None else {}
    start = time.perf_counter()
    conn.request(method, path, body=body, headers=headers)
    resp = conn.getresponse()
    ctx.raw = resp.read()
    ctx.elapsed_ms = (time.perf_counter() - start) * 1000
    ctx.status, ctx.headers = resp.status, resp.getheaders()
    conn.close()
    try:
        ctx.json = json.loads(ctx.raw)
    except ValueError:
        ctx.json = None


# ------------------------------------------------------------ when
@when("I post the worked example to {path:q}")
def _(ctx, path):
    _request(ctx, "POST", path, json.dumps(WORKED))


@when("I post this JSON to {path:q}:")
def _(ctx, path):
    _request(ctx, "POST", path, ctx.text)


@when("I post the raw body {body} to {path:q}")
def _(ctx, body, path):
    _request(ctx, "POST", path, body)


@when("I post a body of {size:d} bytes to {path:q}")
def _(ctx, size, path):
    _request(ctx, "POST", path, "x" * size)


@when("I post a generated group of 20 people with 200 expenses to {path:q}")
def _(ctx, path):
    _request(ctx, "POST", path, json.dumps(big_request()))


@when("I get {path:q}")
def _(ctx, path):
    _request(ctx, "GET", path)
    if path == "/":
        ctx.html = ctx.raw.decode()
        _request(ctx, "GET", "/app.js")
        ctx.js = ctx.raw.decode()
        _request(ctx, "GET", "/")  # leave the page response as the last one


# ------------------------------------------------------------ then: API
@then("the HTTP status is {code:d}")
def _(ctx, code):
    assert ctx.status == code, f"status {ctx.status}, body {ctx.raw[:300]!r}"


@then("the JSON has balances for {names:q}")
def _(ctx, names):
    assert [b["name"] for b in ctx.json["balances"]] == [n.strip() for n in names.split(",")]


@then("the JSON payments are:")
def _(ctx):
    got = [(p["from"], p["to"], p["amount"]) for p in ctx.json["payments"]]
    want = [(r["from"], r["to"], r["amount"]) for r in ctx.table]
    assert got == want, f"{got} != {want}"


def _walk(node, key=None):
    """Yield (key, value) for every leaf of a JSON structure."""
    if isinstance(node, dict):
        for k, v in node.items():
            yield from _walk(v, k)
    elif isinstance(node, list):
        for v in node:
            yield from _walk(v, key)
    else:
        yield key, node


@then("every amount in the JSON response is a string with exactly 2 decimals")
def _(ctx):
    assert not any(isinstance(v, float) for _, v in _walk(ctx.json)), "a float was returned"
    amount_keys = {"amount", "paid", "share", "balance"}
    seen = 0
    for k, v in _walk(ctx.json):
        if k in amount_keys:
            seen += 1
            assert isinstance(v, str) and re.fullmatch(r"-?\d+\.\d{2}", v), (k, v)
    for e in ctx.json["expenses"]:
        for v in e["shares"].values():
            seen += 1
            assert re.fullmatch(r"-?\d+\.\d{2}", v), v
    assert seen > 10


@then("the JSON errors include path {path:q}")
def _(ctx, path):
    paths = [e["path"] for e in ctx.json["errors"]]
    assert path in paths, paths


@then("every JSON error has a path and a message")
def _(ctx):
    assert ctx.json["errors"], "no errors"
    for e in ctx.json["errors"]:
        assert isinstance(e.get("path"), str) and isinstance(e.get("message"), str) and e["message"], e


@then("the JSON has no balances or payments")
def _(ctx):
    assert "balances" not in ctx.json and "payments" not in ctx.json


@then("the JSON field {field:q} is {value:q}")
def _(ctx, field, value):
    assert ctx.json[field] == value


@then("the response sets no cookies")
def _(ctx):
    assert not [k for k, _ in ctx.headers if k.lower() == "set-cookie"]


@then("the answer took less than {ms:d} milliseconds")
def _(ctx, ms):
    assert ctx.elapsed_ms < ms, f"{ctx.elapsed_ms:.1f} ms"


# ------------------------------------------------------------ then: page
class _Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids, self.label_for, self.fields, self.wrapped = set(), set(), [], 0
        self.options, self.roles, self.in_label = set(), {}, 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            self.ids.add(a["id"])
            if a.get("role") == "alert":
                self.roles[a["id"]] = True
        if tag == "label":
            self.in_label += 1
            if "for" in a:
                self.label_for.add(a["for"])
        if tag in ("input", "select", "textarea") and a.get("type") not in ("hidden", "submit", "button"):
            self.fields.append((a.get("id"), bool(self.in_label)))
        if tag == "option" and "value" in a:
            self.options.add(a["value"])

    def handle_endtag(self, tag):
        if tag == "label":
            self.in_label -= 1


def _page(ctx):
    p = _Page()
    p.feed(ctx.html)
    return p


@then("the page contains {text:q}")
def _(ctx, text):
    assert text in ctx.html or text in ctx.js, text


@then("the page has sections {names:q}")
def _(ctx, names):
    p = _page(ctx)
    for n in [x.strip() for x in names.split(",")]:
        assert n in p.ids, f"missing section {n}"


@then("the page contains the split types {names:q}")
def _(ctx, names):
    p = _page(ctx)
    assert {x.strip() for x in names.split(",")} <= p.options, p.options


@then("the page loads nothing from another site")
def _(ctx):
    for text in (ctx.html, ctx.js):
        assert not re.search(r"""(src|href|action)\s*=\s*["']?(https?:)?//""", text), "external reference"
        assert not re.search(r"https?://", text), "external URL"
        assert "@import" not in text and "import(" not in text


@then("the page has no cookie or analytics code")
def _(ctx):
    for text in (ctx.html, ctx.js):
        low = text.lower()
        for bad in ("document.cookie", "analytics", "gtag", "localstorage", "sessionstorage"):
            assert bad not in low, bad


@then("every input, select and textarea in the page has a label")
def _(ctx):
    p = _page(ctx)
    assert p.fields
    for fid, wrapped in p.fields:
        assert wrapped or (fid and fid in p.label_for), f"field {fid} has no label"
    assert '"for": "p-"' in ctx.js and '"for": "v-"' in ctx.js  # fields built by the script


@then("the page has error areas for the group and the expense form")
def _(ctx):
    p = _page(ctx)
    for i in ("err-group", "err-description", "err-amount", "err-payer", "err-split", "err-result"):
        assert i in p.roles, f"no alert area {i}"


@then("the page example matches the worked example")
def _(ctx):
    m = re.search(r"// EXAMPLE-BEGIN\s*const EXAMPLE = (.*?);\s*// EXAMPLE-END", ctx.js, re.S)
    assert m, "example markers not found"
    assert json.loads(m.group(1)) == WORKED
