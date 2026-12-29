"""Test-only static server for web/dist with /api proxy to a gateway.

The production gateway no longer serves the console (D2). Browser UI tests use
this local host so the Svelte frontend can be exercised without embedding
web/dist in the gateway binary or release artifact.
"""

import http.client
import json
import mimetypes
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
DIST = (ROOT / "web" / "dist").resolve()


class _Handler(BaseHTTPRequestHandler):
    server_version = "AnywhereMCPTestUI"

    def log_message(self, *args):
        pass

    def send(self, status, body=b"", content_type="application/octet-stream"):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        if body:
            self.wfile.write(body)

    def do_GET(self):
        path = urlsplit(self.path).path
        if path == "/":
            path = "/index.html"
        candidate = (DIST / path.lstrip("/")).resolve()
        if not candidate.is_relative_to(DIST) or not candidate.is_file():
            self.send(404, b"Not found", "text/plain")
            return
        mime = mimetypes.guess_type(candidate.name)[0] or "application/octet-stream"
        if mime.startswith("text/") or mime in (
            "image/svg+xml",
            "application/javascript",
            "application/json",
        ):
            mime += "; charset=utf-8"
        self.send(200, candidate.read_bytes(), mime)

    def do_POST(self):
        if not self.path.startswith("/api/"):
            self.send(404, b"Not found", "text/plain")
            return
        length = int(self.headers.get("Content-Length", "0"))
        body = self.rfile.read(length) if length else b"{}"
        headers = {"Content-Type": self.headers.get("Content-Type", "application/json")}
        auth = self.headers.get("Authorization")
        if auth:
            headers["Authorization"] = auth
        connection = http.client.HTTPConnection(
            "127.0.0.1", self.server.owner_port, timeout=130
        )
        try:
            connection.request("POST", self.path, body=body, headers=headers)
            response = connection.getresponse()
            data = response.read()
            content_type = response.getheader("Content-Type", "application/json")
            self.send(response.status, data, content_type)
        except OSError as error:
            payload = json.dumps({"error": str(error)}).encode()
            self.send(502, payload, "application/json")
        finally:
            connection.close()


class _Server(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, gateway_base):
        self.owner_port = urlsplit(gateway_base).port or 80
        super().__init__(("127.0.0.1", 0), _Handler)


class UiHost:
    """Serve web/dist on a local port and forward /api/* to gateway.base."""

    def __init__(self, gateway):
        if not (DIST / "index.html").is_file():
            raise RuntimeError("Build web/dist first: npm run build --prefix web")
        self.server = _Server(gateway.base)
        self.base = f"http://127.0.0.1:{self.server.server_port}"
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def close(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()
