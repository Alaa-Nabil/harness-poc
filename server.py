"""Spendwise server: static page + stateless JSON API. Python standard library only. Port from $PORT (default 8000)."""
import json
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from spendwise.csvio import export_csv, preview_import
from spendwise.errors import ValidationError
from spendwise.listing import list_transactions
from spendwise.recurring import edit_rule
from spendwise.report import build_report
from spendwise.sample import sample_dataset
from spendwise.validate import (_check_categories, cat_map, check_transaction, normalize_dataset, tx_out)

ROOT = Path(__file__).resolve().parent
STATIC = {"/": ("index.html", "text/html; charset=utf-8"), "/index.html": ("index.html", "text/html; charset=utf-8"),
          "/style.css": ("style.css", "text/css; charset=utf-8"),
          "/app.js": ("app.js", "application/javascript; charset=utf-8")}
MAX_BODY = 1_048_576
DRAIN_LIMIT = 16 * 1024 * 1024


# ---------------------------------------------------------------- API handlers (data -> (status, payload))
def api_report(body):
    return 200, build_report(body)


def api_sample(_body):
    return 200, sample_dataset()


def api_list(body):
    return 200, list_transactions(body, body.get("query", {}) if isinstance(body, dict) else {})


def api_preview(body):
    if not isinstance(body, dict):
        raise ValidationError.one("body", "body must be a JSON object")
    categories, errs = _check_categories(body.get("categories"))
    if errs:
        raise ValidationError(errs)
    cmap = cat_map(categories)
    existing = []
    for t in body.get("existing") or []:
        norm, errors = check_transaction(t, cmap)
        if not errors:
            existing.append(norm)
    return 200, preview_import(body.get("csv"), existing, categories)


def api_validate(body):
    if not isinstance(body, dict):
        raise ValidationError.one("body", "body must be a JSON object")
    categories, errs = _check_categories(body.get("categories"))
    if errs:
        raise ValidationError(errs)
    norm, errors = check_transaction(body.get("transaction"), cat_map(categories), "transaction")
    if errors:
        raise ValidationError(errors)
    return 200, {"transaction": tx_out(norm)}


def api_export(body):
    d = normalize_dataset({"transactions": (body or {}).get("transactions", []),
                           "categories": (body or {}).get("categories")}, need_month=False)
    return 200, export_csv(d["transactions"])


def api_edit_rule(body):
    if not isinstance(body, dict) or not isinstance(body.get("recurring"), list):
        raise ValidationError.one("recurring", "recurring must be a list")
    return 200, {"recurring": edit_rule(body["recurring"], body.get("id"), body.get("changes"),
                                        body.get("from_month"), body.get("categories"))}


GET_ROUTES = {"/healthz": lambda: {"status": "ok"}, "/api/sample": lambda: sample_dataset()}
POST_ROUTES = {"/api/report": api_report, "/api/import/preview": api_preview,
               "/api/transactions/validate": api_validate, "/api/transactions/list": api_list,
               "/api/export/csv": api_export, "/api/recurring/edit": api_edit_rule}


class Handler(BaseHTTPRequestHandler):
    server_version = "Spendwise/1.0"

    def log_message(self, fmt, *args):
        if os.environ.get("SPENDWISE_QUIET") != "1":
            sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))

    # -- helpers
    def _send(self, status, payload, ctype="application/json; charset=utf-8", cache="no-store"):
        data = payload if isinstance(payload, bytes) else (
            payload.encode("utf-8") if isinstance(payload, str) else json.dumps(payload).encode("utf-8"))
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", cache)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(data)

    def _error(self, status, path, message):
        self._send(status, {"errors": [{"path": path, "message": message}]})

    def _path(self):
        return self.path.split("?", 1)[0]

    # -- verbs
    def do_GET(self):
        path = self._path()
        if path in GET_ROUTES:
            return self._send(200, GET_ROUTES[path]())
        if path in STATIC:
            name, ctype = STATIC[path]
            return self._send(200, (ROOT / "static" / name).read_bytes(), ctype, cache="no-cache")
        if path in POST_ROUTES:
            return self._error(405, "method", "method not allowed")
        self._error(404, "path", "not found")

    def do_POST(self):
        path = self._path()
        if path not in POST_ROUTES:
            if path in GET_ROUTES or path in STATIC:
                return self._error(405, "method", "method not allowed")
            return self._error(404, "path", "not found")
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            return self._error(400, "body", "Content-Length is not a number")
        if length > MAX_BODY:
            remaining = min(length, DRAIN_LIMIT)       # read the upload so the client can read our answer
            while remaining > 0:
                chunk = self.rfile.read(min(65536, remaining))
                if not chunk:
                    break
                remaining -= len(chunk)
            return self._error(413, "body", "body is larger than 1 MB")
        raw = self.rfile.read(length) if length else b""
        try:
            body = json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return self._error(400, "body", "body must be valid JSON")
        try:
            status, payload = POST_ROUTES[path](body)
        except ValidationError as e:
            return self._send(400, {"errors": e.errors})
        except Exception as e:                           # never leak details to the client
            sys.stderr.write(f"internal error on {path}: {e!r}\n")
            return self._error(500, "server", "internal error")
        if path == "/api/export/csv":
            return self._send(status, payload, "text/csv; charset=utf-8")
        self._send(status, payload)

    def _not_allowed(self):
        self._error(405, "method", "method not allowed")

    do_PUT = do_DELETE = do_PATCH = do_HEAD = do_OPTIONS = _not_allowed


def make_server(port=0, host="127.0.0.1"):
    return ThreadingHTTPServer((host, port), Handler)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8000"))
    print(f"Spendwise listening on 0.0.0.0:{port}", flush=True)
    make_server(port, "0.0.0.0").serve_forever()
