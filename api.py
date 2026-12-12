"""JSON API: dispatch(path, body) -> (status, payload). Stateless; the account comes with every request."""
import engine
import importer
import validation
from engine import ADDONS, PLANS, ApiError, Book, err
from sample import sample_payload

PLAN_MSG = "plan must be one of start5, plus20, max"
ADDON_MSG = "addon must be one of data_boost, talk_500, world_pass"


class Req:
    """A validated request: .book, .line (dict or None), .as_of, .cycle."""

    def __init__(self, body, line="required", as_of=False, cycle=False):
        account = body.get("account")
        if not isinstance(account, dict):
            raise err("account", "account is required")
        errs = validation.check_account(account)
        if errs:
            raise ApiError(errs)
        self.book = Book(account)
        self.line = None
        value = body.get("line")
        if value is None:
            if line == "required":
                raise err("line", "line is required")
        elif not isinstance(value, str) or value not in self.book.lines:
            raise err("line", f"line {value} is not on this account")
        else:
            self.line = self.book.lines[value]
        self.as_of = self.cycle = None
        if as_of or "as_of" in body and body["as_of"] is not None:
            v = body.get("as_of")
            if v is None:
                raise err("as_of", "as_of is required")
            if not validation.real_date(v):
                raise err("as_of", "as_of must be a real date YYYY-MM-DD")
            self.as_of = v
        if cycle:
            v = body.get("cycle")
            if v is None:
                raise err("cycle", "cycle is required")
            if not validation.real_cycle(v):
                raise err("cycle", "cycle must look like YYYY-MM")
            self.cycle = v


def _addon(body):
    a = body.get("addon")
    if a not in ADDONS:
        raise err("addon", ADDON_MSG)
    return a


def sample(_body=None):
    return sample_payload()


def bill(body):
    r = Req(body, line="optional", cycle=True)
    if r.line is None:
        return engine.account_bill(r.book, r.cycle, r.as_of)
    return engine.line_bill(r.book, r.line, r.cycle, r.as_of)


def overview(body):
    r = Req(body, as_of=True)
    return engine.overview(r.book, r.line, r.as_of)


def advisor(body):
    r = Req(body, as_of=True)
    return engine.advisor(r.book, r.line, r.as_of)


def usage(body):
    r = Req(body, as_of=True, cycle=True)
    return engine.usage_list(r.book, r.line, r.cycle, r.as_of)


def import_preview(body):
    r = Req(body, line="none")
    if "csv" not in body:
        raise err("csv", "csv is required")
    summary, _ = importer.preview(r.book.account, body["csv"])
    return summary


def import_usage(body):
    r = Req(body, line="none")
    if "csv" not in body:
        raise err("csv", "csv is required")
    return importer.do_import(r.book.account, body["csv"])


def addon_add(body):
    r = Req(body, cycle=True)
    return {"account": engine.add_addon(r.book, r.line, _addon(body), r.cycle)}


def addon_remove(body):
    r = Req(body, as_of=True, cycle=True)
    return {"account": engine.remove_addon(r.book, r.line, _addon(body), r.cycle, r.as_of)}


def plan_change(body):
    r = Req(body, as_of=True)
    plan = body.get("plan")
    if plan not in PLANS:
        raise err("plan", PLAN_MSG)
    effective = body.get("effective_date")
    if not isinstance(effective, str) or not validation.real_date(effective):
        effective = ""  # reported with the same message as a wrong day
    return engine.plan_change(r.book, r.line, plan, effective, r.as_of)


POST = {"/api/bill": bill, "/api/overview": overview, "/api/advisor": advisor, "/api/usage": usage,
        "/api/usage/import/preview": import_preview, "/api/usage/import": import_usage,
        "/api/addon/add": addon_add, "/api/addon/remove": addon_remove, "/api/plan/change": plan_change}
def catalog(_body=None):
    return {"plans": [{"id": k, "name": p["name"], "monthly_fee": engine.money(p["fee"]), "data_mb": p["data"],
                       "minutes": p["minutes"], "sms": p["sms"]} for k, p in PLANS.items()],
            "addons": [{"id": k, "name": a["name"], "price": engine.money(a["price"]), "gives": a["gives"]}
                       for k, a in ADDONS.items()],
            "max_per_cycle": engine.MAX_ADDON_PER_CYCLE, "fair_use_mb": engine.FAIR_USE_MB}


GET = {"/api/sample": sample, "/api/catalog": catalog, "/healthz": lambda _b=None: {"status": "ok"}}


def dispatch(path, body=None, method="POST"):
    table, other = (POST, GET) if method == "POST" else (GET, POST)
    handler = table.get(path)
    if handler is None:
        if path in other:
            return 405, {"errors": [{"path": "method", "message": f"Use {'GET' if method == 'POST' else 'POST'} for {path}"}]}
        return 404, {"errors": [{"path": "url", "message": f"Unknown path {path}"}]}
    if method == "POST" and not isinstance(body, dict):
        return 400, {"errors": [{"path": "body", "message": "Request body must be valid JSON"}]}
    try:
        return 200, handler(body)
    except ApiError as e:
        return 400, {"errors": e.errors}
