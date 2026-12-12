"""SplitFair HTTP server: static page + JSON API. Standard library only. Port from $PORT (default 8000)."""
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import splitfair

MAX_BODY = 100 * 1024
STATIC = Path(__file__).resolve().parent / "static"
FILES = {  # fixed whitelist: URL path -> (file, content type)
    "/": ("index.html", "text/html; charset=utf-8"),
    "/index.html": ("index.html", "text/html; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
    "/style.css": ("style.css", "text/css; charset=utf-8"),
}


def _error(message, path=""):
    return {"errors": [{"path": path, "message": message}]}


class Handler(BaseHTTPRequestHandler):
    server_version = "SplitFair"

    def log_message(self, fmt, *args):  # keep logs short; nothing personal is logged
        pass

    def _send(self, status, body, ctype="application/json", extra=None):
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path == "/healthz":
            return self._send(200, {"status": "ok"})
        if path in FILES:
            name, ctype = FILES[path]
            return self._send(200, (STATIC / name).read_bytes(), ctype)
        if path == "/api/settle":
            return self._send(405, _error("Use POST"), extra={"Allow": "POST"})
        self._send(404, _error("Not found"))

    def do_POST(self):
        path = self.path.split("?", 1)[0]
        if path != "/api/settle":
            if path in FILES or path == "/healthz":
                return self._send(405, _error("Use GET"), extra={"Allow": "GET"})
            return self._send(404, _error("Not found"))
        try:
            length = int(self.headers.get("Content-Length", ""))
            if length < 0:
                raise ValueError
        except ValueError:
            return self._send(411, _error("Content-Length is required"))
        if length > MAX_BODY:
            self.close_connection = True
            self.rfile.read(min(length, 1024 * 1024))  # drain a bounded amount so the client sees the answer
            return self._send(413, _error("Request body is larger than 100 KB"))
        raw = self.rfile.read(length)
        try:
            data = json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return self._send(400, _error("Body is not valid JSON"))
        try:
            self._send(200, splitfair.settle(data))
        except splitfair.ValidationFailed as ex:
            self._send(400, {"errors": ex.errors})

    def do_PUT(self):
        self._send(405, _error("Method not allowed"))

    do_DELETE = do_PATCH = do_PUT


def make_server(port=0, host="127.0.0.1"):
    return ThreadingHTTPServer((host, port), Handler)


def get_port():
    try:
        return int(os.environ.get("PORT", "8000"))
    except ValueError:
        return 8000


if __name__ == "__main__":
    srv = make_server(get_port(), "0.0.0.0")
    print(f"SplitFair listening on port {srv.server_address[1]}", flush=True)
    srv.serve_forever()
