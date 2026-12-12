"""MyTelco Self-care server: static page + JSON API, Python standard library only. Run: python server.py"""
import json
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import api

ROOT = Path(__file__).resolve().parent / "static"
MAX_BODY = 1024 * 1024
STATIC = {"/": ("index.html", "text/html; charset=utf-8"), "/index.html": ("index.html", "text/html; charset=utf-8"),
          "/static/app.js": ("app.js", "text/javascript; charset=utf-8"),
          "/static/style.css": ("style.css", "text/css; charset=utf-8")}
HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "Content-Security-Policy": "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:",
    "Cache-Control": "no-cache",
}


def port_from_env(env=None):
    env = os.environ if env is None else env
    try:
        port = int(env.get("PORT", "8000"))
    except ValueError:
        return 8000
    return port if 1 <= port <= 65535 else 8000


class Handler(BaseHTTPRequestHandler):
    timeout = 10
    server_version = "MyTelco"

    def log_message(self, fmt, *args):
        if os.environ.get("MYTELCO_LOG"):
            sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))

    def _send(self, status, payload, ctype="application/json; charset=utf-8"):
        data = payload if isinstance(payload, bytes) else json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        for k, v in HEADERS.items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def _error(self, status, path, message):
        self._send(status, {"errors": [{"path": path, "message": message}]})

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path in STATIC:
            name, ctype = STATIC[path]
            try:
                self._send(200, (ROOT / name).read_bytes(), ctype)
            except OSError:
                self._error(404, "url", "Not found")
            return
        status, payload = api.dispatch(path, None, "GET")
        self._send(status, payload)

    do_HEAD = do_GET

    def do_POST(self):
        path = self.path.split("?", 1)[0]
        try:
            length = int(self.headers.get("Content-Length", ""))
            if length < 0:
                raise ValueError
        except ValueError:
            return self._error(400, "body", "Content-Length is required")
        if length > MAX_BODY:
            remaining = min(length, 8 * MAX_BODY)      # drain so the client can read the answer
            while remaining > 0:
                chunk = self.rfile.read(min(65536, remaining))
                if not chunk:
                    break
                remaining -= len(chunk)
            self.close_connection = True
            return self._error(413, "body", "Request body is larger than 1 MB")
        raw = self.rfile.read(length)
        try:
            body = json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            body = None
        try:
            status, payload = api.dispatch(path, body, "POST")
        except Exception:                               # never leak details
            status, payload = 500, {"errors": [{"path": "server", "message": "Unexpected error"}]}
        self._send(status, payload)

    def _other(self):
        self._error(405, "method", f"{self.command} is not supported")

    do_PUT = do_DELETE = do_PATCH = _other


def make_server(port=0, host="127.0.0.1"):
    return ThreadingHTTPServer((host, port), Handler)


def main():
    port = port_from_env()
    httpd = make_server(port, "0.0.0.0")
    print(f"MyTelco Self-care listening on port {port}", flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
