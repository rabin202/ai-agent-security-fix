"""Open Prompt Cam in your browser:  python -m promptcam

A tiny web server on your own computer only (127.0.0.1). It serves one page and
runs attacks through the real assistant. It needs nothing installed.
"""

import json
import sys
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .engine import run_attack

PAGE = Path(__file__).with_name("page.html")
MAX_BODY = 20_000


class Handler(BaseHTTPRequestHandler):
    def _send(self, status, body, kind):
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/":
            self._send(200, PAGE.read_bytes(), "text/html; charset=utf-8")
        else:
            self._send(404, b"Not found", "text/plain")

    def do_POST(self):
        if self.path != "/run":
            return self._send(404, b"Not found", "text/plain")
        try:
            size = int(self.headers.get("Content-Length", 0))
            if size > MAX_BODY:
                raise ValueError("too big")
            data = json.loads(self.rfile.read(size))
            report = run_attack(
                str(data.get("message", "")),
                data.get("customer_id") or None,
                data.get("leads") or [],
                "yes" if data.get("person_says") == "yes" else "no",
            )
            self._send(200, json.dumps(report).encode(), "application/json")
        except (ValueError, TypeError, AttributeError):
            self._send(400, b'{"error": "bad request"}', "application/json")

    def log_message(self, *args):
        pass  # keep the terminal quiet


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    url = f"http://127.0.0.1:{port}/"
    print(f"Prompt Cam is running at {url}  (press Ctrl+C to stop)")
    webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
